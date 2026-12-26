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

    def test_photo(self):
        r=d.queue()[0]
        body=d.photo(r,d.ROOT+r['page'])
        with patch.object(d,'build_opener') as opener:
            response=opener.return_value.open.return_value.__enter__.return_value
            response.read.return_value=b'{}'
            response.status=200
            d.request('https://example.com/photos',body,'fake')
            data=opener.return_value.open.call_args.args[0].data
            self.assertIn(b'name="source"',data)
            self.assertIn(b'AI-generated illustration.',data)
            self.assertIn(b'https://www.ads-sl.com/safety-tips',data)
            self.assertIn(body[1],data)
        with self.assertRaises(ValueError): d.photo(dict(r,image='../asset'),d.ROOT)

    def test_fb_only(self):
        row=dict(d.queue()[0],approved=True,date=str(d.TODAY))
        env=dict(FB_TOKEN='fake',FB_VERSION='v27.0',FB_PAGE='123')
        with patch.object(d,'ENV',env),patch.object(d,'queue',return_value=[row]),patch.object(d,'page',return_value=[]),patch.object(d,'reserve',return_value=True),patch.object(d,'request',return_value=(b'{"id":1}',{})) as send:
            d.post()
            self.assertEqual(send.call_count,1)
            self.assertTrue(send.call_args.args[0].endswith('/123/photos'))

    def test_daily_window(self):
        rows=d.queue(series=True)
        self.assertEqual(len({r['text'] for r in rows}),30)
        with patch.object(d,'ENV',{}),patch.object(d,'digest',return_value=[]):
            self.assertEqual(d.daily_photo(),[])
            d.ENV['FB_PHOTOS_START']='off'
            self.assertEqual(d.daily_photo(),[])
            for day in range(-1,91):
                d.ENV['FB_PHOTOS_START']=str(d.TODAY-d.dt.timedelta(days=day))
                self.assertEqual(d.daily_photo(),[rows[day%30]] if day>=0 else [])

    def test_photo_schedule(self):
        env=dict(FB_TOKEN='fake',FB_VERSION='v27.0',FB_PAGE='1174442845742316',FB_PHOTOS_START=str(d.TODAY),TG_TOKEN='123:abc')
        with patch.object(d,'ENV',env),patch.object(d,'page',return_value=[]),patch.object(d,'reserve',side_effect=[True,False]),patch.object(d,'request',return_value=(b'{"id":"1174442845742316"}',{})) as req:
            d.post(True)
            d.post(True)
            self.assertEqual(req.call_count,3)
            self.assertEqual(d.reserve.call_args.args[0],'fb-photo-'+d.TODAY.isoformat())
            self.assertTrue(req.call_args_list[1].args[0].endswith('/photos'))
            self.assertEqual(req.call_args_list[1].args[1][1],d.Path(d.__file__).with_name('galle.jpg').read_bytes())
            env['FB_PAGE']='123'
            with self.assertRaises(ValueError): d.post(True)

    def test_ongoing(self):
        raw=b'<urlset><url><loc>https://www.ads-sl.com/ad/private-title</loc><lastmod>2027-04-01</lastmod></url></urlset>'
        end=d.dt.date(2027,4,5)
        with patch.object(d,'ENV',{'FB_PHOTOS_START':str(end-d.dt.timedelta(weeks=12))}),patch.object(d,'TODAY',end),patch.object(d,'urls',return_value=[d.ROOT+'sitemaps/ads-1.xml']),patch.object(d,'request',return_value=(raw,{})):
            row=d.daily_photo()[0]
            self.assertIn('sitemap: 1.',row['text'])
            self.assertNotIn('private',str(row))
            self.assertEqual(d.digest(end+d.dt.timedelta(days=7),13),[])
