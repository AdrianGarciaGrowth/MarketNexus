import app
from test_app import AppTests as Base
from unittest.mock import patch
import unittest
del Base
import test_app

class EventTests(unittest.TestCase):
    setUp=test_app.AppTests.setUp
    tearDown=test_app.AppTests.tearDown
    request=test_app.AppTests.request
    lead=test_app.AppTests.lead
    login=test_app.AppTests.login
    def test_class(self):
        d={**self.lead(),"event":True}
        self.assertEqual(self.request("/masterclass")[0],200)
        self.assertEqual(self.request("/api/admin/event")[0],401)
        self.assertEqual(self.request("/api/event",d)[0],503)
        with patch.object(app,"EMAIL_ENABLED",True),patch.object(app.smtplib,"SMTP") as smtp,patch.object(app,"SMTP_USER","sender@example.com"):
            for _ in range(2): self.assertEqual(self.request("/api/event",d)[0],200)
            self.assertEqual(app.send_due()["sent"],1)
            with app.db() as c:
                token=c.execute("select token from webinar").fetchone()[0]
                self.assertEqual(c.execute("select email_optin from leads").fetchone()[0],0)
            self.assertTrue(app.event_preferences(token,"confirm"))
            self.login()
            settings={"starts":"2099-12-01T16:00:00-05:00","room":"https://example.org/private-room"}
            for _ in range(2): self.assertEqual(self.request("/api/admin/event",settings)[0],200)
            self.assertNotIn(b"private-room",self.request("/api/event")[1])
            self.assertEqual(app.send_due()["sent"],1)
            body=smtp.return_value.__enter__.return_value.send_message.call_args.args[0].get_content()
            self.assertIn("wa.me/573103363830",body)
            self.assertNotIn("private-room",body)
            with app.db() as c:self.assertEqual(c.execute("select count(*) from outbox where state='pending'").fetchone()[0],2)
            app.event_preferences(token,"unsubscribe")
            with app.db() as c:self.assertEqual(c.execute("select count(*) from webinar").fetchone()[0],0)

    def test_google(self):
        with patch.object(app,'SECURE',True),patch.object(app,'EVENT_KEY','x'*40):
            self.assertEqual(self.request('/api/event-worker',{'action':'next'})[0],403)
            self.assertFalse(app.event_ready())
            app.worker_request(dict(action='heartbeat',quota=5))
            self.assertTrue(app.event_ready())
            self.assertEqual(self.request('/api/event',{**self.lead(),'event':True})[0],200)
            m=app.worker_request(dict(action='next'))
            self.assertEqual(m['to'],'test@example.com')
            self.assertFalse(app.worker_request(dict(action='next')))
            app.worker_request(dict(action='sent',id=m['id'],claim=m['claim']))
            with app.db() as c:self.assertEqual(c.execute('SELECT state FROM outbox').fetchone()[0],'sent')

            self.assertIn("Confirmar mi inscripción",m["html"])
            for step in range(4):
                with app.db() as c:
                    if step: c.execute("UPDATE outbox SET updated='2020-01-01T00:00:00+00:00'")
                self.assertEqual(self.request('/api/event/resend',{'email':m['to']})[0],200)
                nxt=app.worker_request(dict(action='next'))
                self.assertEqual(bool(nxt),step in (1,2))
                if nxt:app.worker_request(dict(action='sent',id=nxt['id'],claim=nxt['claim']))

    def test_whatsapp(self):
        import json
        route='/api/admin/whatsapp'
        self.assertEqual(self.request(route,{'stage':'sent'})[0],401)
        with patch.object(app,'EMAIL_ENABLED',True):
            self.assertEqual(self.request('/api/event',{**self.lead(),'event':True})[0],200)
        with app.db() as c:
            token=c.execute('select token from webinar').fetchone()[0]
        self.login()
        def row():
            return json.loads(self.request('/api/admin/event')[1])['rows'][0]
        r=row()
        self.assertEqual(r['wa'],'waiting')
        self.assertNotIn(token,str(r))
        def mark(stage,**kwargs):
            return self.request(route,dict(id=r['id'],stage=stage,**kwargs))[0]
        self.assertEqual(mark('requested'),200)
        self.assertEqual(mark('sent'),400)
        self.assertEqual(row()['wa'],'requested')
        res=self.request('/api/preferences',dict(event=True,action='confirm',token=token))
        self.assertEqual(json.loads(res[1])['ref'],r['ref'])
        settings=dict(starts='2099-09-01T20:00:00+00:00',room='https://example.org/class')
        app.set_event(settings)
        self.assertEqual(mark('sent',**settings),200)
        self.assertEqual(row()['wa'],'sent')
        app.set_event(dict(settings,room='https://example.org/other'))
        self.assertEqual(row()['wa'],'requested')
        self.assertEqual(mark('sent',**settings),400)
        app.event_preferences(token,'unsubscribe')
        with app.db() as c:
            self.assertEqual(c.execute('select count(*) from whatsapp').fetchone()[0],0)

    def test_campaign(self):
        import json
        path='/api/admin/campaign'
        payload=dict(start='2027-01-25',channels=['Instagram','Facebook','YouTube','TikTok'])
        self.assertEqual(self.request(path,payload)[0],401)
        self.login()
        self.assertEqual(self.request(path,{**payload,'channels':[]})[0],400)
        for expected in [56,0]:
            r=self.request(path,payload)
            self.assertEqual(json.loads(r[1])['added'],expected)
        rows=json.loads(self.request('/api/admin/content')[1])['items']
        self.assertEqual(len(rows),56)
        self.assertEqual(rows[-1]['date'],'2027-02-07')
        self.assertEqual(len({(r['channel'],r['day']) for r in rows}),56)
        self.assertTrue(all(r['status']=='draft' for r in rows))
        self.assertEqual(sum('utm_source=facebook' in r['body'] for r in rows),14)

    def test_investment_registration(self):
        html=self.request('/masterclass')[1].decode()
        self.assertIn('<select name="topic"><option value="stocks">Bolsa de Valores</option><option value="investments">Inversiones</option>',html)
        with patch.object(app,'event_ready',return_value=True):
            data={**self.lead(),'event':True,'topics':['investments']}
            self.assertEqual(self.request('/api/event',data)[0],200)
        with app.db() as c:
            self.assertEqual(c.execute('select interests from webinar').fetchone()[0],'["investments"]')
