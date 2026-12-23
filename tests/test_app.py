import tempfile, unittest, os, threading, json, urllib.request, urllib.error, http.cookiejar
from pathlib import Path
import app

class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        app.DB=Path(self.tmp.name)/"test.sqlite3"
        app.PASSWORD="test-password-long-123"
        app.LIVE=True
        app.EMAIL_ENABLED=False
        app.RATE.clear(); app.SESSIONS.clear()
        app.init()
        self.server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
        app.BASE_URL=f"http://127.0.0.1:{self.server.server_port}"
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def request(self,path,data=None,origin=True):
        headers={}
        if data is not None:
            headers["Content-Type"]="application/json"
            if origin:headers["Origin"]=app.BASE_URL
        req=urllib.request.Request(app.BASE_URL+path,headers=headers,data=json.dumps(data).encode() if data is not None else None)
        try:
            with self.client.open(req) as r:return r.status,r.read()
        except urllib.error.HTTPError as r:return r.code,r.read()
    def lead(self,email="test@example.com"):
        return dict(name="Demo",email=email,country="CO",lang="es",experience="advanced",topics=["forex","stocks"],adult=True,consent=True,email_optin=True,source="test",campaign="test")
    def login(self):
        self.assertEqual(self.request("/api/admin/login",{"password":app.PASSWORD})[0],200)
    def test_private_crm_and_capture(self):
        self.assertEqual(self.request("/api/admin/leads")[0],401)
        self.assertEqual(self.request("/api/register",self.lead(),origin=False)[0],403)
        self.assertEqual(self.request("/api/register",self.lead())[0],200)
        self.assertEqual(self.request("/api/register",self.lead())[0],200)
        self.login()
        rows=json.loads(self.request("/api/admin/leads")[1])["leads"]
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]["score"],70)
        self.assertEqual(self.request("/api/admin/lead",dict(id=rows[0]["id"],stage="engaged",notes="Demo"))[0],200)
        self.assertIn(b"engaged",self.request("/api/admin/export")[1])
        self.assertEqual(self.request("/api/admin/delete",dict(id=rows[0]["id"]))[0],200)
        self.assertEqual(self.request("/api/register",self.lead())[0],200)
        self.assertEqual(json.loads(self.request("/api/admin/leads")[1])["leads"],[])
    def test_double_optin_and_unsubscribe(self):
        app.capture(self.lead())
        with app.db() as c: token=c.execute("SELECT unsubscribe_token FROM leads").fetchone()[0]
        self.assertEqual(self.request("/api/preferences",dict(token=token,action="confirm"))[0],200)
        with app.db() as c:self.assertEqual(c.execute("SELECT count(*) FROM outbox").fetchone()[0],4)
        self.request("/api/preferences",dict(token=token,action="unsubscribe"))
        with app.db() as c:
            self.assertEqual(c.execute("SELECT email_optin FROM leads").fetchone()[0],0)
            self.assertEqual(c.execute("SELECT count(*) FROM outbox WHERE state='pending'").fetchone()[0],0)
    def test_validation_and_disabled(self):
        d=self.lead();d["adult"]=False
        self.assertEqual(self.request("/api/register",d)[0],400)
        app.LIVE=False
        self.assertEqual(self.request("/api/register",self.lead())[0],503)
        self.assertEqual(self.request("/")[0],200)
        self.assertEqual(self.request("/../app.py")[0],404)
    def test_calendar(self):
        self.login();d=dict(title="Test",channel="TikTok",lang="es",body="Texto",date="2026-12-22",status="draft")
        self.assertEqual(self.request("/api/admin/content",d)[0],200)
        rows=json.loads(self.request("/api/admin/content")[1])["items"];self.assertEqual(len(rows),1)
        self.assertEqual(self.request("/api/admin/content",{**d,"id":rows[0]["id"],"status":"published"})[0],200)
    def test_csv_safety(self):
        self.assertEqual(app.csv_safe("=1+1"),"'=1+1")
    def test_retention(self):
        app.capture(self.lead())
        with app.db() as c:c.execute("UPDATE leads SET updated='2020-01-01T00:00:00+00:00'")
        self.assertEqual(app.prune(),1)

    def test_password_change(self):
        path="/api/admin/password"
        new="Solo para pruebas locales 2027"
        data=dict(current=app.PASSWORD,new=new,repeat=new)
        self.assertEqual(self.request(path,data)[0],401)
        self.login()
        original=self.client
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.login()
        self.assertEqual(self.request(path,data,False)[0],403)
        for changes,status in [({"current":"wrong"},403),({"new":"short","repeat":"short"},400),
                               ({"repeat":"wrong"},400),({"new":app.PASSWORD,"repeat":app.PASSWORD},400)]:
            self.assertEqual(self.request(path,{**data,**changes})[0],status)
        stale=app.SESSIONS.copy()
        self.assertEqual(self.request(path,data)[0],200)
        self.assertFalse(app.SESSIONS)
        self.assertEqual(self.request("/api/admin/leads")[0],401)
        self.client=original
        app.SESSIONS.update(stale)
        self.assertEqual(self.request("/api/admin/leads")[0],401)
        app.init()
        self.assertEqual(self.request("/api/admin/login",dict(password=app.PASSWORD))[0],401)
        self.assertEqual(self.request("/api/admin/login",dict(password=new))[0],200)
        self.assertEqual(self.request("/api/admin/leads")[0],200)
        self.assertNotIn(new.encode(),app.DB.read_bytes())
        other="Otra frase de pruebas diferente"
        self.assertEqual(self.request(path,dict(current=new,new=other,repeat=other))[0],200)
        self.assertEqual(self.request("/api/admin/login",dict(password=new))[0],401)
        self.assertEqual(self.request("/api/admin/login",dict(password=other))[0],200)

    def test_local_recovery(self):
        import reset_admin
        from unittest.mock import patch
        self.login()
        phrase="Recuperación con datos ficticios"
        with patch.dict(os.environ,DATABASE_PATH=str(app.DB)),patch("sys.stdin.isatty",return_value=True),patch.object(reset_admin,"getpass",return_value=phrase):
            reset_admin.main()
        self.assertEqual(self.request("/api/admin/leads")[0],401)
        self.assertEqual(self.request("/api/admin/login",dict(password=phrase))[0],200)

if __name__=="__main__": unittest.main()
