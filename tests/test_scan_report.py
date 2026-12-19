"""Scan improvements: no actual network operations."""
import ipaddress,json,sys,types,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try: import zeroconf
except ImportError:
    z=types.ModuleType('zeroconf');z.Zeroconf=object;z.ServiceBrowser=object;sys.modules['zeroconf']=z
import discovery as d
IP='192.168.1.39'
class ReportTests(unittest.TestCase):
    def test_mac_api_priority_and_validation(self):
        good={'type':'Samsung SmartTV','device':{'modelName':'UE55NU7100','name':'TV','OS':'Tizen','wifiMac':'D8-13-99-A5-F5-E5'}}
        with patch.object(d,'read_payload',return_value=json.dumps(good).encode()): fp=d.http_fingerprints(IP,[8001])
        r=d.nhan_dang(IP,[8001],{},fp=fp);self.assertEqual(r['mac'],'d8:13:99:a5:f5:e5');self.assertEqual(r['mac_source'],'device_api');self.assertNotIn('ARP',r['sources'])
        r=d.nhan_dang(IP,[8001],{},mac='a0:b1:c2:d3:e4:f5',fp=fp);self.assertEqual(r['mac'],'a0:b1:c2:d3:e4:f5');self.assertEqual(r['mac_source'],'arp');self.assertEqual(r['reported_macs'],['d8:13:99:a5:f5:e5'])
        for mac in ['00:00:00:00:00:00','ff:ff:ff:ff:ff:ff','01:00:5e:11:22:33','not MAC','00:11:22:33:44']:
            self.assertEqual(d.normalize_mac(mac),'')
    def test_non_tv_metadata_does_not_auto_suggest_driver(self):
        r=d.nhan_dang(IP,[4123],{'deviceType':'urn:schemas-upnp-org:device:InternetGatewayDevice:1','friendlyName':'My router'})
        self.assertEqual(r['device_kind'],'non_tv');self.assertIsNone(r['mode']);self.assertIsNone(r['goi_y'])
        # Name alone does not exclude a legitimate TV.
        r=d.nhan_dang(IP,[4123],{'friendlyName':'Router meeting TV'});self.assertEqual(r['mode'],'tcl')
        r=d.nhan_dang(IP,[6466,6467],{'deviceType':'urn:schemas-upnp-org:device:InternetGatewayDevice:1'});self.assertEqual(r['mode'],'remote')
class ArpTests(unittest.IsolatedAsyncioTestCase):
    async def test_refresh_arp_recovers_new_host(self):
        async def ports(*args,**kw): return []
        with patch.object(d,'networks',return_value=([ipaddress.ip_network('192.168.1.36/30')],{'192.168.1.38'})),patch.object(d,'neighbors',side_effect=[{}, {'192.168.1.37':'d8:13:99:a5:f5:e5', '192.168.99.9':'a0:b1:c2:d3:e4:f5'}]),patch.object(d,'lam_nong'),patch.object(d,'mdns',return_value={}),patch.object(d,'ssdp_multicast',return_value={}),patch.object(d,'ports',side_effect=ports),patch.object(d,'upnp_thong_tin',return_value={'manufacturer':'TCL','modelName':'MS6586'}),patch.object(d,'http_fingerprints',return_value=[]):
            r=await d.discover()
        self.assertEqual([x['ip'] for x in r['devices']],['192.168.1.37']);self.assertEqual(r['devices'][0]['brand'],'TCL')
    async def test_export_all_observed_others(self):
        ips=[str(ip) for ip in ipaddress.ip_network('192.168.1.0/25').hosts()][:70]
        arp={ip:'d8:13:99:a5:f5:e5' for ip in ips}
        async def ports(*args,**kw): return []
        with patch.object(d,'networks',return_value=([ipaddress.ip_network('192.168.1.0/25')],{'192.168.1.126'})),patch.object(d,'neighbors',return_value=arp),patch.object(d,'lam_nong'),patch.object(d,'mdns',return_value={}),patch.object(d,'ssdp_multicast',return_value={}),patch.object(d,'ports',side_effect=ports),patch.object(d,'upnp_thong_tin',return_value={}),patch.object(d,'http_fingerprints',return_value=[]):
            r=await d.discover()
        self.assertEqual(len(r['others']),70);self.assertEqual(len(r['devices']),0)
if __name__=='__main__':unittest.main(verbosity=2)
