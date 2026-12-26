import unittest
from unittest.mock import patch
from email.message import Message
import daily as d

class Test(unittest.TestCase):
    def test_queue(self):
        d.queue()
        with patch.object(d,'ENV',{}), patch.object(d,'request') as req:
            d.post()
            req.assert_not_called()

    def test_meta(self):
        h=Message()
        with patch.object(d,'request',return_value=(b'<title>Example</title><meta name="description" content="guide"><link rel="canonical" href="/">',h)):
            self.assertEqual(d.page(d.ROOT),[])
            h['X-Robots-Tag']='noindex'
            self.assertEqual(d.page(d.ROOT+'blog'),['canonical','robots'])

    def test_private_destinations(self):
        for s in ['https://example.com/',d.ROOT+'../test',d.ROOT+'a?b']:
            with self.assertRaises(ValueError): d.local(s)

    def test_schedule(self):
        row=dict(text='Test safety guide',approved=True,date=str(d.TODAY),page='safety-tips')
        rows=[dict(row,approved=False),dict(row,date='2020-01-01'),dict(row,date='2099-01-01')]
        env=dict(FB_TOKEN='fake',FB_VERSION='v22.0',FB_PAGE='123',TG_TOKEN='123:abc',TG_CHANNEL='test')
        with patch.object(d,'ENV',env),patch.object(d,'queue',return_value=rows),patch.object(d,'page',return_value=[]),patch.object(d,'reserve',return_value=False) as reserve,patch.object(d,'request',return_value=(b'{"id":1,"ok":true}',{})) as send:
            d.post()
            reserve.assert_not_called()
            rows.extend([row,row])
            d.post()
            send.assert_not_called()
            reserve.return_value=True
            d.post()
            self.assertEqual(send.call_count,2)

    def test_xml(self):
        raw=b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://www.ads-sl.com/</loc></url></urlset>'
        with patch.object(d,'request',return_value=(raw,{})):
            self.assertEqual(d.urls(d.ROOT+'sitemap.xml'),[d.ROOT])
