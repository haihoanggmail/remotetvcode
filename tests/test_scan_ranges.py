"""Offline tests; no real subnet scans or TV commands."""
import asyncio
import ipaddress
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
# Optional dependencies are stubbed ONLY in this test process.
try: import zeroconf
except ImportError:
    z=types.ModuleType('zeroconf'); z.Zeroconf=object; z.ServiceBrowser=object; sys.modules['zeroconf']=z
try: import segno
except ImportError: sys.modules['segno']=types.ModuleType('segno')

import discovery as d

def net(s): return ipaddress.ip_network(s)

class PlanningTests(unittest.TestCase):
    def test_normalize_and_deduplicate(self):
        ok,errors=d.phan_tich_dai(['192.168.1.44','192.168.1.0/24','10.0.0.4/32'])
        self.assertFalse(errors)
        self.assertEqual(ok,[net('192.168.1.0/24'),net('10.0.0.4/32')])
    def test_invalid(self):
        ok,errors=d.phan_tich_dai(['8.8.8.8/32','192.168.0.0/16','invalid','::1'])
        self.assertEqual(ok,[])
        self.assertEqual(len(errors),4)
        self.assertTrue(d.phan_tich_dai(['192.168.1.0/24']*9)[1])
    def test_overlap_and_own_address(self):
        batches,_=d.lap_ke_hoach([net('192.168.50.0/24')],{'192.168.50.42'},
            [net('192.168.50.0/24'),net('192.168.1.0/24'),net('192.168.1.0/25')])
        self.assertEqual([len(b['hosts']) for b in batches],[253,0,254,0])
        hosts=[ip for b in batches for ip in b['hosts']]
        self.assertEqual(len(hosts),len(set(hosts)))
        self.assertNotIn('192.168.50.42',hosts)
    def test_limit(self):
        with self.assertRaisesRegex(ValueError,'2048'):
            d.lap_ke_hoach([net('192.168.50.0/24')],set(),[net('10.0.0.0/21')])
    def test_malformed_config_and_legacy_auto(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
            p=d.tep_cau_hinh();p.parent.mkdir(parents=True)
            p.write_text('{"auto":true,"ranges":["192.168.1.0/24"]}')
            self.assertEqual(d.doc_cau_hinh(),{'auto':False,'ranges':['192.168.1.0/24']})
            p.write_text('{"ranges":null}')
            self.assertEqual(d.doc_cau_hinh()['ranges'],[])
            d.ghi_cau_hinh({'ranges':['192.168.0.0/24']})
            self.assertEqual(d.doc_cau_hinh()['ranges'],['192.168.0.0/24'])

class ScannerTests(unittest.IsolatedAsyncioTestCase):
    async def test_routed_scan_no_arp(self):
        requested=[]
        async def ports(ip,sem,timeout=2.0,ds=d.PORTS):
            requested.append((ip,tuple(ds)))
            answers={'192.168.50.2':[6466,6467],'192.168.1.39':[4123],
                     '192.168.0.4':[3001],'192.168.0.5':[8008]}
            return [p for p in answers.get(ip,[]) if p in ds]
        with patch.object(d,'networks',return_value=([net('192.168.50.0/30')],{'192.168.50.1'})), \
             patch.object(d,'neighbors',return_value={'192.168.50.2':'a:b:c:d:e:f','192.168.9.5':'a:b:c:d:e:f'}), \
             patch.object(d,'mdns',return_value={}),patch.object(d,'ssdp_multicast',return_value={}),patch.object(d,'lam_nong'), \
             patch.object(d,'ports',side_effect=ports),patch.object(d,'upnp_thong_tin',return_value={}),patch.object(d,'http_fingerprints',return_value=[]),patch.object(d,'ssdp_routed',return_value={}):
            result=await d.discover([net('192.168.1.39/32'),net('192.168.0.4/32'),net('192.168.0.5/32')])
            local=await d.discover()
        self.assertEqual(result['scanned'],4)
        found={x['ip']:x for x in result['devices']}
        self.assertEqual(found['192.168.1.39']['mode'],'tcl')
        self.assertEqual(found['192.168.50.2']['mode'],'remote')
        self.assertEqual(found['192.168.0.4']['ports'],[3001])
        self.assertEqual(found['192.168.0.5']['ports'],[8008])
        self.assertEqual(found['192.168.1.39']['scope'],'extra')
        self.assertEqual([x['ip'] for x in local['devices']],['192.168.50.2'])
        self.assertEqual(result['others'],[])
        self.assertEqual([x['detected'] for x in result['scan_summary']],[1,1,1,1])

class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_api_routes(self):
        import httpx
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
            import app as a
            calls=[]
            async def fake_scan(ranges):
                calls.append(tuple(ranges)); return {'devices':[],'networks':[],'scanned':0,'seconds':0,'alive':0,'others':[],'warnings':[],'scan_summary':[]}
            with patch.object(d,'networks',return_value=([net('192.168.50.0/24')],{'192.168.50.42'})), \
                 patch.object(d,'discover',side_effect=fake_scan):
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='http://testserver',headers={'X-Access-Key':a.TOKEN}) as client:
                    r=await client.get('/api/scan/settings');self.assertEqual(r.status_code,200)
                    self.assertEqual(r.json()['suggested'],['192.168.0.0/24','192.168.1.0/24'])
                    self.assertEqual((await client.get('/api/discover?extra=true')).status_code,400)
                    self.assertEqual((await client.post('/api/scan/settings',json={'ranges':['8.8.8.8']})).status_code,400)
                    self.assertEqual((await client.post('/api/scan/settings',json={'ranges':['10.0.0.0/21']})).status_code,400)
                    self.assertEqual((await client.post('/api/scan/settings',json={'auto':True,'ranges':['192.168.1.2']})).json()['auto'],False)
                    self.assertEqual((await client.get('/api/discover')).status_code,200)
                    self.assertEqual((await client.get('/api/discover?extra=true')).status_code,200)
                    self.assertEqual((await client.post('/api/auto')).status_code,200)
            self.assertEqual(calls,[(),(net('192.168.1.0/24'),),()])
            a.DB.close()

if __name__=='__main__':unittest.main(verbosity=2)
