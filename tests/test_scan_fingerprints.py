"""Smart TV fingerprints: offline fixtures, no real device/network access."""
import sys, types, unittest, ipaddress, json
from pathlib import Path
from unittest.mock import patch, MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try: import zeroconf
except ImportError:
    z=types.ModuleType('zeroconf'); z.Zeroconf=object; z.ServiceBrowser=object; sys.modules['zeroconf']=z
import discovery as d
IP='192.168.1.39'

class FingerprintTests(unittest.TestCase):
    def test_cast_nested_model(self):
        j={'name':'Phong hop','device_info':{'manufacturer':'Xiaomi','model_name':'Mi Box S','capabilities':{'display_supported':True}},'cast_build_revision':'1.56'}
        with patch.object(d,'read_payload',return_value=json.dumps(j).encode()) as get:
            fp=d.http_fingerprints(IP,[8008]); get.assert_called_once()
        self.assertEqual(fp[0]['model'],'Mi Box S')
        res=d.nhan_dang(IP,[6466,6467,8008],{},fp=fp)
        self.assertEqual(res['brand'],'Xiaomi');self.assertEqual(res['mode'],'remote');self.assertEqual(res['confidence_level'],'high')
    def test_samsung_and_generic_json(self):
        good={'type':'Samsung SmartTV','device':{'modelName':'UE55NU7100','name':'TV meeting','OS':'Tizen'}}
        with patch.object(d,'read_payload',return_value=json.dumps(good).encode()): fp=d.http_fingerprints(IP,[8001])
        self.assertEqual(fp[0]['brand'],'Samsung');res=d.nhan_dang(IP,[8001],{},fp=fp)
        self.assertEqual(res['os_platform'],'tizen');self.assertIsNone(res['mode']);self.assertEqual(res['confidence_level'],'high')
        with patch.object(d,'read_payload',return_value=b'{"name":"printer", "model_name":"test", "device":{"modelName":"printer"}}'):
            self.assertEqual(d.http_fingerprints(IP,[8001,8008]),[])
    def test_roku_xml_and_sony(self):
        xml=b'<device-info><vendor-name>Roku</vendor-name><model-name>Roku Ultra</model-name><user-device-name>TV 1</user-device-name><is-tv>false</is-tv></device-info>'
        with patch.object(d,'read_payload',return_value=xml): fp=d.http_fingerprints(IP,[8060])
        r=d.nhan_dang(IP,[8060],{},fp=fp)
        self.assertEqual(r['model'],'Roku Ultra');self.assertEqual(r['os_platform'],'roku');self.assertIsNone(r['mode'])
        with patch.object(d,'read_description',return_value={'manufacturer':'Sony','modelName':'BRAVIA X90','friendlyName':'Sony TV'}): fp=d.http_fingerprints(IP,[52323])
        r=d.nhan_dang(IP,[52323],{},fp=fp);self.assertEqual(r['brand'],'Sony');self.assertIsNone(r['mode'])
    def test_no_unapproved_http(self):
        with patch.object(d,'read_payload') as get,patch.object(d,'read_description') as xml:
            self.assertEqual(d.http_fingerprints(IP,[80,443,5555,36669]),[])
            self.assertEqual(d.http_fingerprints('8.8.8.8',[8008,8001,8060,52323]),[])
            get.assert_not_called();xml.assert_not_called()
    def test_apple_vs_iphone_vs_speaker(self):
        atv=d.nhan_dang(IP,[],{},md={'modelName':'AppleTV11,1','services':{'AirPlay','Apple Companion'}})
        self.assertEqual(atv['brand'],'Apple');self.assertEqual(atv['os_platform'],'tvos');self.assertEqual(atv['confidence_level'],'high');self.assertIsNone(atv['mode'])
        phone=d.nhan_dang(IP,[],{},md={'modelName':'iPhone13,2','services':{'Apple Companion'}})
        self.assertEqual(phone['confidence_level'],'low');self.assertEqual(phone['device_kind'],'candidate')
        speaker=d.nhan_dang(IP,[8008,8009],{},fp=[{'protocol':'Google Cast','brand':'Google','model':'Nest Audio','name':'speaker','display_supported':False}])
        self.assertEqual(speaker['device_kind'],'media');self.assertEqual(speaker['confidence_level'],'low')
    def test_port_only_does_not_confirm_brand(self):
        r=d.nhan_dang(IP,[36669,55000,52323,5555,7000],{},mac='d8:13:99:a5:f5:e5')
        self.assertEqual(r['brand'],'');self.assertEqual(r['confidence_level'],'low');self.assertEqual(r['oui'],'D8:13:99');self.assertIsNone(r['mode'])
        r=d.nhan_dang(IP,[4123],{});self.assertEqual(r['mode'],'tcl')
        # New Sony metadata must not suppress the previously suggested Cast driver.
        r=d.nhan_dang(IP,[8009],{},fp=[{'protocol':'Sony UPnP','brand':'Sony','model':'BRAVIA','name':'Sony','display_supported':True}]);self.assertEqual(r['mode'],'cast')
    def test_targeted_ssdp_without_tcp(self):
        r=d.nhan_dang(IP,[],{'ssdp_types':['urn:lge-com:service:webos-second-screen:1']})
        self.assertEqual(r['brand'],'LG');self.assertEqual(r['os_platform'],'webos');self.assertIsNone(r['mode'])
        self.assertTrue(d.media_hint({'ssdp_types':['roku:ecp']}))
        self.assertTrue(d.tv_metadata_hint({'manufacturer':'FPT','modelName':'S550'}))
        self.assertFalse(d.tv_metadata_hint({'manufacturer':'Samsung','modelName':'Printer'}))
        self.assertEqual(d.nhan_dang(IP,[],{'modelName':'Google TV'})['brand'],'')
    def test_routed_udp_only_selected_hosts(self):
        s=MagicMock(); s.recvfrom.side_effect=[(b'HTTP/1.1 200 OK\r\nST: roku:ecp\r\nLOCATION: http://192.168.1.39:8060/\r\n\r\n',(IP,1900)),(b'HTTP/1.1 200 OK\r\nST: roku:ecp\r\n\r\n',('192.168.99.5',1900)),OSError('timeout')]
        with patch.object(d.socket,'socket') as sock:
            sock.return_value.__enter__.return_value=s
            found=d.ssdp_routed([IP,'8.8.8.8'])
        self.assertEqual(set(found),{IP});self.assertEqual(found[IP]['types'],{'roku:ecp'});self.assertEqual(s.sendto.call_count,5)
        self.assertTrue(all(c.args[1]==(IP,1900) for c in s.sendto.call_args_list))

class ExtendedDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_routed_and_arp_only_recovered(self):
        local='192.168.50.2'; extra=IP
        async def ports(*args,**kwargs): return []
        def meta(ip,ssdp=None):
            return {'friendlyName':'LG TV','ssdp_types':['urn:lge-com:service:webos-second-screen:1']} if ip==local else {'dial':True,'friendlyName':'TV Box'}
        with patch.object(d,'networks',return_value=([ipaddress.ip_network('192.168.50.0/30')],{'192.168.50.1'})), \
             patch.object(d,'neighbors',return_value={local:'d8:13:99:a5:f5:e5'}),patch.object(d,'lam_nong'), \
             patch.object(d,'mdns',return_value={}),patch.object(d,'ssdp_multicast',return_value={}), \
             patch.object(d,'ssdp_routed',return_value={extra:{'locations':[],'types':{d.DIAL}},'192.168.99.9':{'locations':[],'types':{d.DIAL}}}), \
             patch.object(d,'ports',side_effect=ports),patch.object(d,'upnp_thong_tin',side_effect=meta),patch.object(d,'http_fingerprints',return_value=[]):
            res=await d.discover([ipaddress.ip_network(extra+'/32')])
        rows={x['ip']:x for x in res['devices']};self.assertEqual(set(rows),{local,extra});self.assertEqual(rows[local]['brand'],'LG');self.assertEqual(rows[extra]['scope'],'extra');self.assertTrue(all(x['mode'] is None for x in rows.values()))
if __name__=='__main__': unittest.main(verbosity=2)
