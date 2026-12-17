import os,sys,subprocess,time,secrets,tempfile,unittest
from pathlib import Path
from PIL import Image
from comparar_capturas import comparar
from perception_client import call,PerceptionUnavailable
@unittest.skipUnless(os.getenv("PERCEPTION_FIXTURES"),"Explicit native fixture required")
class OTAIntegration(unittest.TestCase):
    def test_native_comparison_and_fallback(self):
        root=Path(os.environ["PERCEPTION_FIXTURES"])/"ota";token=secrets.token_urlsafe(32)
        p=subprocess.Popen([sys.executable,"-m","ota.perception_sdk"],cwd=root,env={**os.environ,"PYTHONPATH":str(root),"PERCEPTION_API_TOKEN":token})
        try:
            for i in range(40):
                try:call("ota","capabilities",{},token,timeout=2);break
                except PerceptionUnavailable:time.sleep(.25)
            else:self.fail("OTA unavailable")
            with tempfile.TemporaryDirectory() as d:
                a=Path(d)/"a.png";b=Path(d)/"b.png"
                im=Image.new("RGB",(64,64),(100,100,100));im.save(a)
                im.paste((200,100,100),(10,10,20,20));im.save(b)
                baseline=comparar(a,b)
                actual=comparar(a,b,ota_token=token)
                self.assertEqual(actual["ota_evidence"]["status"],"received")
                self.assertGreater(actual["ota_evidence"]["result"]["changed_fraction"],0)
                self.assertEqual({k:v for k,v in actual.items() if k!="ota_evidence"},baseline)
                denied=comparar(a,b,ota_token="z"*40)
                self.assertEqual(denied["ota_evidence"]["status"],"unavailable")
                self.assertEqual({k:v for k,v in denied.items() if k!="ota_evidence"},baseline)
        finally:
            p.terminate()
            try:p.wait(5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
