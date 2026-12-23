from html.parser import HTMLParser
from urllib.parse import urlsplit,parse_qs
import unittest
import test_app

class Landing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))

class LandingTests(unittest.TestCase):
    setUp=test_app.AppTests.setUp
    tearDown=test_app.AppTests.tearDown
    request=test_app.AppTests.request
    def test_whatsapp_before_form(self):
        code,html=self.request('/masterclass?utm_source=instagram')
        self.assertEqual(code,200)
        doc=Landing()
        doc.feed(html.decode())
        wa=next(i for i,(tag,a) in enumerate(doc.tags) if tag=='a' and a.get('class')=='wa')
        form=next(i for i,(tag,a) in enumerate(doc.tags) if tag=='form')
        self.assertLess(wa,form)
        url=urlsplit(doc.tags[wa][1]['href'])
        self.assertEqual((url.scheme,url.netloc,url.path),('https','wa.me','/573103363830'))
        self.assertNotIn('me inscribí',parse_qs(url.query)['text'][0])
        self.assertEqual(doc.tags[form][1]['action'],'/api/event')
        self.assertEqual(len([a for tag,a in doc.tags if tag=='h1']),1)
        for tag,attrs in doc.tags:
            if tag=='img':
                status,payload=self.request(attrs['src'])
                self.assertEqual(status,200)
                self.assertEqual(payload[8:12],b'WEBP')
                self.assertTrue(attrs['alt'])
