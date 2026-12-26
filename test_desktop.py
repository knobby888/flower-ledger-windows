"""Desktop tests run on synthetic data, so no user records are needed."""
import importlib.util, io, os, re, sqlite3, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from datetime import datetime, timezone

class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.env=patch.dict(os.environ,{"FLOWER_DESKTOP":"1","TRACKER_DATA":str(self.root/"data"),"SCAN_KEY":"synthetic"})
        self.env.start()
        self.addCleanup(self.env.stop); self.addCleanup(self.temp.cleanup)
        spec=importlib.util.spec_from_file_location("desktop_test_app",Path(__file__).with_name("app.py"))
        self.m=importlib.util.module_from_spec(spec); spec.loader.exec_module(self.m)
        self.client=self.m.app.test_client()
    def post(self,path,**data):
        return self.client.post(path,data={"csrf":self.m.CSRF,**data})
    def read(self,query):
        with self.m.db() as c: return [dict(row) for row in c.execute(query)]
    def test_manual_inventory_and_preserve_historical_tags(self):
        for tab in ("overview","inventory","cycles","finance","history","settings"):
            r=self.client.get("/?tab="+tab)
            self.assertEqual(r.status_code,200,tab)
        settings=self.client.get("/?tab=settings").text
        self.assertIn("Settings &amp; backups",settings)
        self.assertNotIn("iPhone NFC setup",settings)
        self.assertNotIn("usb-mount.sh",settings)
        self.assertNotIn("iPad kiosk display",settings)
        self.assertNotIn('name="tag"',self.client.get("/?tab=inventory").text)
        self.assertEqual(self.post("/add",name="Sample",price="80",tag="ignored").status_code,302)
        self.assertEqual(self.read("SELECT tag,remaining FROM products"),[{"tag":None,"remaining":20}])
        self.assertEqual(self.post("/use/1",amount="0.5").status_code,302)
        with self.m.db(True) as c: c.execute("UPDATE events SET time=datetime('now','-15 seconds') WHERE kind='manual'")
        self.assertEqual(self.post("/use/1",amount="1").status_code,302)
        self.assertEqual(self.read("SELECT remaining FROM products")[0]["remaining"],17)
        last=self.read("SELECT id FROM events ORDER BY id DESC")[0]["id"]
        self.assertEqual(self.post(f"/undo/{last}").status_code,302)
        self.assertEqual(self.read("SELECT remaining FROM products")[0]["remaining"],19)
        self.assertEqual(self.client.post("/scan",json={"tag":"ignored"},headers={"X-Scan-Key":"synthetic"}).status_code,404)
        self.assertEqual(self.client.get("/kiosk").status_code,404)
        self.assertEqual(self.client.get("/csv/transactions.csv").status_code,200)
    def test_transfer_from_existing_pi_database_and_safety_backup(self):
        self.post("/add",name="Synthetic purchase",price="75")
        self.post("/use/1",amount="0.5")
        with self.m.db(True) as c:
            c.execute("UPDATE products SET tag='legacy-jar',original_tag='legacy-jar' WHERE id=1")
        snapshot=self.client.get("/backup").data
        before=self.read("SELECT * FROM products")
        self.post("/correct/1",grams="3")
        response=self.post("/restore/preview",database=(io.BytesIO(snapshot),"pi-backup.db"))
        self.assertEqual(response.status_code,200,response.text[:500])
        token=re.search(r'name="token" value="([^"]+)"',response.text).group(1)
        self.assertEqual(self.post("/restore/confirm",token=token,confirm="restore").status_code,302)
        self.assertEqual(self.read("SELECT * FROM products"),before)
        self.assertTrue(list((self.m.ROOT/"backups").glob("pre-restore-*.db")))
    def test_folder_backup_retention_catchup_and_wrong_volume(self):
        folder=self.root/"external"; folder.mkdir()
        instant=[datetime(2030,1,1,12,tzinfo=timezone.utc)]
        self.m.now=lambda:instant[0]
        form=dict(frequency="daily",at="07:00",retention="1",destination="both",folder_path=str(folder))
        self.assertEqual(self.post("/backup/settings",**form).status_code,302)
        self.assertEqual(self.post("/backup/now").status_code,302)
        copies=folder/"FlowerLedger"
        manual=next(copies.glob("manual-*.db"))
        with sqlite3.connect(manual) as c: self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0],"ok")
        self.assertEqual(self.client.get("/backup/file/"+manual.name+"?location=usb:folder").data,manual.read_bytes())
        moved=self.root/"unplugged"; folder.rename(moved)
        instant[0]=datetime(2030,1,3,12,tzinfo=timezone.utc)
        self.m.maintain()
        self.assertFalse(folder.exists())
        self.assertTrue((self.m.ROOT/"backups"/"scheduled-20300103T070000.db").exists())
        self.assertNotEqual(self.m.backup_config()["usb_last_slot"],"20300103T070000")
        moved.rename(folder)
        self.m.maintain()
        self.assertEqual(len(list(copies.glob("scheduled-*.db"))),1)
        self.assertTrue((copies/"scheduled-20300103T070000.db").exists())
        self.assertEqual(self.m.backup_config()["usb_last_slot"],"20300103T070000")
        with patch.object(self.m,"folder_identity",return_value="wrong-volume"):
            self.assertEqual(self.post("/backup/now").status_code,302)
        self.assertEqual(len(list(copies.glob("manual-*.db"))),1)
    def test_session_host_and_csrf(self):
        self.m.app.config.update(DESKTOP_HOST="127.0.0.1:12345",DESKTOP_TOKEN="secret")
        url="http://127.0.0.1:12345"
        self.assertEqual(self.client.get("/",base_url=url).status_code,403)
        self.assertEqual(self.client.get("/desktop/start/secret",base_url="http://evil.local").status_code,403)
        self.assertEqual(self.client.get("/desktop/start/wrong",base_url=url).status_code,404)
        self.assertEqual(self.client.get("/desktop/start/secret",base_url=url).status_code,302)
        self.assertEqual(self.client.get("/",base_url=url).status_code,200)
        self.assertEqual(self.client.post("/add",base_url=url,data={"name":"bad","price":"80"}).status_code,403)
        self.assertEqual(self.client.get("/backup",base_url="http://evil.local").status_code,403)

if __name__=="__main__": unittest.main()
