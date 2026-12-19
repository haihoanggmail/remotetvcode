"""Offline tests for SSDP/mDNS discovery; all network operations mocked."""
import sys, types, unittest, ipaddress, io, urllib.request
from pathlib import Path
from unittest.mock import patch, MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try: import zeroconf
except ImportError:
    z=types.ModuleType('zeroconf'); z.Zeroconf=object; z.ServiceBrowser=object; sys.modules['zeroconf']=z
import discovery as d

class SSDPTests(unittest.TestCase):
    def test_filter_scope_and_locations(self):
        ip='192.168.1.39'; foreign='192.168.99.8'
        def response(location,st=d.DIAL):
            return f'HTTP/1.1 200 OK\r\nLOCATION: {location}\r\nST: {st}\r\n\r\n'.encode()
        s=MagicMock(); s.recvfrom.side_effect=[
            (response('http://8.8.8.8/a'),(ip,1900)),
            (response('http://192.168.99.8/a'),(foreign,1900)),
            (response(f'http://{ip}:49152/description.xml'),(ip,1900)),
            (response(f'http://{ip}:49152/description.xml'),(ip,1900)),
            OSError('timeout')]
        with patch.object(d.socket,'socket') as sock:
            sock.return_value.__enter__.return_value=s
            found=d.ssdp_search('192.168.1.10','239.255.255.250',{ip})
        self.assertEqual(set(found),{ip})
        self.assertEqual(found[ip]['locations'],[f'http://{ip}:49152/description.xml'])
        self.assertEqual(found[ip]['types'],{d.DIAL})
        self.assertEqual(s.sendto.call_count,len(d.SSDP_TARGETS))
        s.bind.assert_called_once_with(('192.168.1.10',0))
    def test_multicast_per_card(self):
        own={'192.168.1.10','192.168.50.10'}; ip='192.168.1.39'
        with patch.object(d,'ssdp_search',return_value={ip:{'locations':['http://192.168.1.39/x'],'types':{d.DIAL}}}) as f:
            found=d.ssdp_multicast(own,{ip})
        self.assertEqual({c.args[0] for c in f.call_args_list},own)
        self.assertEqual(len(found[ip]['locations']),1)
    def test_safe_xml_and_http(self):
        ip='192.168.1.39'; url=f'http://{ip}:49152/desc.xml'
        xml=b'<root xmlns="urn:schemas-upnp-org:device-1-0"><device><friendlyName>TV phong hop</friendlyName><manufacturer>TCL</manufacturer><modelName>MS6586</modelName><deviceType>urn:schemas-upnp-org:device:MediaRenderer:1</deviceType></device></root>'
        with patch.object(d.urllib.request,'build_opener') as opener:
            get=opener.return_value.open
            get.return_value=io.BytesIO(xml)
            info=d.read_description(url,ip)
            self.assertEqual(info['modelName'],'MS6586')
            self.assertTrue(d.media_hint(info))
            self.assertIsInstance(opener.call_args.args[0],urllib.request.ProxyHandler)
            self.assertEqual(opener.call_args.args[0].proxies,{})
            self.assertIsInstance(opener.call_args.args[1],d.NoRedirect)
            self.assertIsNone(d.NoRedirect().redirect_request(None))
            get.reset_mock()
            for bad in ['http://8.8.8.8/',f'http://{ip}@8.8.8.8/',f'http://user@{ip}/','file:///etc/passwd',f'http://{ip}:99999/']:
                self.assertEqual(d.read_description(bad,ip),{})
            get.assert_not_called()
            for body in (b'<!DOCTYPE root><root/>',b'x'*65537,b'<bad', '<!DOCTYPE root><root/>'.encode('utf-16')):
                get.return_value=io.BytesIO(body)
                self.assertEqual(d.read_description(url,ip),{})
    def test_mdns_airplay_and_cast_properties(self):
        z=MagicMock(); info=MagicMock(); z.get_service_info.return_value=info
        info.properties={b'fn':b'Phong hop',b'md':b'Google TV'}
        info.parsed_addresses.return_value=['192.168.1.39','fe80::1','8.8.8.8']
        registered=[]
        def browser(zc,t,listener):
            registered.append(t); listener.add_service(zc,t,'Box._'+t); return MagicMock()
        with patch.object(d,'Zeroconf',return_value=z) as zc,patch.object(d,'ServiceBrowser',side_effect=browser),patch.object(d.time,'sleep'):
            got=d.mdns({'192.168.1.10'})
        zc.assert_called_once_with(interfaces=['192.168.1.10'])
        self.assertEqual(set(registered),set(d.MDNS_TYPES))
        self.assertEqual(set(got),{'192.168.1.39'})
        self.assertEqual(got['192.168.1.39']['name'],'Phong hop')
        self.assertEqual(got['192.168.1.39']['modelName'],'Google TV')
        self.assertIn('AirPlay',got['192.168.1.39']['services'])
        z.close.assert_called_once()
    def test_reuse_location(self):
        ip='192.168.1.39'; loc=f'http://{ip}:49152/x'
        with patch.object(d,'ssdp_search') as search,patch.object(d,'read_description',return_value={'manufacturer':'TCL'}) as read:
            got=d.upnp_thong_tin(ip,{'locations':[loc],'types':{d.DIAL}})
        search.assert_not_called();read.assert_called_once_with(loc,ip)
        self.assertEqual(got,{'manufacturer':'TCL','dial':True})

class DiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_probe_without_arp_and_sources(self):
        # No ARP for legacy TCL or Samsung/LG/Roku; every known port still tested.
        answers={'192.168.10.2':[6466,6467], '192.168.10.3':[4123],
                 '192.168.10.4':[8001], '192.168.10.5':[3001], '192.168.10.6':[8060],
                 '192.168.10.7':[5555], '192.168.10.8':[7100], '192.168.10.9':[8008]}
        md={'192.168.10.2':{'name':'FPT Box','services':{'Android TV Remote v2'}},
            '192.168.10.10':{'name':'AirPlay speaker','services':{'AirPlay'}},
            '192.168.99.2':{'name':'outside','services':{'Android TV Remote v2'}}}
        sd={ip:{'locations':[],'types':set()} for ip in ('192.168.10.11','192.168.10.12','192.168.99.3')}
        seen=[]
        async def ports(ip,sem,timeout=2.0,ds=d.PORTS):
            seen.append(ip); self.assertTrue(set(d.CORE_PORTS)<=set(ds))
            return [p for p in answers.get(ip,[]) if p in ds]
        def meta(ip,ssdp=None):
            return {'192.168.10.3':{'manufacturer':'TCL','modelName':'MS6586'},
                    '192.168.10.11':{'friendlyName':'TV DIAL','dial':True},
                    '192.168.10.12':{'friendlyName':'Router','deviceType':'urn:schemas-upnp-org:device:InternetGatewayDevice:1'}}.get(ip,{})
        with patch.object(d,'networks',return_value=([ipaddress.ip_network('192.168.10.0/28')],{'192.168.10.1'})), \
             patch.object(d,'neighbors',return_value={'192.168.10.2':'d8:13:99:a5:f5:e5','192.168.10.13':'a0:b1:c2:d3:e4:f5'}), \
             patch.object(d,'lam_nong'),patch.object(d,'mdns',return_value=md),patch.object(d,'ssdp_multicast',return_value=sd), \
             patch.object(d,'ports',side_effect=ports),patch.object(d,'upnp_thong_tin',side_effect=meta),patch.object(d,'http_fingerprints',return_value=[]):
            result=await d.discover()
        self.assertEqual(len(seen),13);self.assertEqual(len(set(seen)),13)
        ds={x['ip']:x for x in result['devices']}
        self.assertEqual(list(ds)[:3],['192.168.10.2','192.168.10.3','192.168.10.9'])
        self.assertEqual(ds['192.168.10.2']['mode'],'remote');self.assertIn('ARP',ds['192.168.10.2']['sources'])
        self.assertEqual(ds['192.168.10.3']['mode'],'tcl');self.assertEqual(ds['192.168.10.3']['upnp']['modelName'],'MS6586')
        self.assertEqual(ds['192.168.10.9']['mode'],'cast')
        for i in (4,5,6,7,8,10,11): self.assertIsNone(ds[f'192.168.10.{i}']['mode'])
        self.assertIn('mDNS: AirPlay',ds['192.168.10.10']['sources'])
        self.assertIn('DIAL',ds['192.168.10.11']['sources'])
        self.assertEqual(ds['192.168.10.11']['ports'],[])
        self.assertEqual({x['ip'] for x in result['others']},{'192.168.10.12','192.168.10.13'})
        self.assertEqual(result['scan_summary'][0]['detected'],10)
        self.assertFalse(any(x.startswith('192.168.99.') for x in ds))
    async def test_manual_discovery_only(self):
        with patch.object(d,'ports',return_value=[]),patch.object(d,'upnp_thong_tin',return_value={'dial':True}):
            result=await d.check('192.168.1.39')
        self.assertIsNone(result['mode']);self.assertIn('DIAL',result['sources'])

if __name__=='__main__':unittest.main(verbosity=2)
