"""Startup connection regression tests with fake Remote/TCL; no real network commands."""
import asyncio, os, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
try: import segno
except ImportError: sys.modules['segno']=types.ModuleType('segno')

class FakeRemote:
    def __init__(self,d,calls): self.d=d; self.calls=calls; self.is_on=True; self.current_app=''; self.volume_info=None
    async def async_connect(self):
        self.calls.append(self.d['id']);await asyncio.sleep(.02)
        if self.d['name']=='Offline': raise OSError('TV tắt')
    def disconnect(self): pass
    def add_is_available_updated_callback(self,cb): pass
    def keep_reconnecting(self): pass

class StartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_attempt_from_server_and_multiple_clients(self):
        import httpx
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'LOCALAPPDATA':tmp}):
            import app as a,drivers
            attempts=[];tcl=[]
            async def fake_remote(d): return FakeRemote(d,attempts)
            def probe(ip,port): tcl.append(ip);return ip.endswith('.4')
            for d in [
                a.Device(name='Box online',ip='192.168.1.2'),
                a.Device(name='Offline',ip='192.168.1.3'),
                a.Device(name='TCL online',ip='192.168.1.4',mode='tcl',port=4123),
                a.Device(name='TCL offline',ip='192.168.1.5',mode='tcl',port=4123),
                a.Device(name='Cast only',ip='192.168.1.6',mode='cast',port=8009)]:
                await a.add(d)
            with patch.object(a,'new_remote',side_effect=fake_remote),patch.object(drivers,'kiem_tra_cong',side_effect=probe):
                # Lifecycle creates background task without needing any browser.
                await a.startup_connections()
                task=a.startup_connect_task;self.assertIsNotNone(task)
                self.assertFalse(task.done())
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='http://testserver',headers={'X-Access-Key':a.TOKEN}) as client:
                    one,two=await asyncio.gather(client.post('/api/startup/connect'),client.post('/api/startup/connect'))
                    again=await client.post('/api/startup/connect')
                    self.assertEqual(one.status_code,200);self.assertEqual(one.json(),two.json());self.assertEqual(one.json(),again.json())
                    self.assertEqual(one.json()['attempted'],4);self.assertEqual(one.json()['connected'],2)
                    self.assertEqual(sorted(attempts),[1,2]);self.assertEqual(sorted(tcl),['192.168.1.4','192.168.1.5'])
                    states={d['name']:d['state'] for d in (await client.get('/api/devices')).json()}
                    self.assertEqual(states,{'Box online':'connected','Offline':'error','TCL online':'connected','TCL offline':'error','Cast only':'cast'})
                    # A separate intentional Connect click still works and can retry a failed device.
                    manual=await client.post('/api/devices/2/connect');self.assertEqual(manual.status_code,400)
                    self.assertEqual(attempts.count(2),2)
                    # Subsequent startup call remains cached, does not trigger again.
                    self.assertEqual((await client.post('/api/startup/connect')).status_code,200)
                    self.assertEqual(attempts.count(2),2)
                await a.startup_connections()
                self.assertIs(a.startup_connect_task,task)
            a.DB.close()

if __name__=='__main__':unittest.main(verbosity=2)
