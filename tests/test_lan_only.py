"""LAN-only policy, removed routes and legacy saved devices (no actual TV connections)."""
import os,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try: import segno
except ImportError: sys.modules['segno']=types.ModuleType('segno')
class LanTests(unittest.IsolatedAsyncioTestCase):
    def test_phone_qr_prefers_private_ip(self):
        import hethong as h,psutil,socket
        s=MagicMock();s.getsockname.return_value=('100.64.0.90',50000)
        ifs={'lan':[types.SimpleNamespace(family=socket.AF_INET,address='192.168.50.12')],'vpn':[types.SimpleNamespace(family=socket.AF_INET,address='100.64.0.90')]}
        with patch.object(h.socket,'socket',return_value=s),patch.object(psutil,'net_if_addrs',return_value=ifs),patch.object(psutil,'net_if_stats',return_value={k:types.SimpleNamespace(isup=True) for k in ifs}):
            self.assertEqual(h.local_phone_ip(),'192.168.50.12')
        s.getsockname.return_value=('10.0.1.2',50000)
        with patch.object(h.socket,'socket',return_value=s): self.assertEqual(h.local_phone_ip(),'10.0.1.2')

    async def test_lan_routes_and_legacy_target(self):
        import httpx
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
            data=Path(tmp)/'HACHIHI'/'SmartRemote';data.mkdir(parents=True)
            old=data/'remote.json';old.write_text('{"auto":true,"method":"cloudflare"}')
            import app as a
            self.assertNotIn('remote_access',sys.modules)
            self.assertFalse(any(r.path.startswith('/api/remote') for r in a.app.routes))
            headers={'X-Access-Key':a.TOKEN}
            for ip in ['100.64.0.2','8.8.8.8','2001:db8::1']:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app,client=(ip,1)),base_url='http://testserver',headers={**headers,'X-Forwarded-For':'192.168.1.50'}) as c:
                    self.assertEqual((await c.get('/')).status_code,403);self.assertEqual((await c.get('/api/devices')).status_code,403)
            for ip in ['192.168.50.2','172.16.0.2','10.0.0.2','127.0.0.1']:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app,client=(ip,1)),base_url='http://testserver',headers=headers) as c:
                    self.assertEqual((await c.get('/api/devices')).status_code,200)
                    self.assertEqual((await c.get('/api/remote')).status_code,404);self.assertEqual((await c.post('/api/remote',json={})).status_code,404)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app,client=('192.168.1.4',1)),base_url='http://testserver',headers=headers) as c:
                self.assertEqual((await c.post('/api/devices',json={'name':'remote','ip':'100.64.0.20','mode':'tcl','port':4123})).status_code,400)
                a.DB.execute("INSERT INTO devices(id,name,ip,mode,port) VALUES(1,'Old','100.64.0.20','tcl',4123)");a.DB.commit()
                found=(await c.get('/api/devices')).json();self.assertEqual(found[0]['state'],'error')
                import drivers
                with patch.object(drivers,'gui_phim') as key,patch.object(drivers,'kiem_tra_cong') as probe:
                    self.assertEqual((await c.post('/api/devices/1/connect')).status_code,400)
                    res=await a.app.state.perform('key:HOME',ids=[1]);self.assertFalse(res[0]['ok']);key.assert_not_called();probe.assert_not_called()
                self.assertEqual((await c.patch('/api/devices/1',json={'ip':'192.168.1.20'})).status_code,200)
            self.assertTrue(old.exists());a.DB.close()
if __name__=='__main__':unittest.main(verbosity=2)
