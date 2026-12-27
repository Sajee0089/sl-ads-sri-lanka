"""Standard-library only. Never publish scraped listing content."""
import os, sys, re, json, hashlib, datetime as dt
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit, urljoin
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = 'https://www.ads-sl.com/'
ENV = os.environ
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=5.5))).date()

class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def photo(row, link):
    name=row['image']
    if not re.fullmatch('[a-z0-9-]{1,48}',name): raise ValueError('invalid asset')
    path=Path(__file__).with_name(name+'.jpg')
    if path.is_symlink() or not 1024 < path.stat().st_size < 5000000: raise ValueError('asset size')
    raw=path.read_bytes()
    if not raw.startswith(b'\xff\xd8\xff'): raise ValueError('invalid jpeg')
    if ENV.get('FB_PHOTO_MODE')=='daily' and ENV.get('FB_SKIP_LINK')=='yes': link=''
    caption=row['text']+'\n\n'+link+'\n\nAI-generated illustration.'
    return (caption,raw)

def request(url, data=None, token=None):
    headers = {'User-Agent':'AdsSL-Audit/1.0'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    if isinstance(data,tuple):
        caption,raw=data
        boundary=hashlib.sha256(raw).hexdigest()
        headers['Content-Type']='multipart/form-data; boundary='+boundary
        data=(f'--{boundary}\r\nContent-Disposition: form-data; name="message"\r\n\r\n{caption}\r\n'
              f'--{boundary}\r\nContent-Disposition: form-data; name="source"; filename="photo.jpg"\r\n'
              'Content-Type: image/jpeg\r\n\r\n').encode()+raw+f'\r\n--{boundary}--\r\n'.encode()
    elif data is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(data).encode()
    with build_opener(Direct).open(Request(url,data,headers),timeout=35 if isinstance(data,bytes) else 9) as r:
        raw = r.read(2000001)
        if len(raw)>2000000 or r.status not in (200,201):
            raise ValueError('unexpected response')
        return raw,r.headers

def local(url):
    p = urlsplit(url)
    if not url.startswith(ROOT) or p.query or p.fragment or '..' in url or '\\' in url or any(x.isspace() for x in url):
        raise ValueError('invalid site URL')
    return url

class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canon, self.robots, self.desc, self.title, self.inside = [], '', '', '', False
    def handle_starttag(self,tag,attrs):
        a = dict(attrs)
        if tag=='title': self.inside=True
        if tag=='link' and 'canonical' in (a.get('rel') or '').lower().split():
            self.canon.append(a.get('href') or '')
        if tag=='meta':
            name=(a.get('name') or '').lower()
            if name in ('robots','googlebot'): self.robots+=' '+(a.get('content') or '')
            if name=='description': self.desc=a.get('content') or ''
    def handle_data(self,s):
        if self.inside: self.title+=s
    def handle_endtag(self,tag):
        if tag=='title': self.inside=False

def page(url):
    raw,h=request(local(url))
    head=Head()
    head.feed(raw.decode('utf8','replace'))
    problems=[]
    if [urljoin(url,x) if x else '' for x in head.canon]!=[url]: problems.append('canonical')
    if re.search(r'\b(noindex|none)\b',head.robots+' '+','.join(h.get_all('X-Robots-Tag',[])),re.I): problems.append('robots')
    if not head.title.strip(): problems.append('title')
    if not head.desc.strip(): problems.append('description')
    if ENV.get('FB_PHOTO_MODE')=='daily' and url in {ROOT+p for p in ('blog','posting-rules','safety-tips')} and problems and set(problems)<= {'canonical','description'}:
        print('::warning::Destination metadata issues: '+', '.join(problems)+'. Photo will omit the link.')
        ENV['FB_SKIP_LINK']='yes'
        return []
    return problems

def urls(url):
    raw,_=request(local(url))
    if b'<!DOCTYPE' in raw.upper(): raise ValueError('doctype')
    root=ET.fromstring(raw)
    if root.tag.split('}')[-1] not in ('sitemapindex','urlset'): raise ValueError('sitemap')
    return [local(x.text.strip()) for x in root.findall('./*/{*}loc')]

def queue(series=False):
    rows=json.loads(Path(__file__).with_name('series.json' if series else 'queue.json').read_text())
    for row in rows:
        if row['page'] not in ('safety-tips','posting-rules','blog'): raise ValueError('unapproved destination')
        if not re.fullmatch(r"[A-Za-z0-9 ,.!?'-]{10,240}",row['text']) or re.search(r'\d{6}|\w\.\w',row['text']):
            raise ValueError('review copy')
        if 'image' in row: photo(row, ROOT+row['page'])
        if series:
            if row.get('image') not in ('galle','ella','colombo'): raise ValueError('missing photo')
        else: dt.date.fromisoformat(row['date'])
    return rows

def audit():
    maps=urls(ROOT+'sitemap.xml')
    if not maps: raise ValueError('empty sitemap')
    sample={'home':ROOT,'blog hub':ROOT+'blog','safety':ROOT+'safety-tips','posting rules':ROOT+'posting-rules'}
    preview=digest(TODAY,12)
    lines=['Digest preview: '+('ready' if preview else 'no recent changes'),'## Ads SL · '+str(TODAY),'Sitemap entries: '+str(len(maps))]
    for k,prefix in [('blog/','blog'),('ad/','ads-'),('district/','district')]:
        parts=[u for u in maps if u.startswith(ROOT+'sitemaps/'+prefix)]
        choices=[u for u in (urls(parts[TODAY.toordinal()%len(parts)]) if parts else maps) if u.startswith(ROOT+k)]
        if choices: sample[k+' sample']=choices[TODAY.toordinal()%len(choices)]
        else: lines.append('No sample for '+k)
    failed=False
    for label,url in sample.items():
        try: issues=page(url)
        except HTTPError as e: issues=['HTTP '+str(e.code)]
        except Exception: issues=['fetch failed']
        failed |= bool(issues)
        lines.append('- '+label+' ('+hashlib.sha256(url.encode()).hexdigest()[:8]+'): '+(', '.join(issues) or 'OK'))
    lines.append('Approved items: '+str(sum(r.get('approved') is True for r in queue())))
    lines.append('Checks initial HTML only. Google indexing is unknown.')
    print('\n'.join(lines))
    if ENV.get('GITHUB_STEP_SUMMARY'):
        with open(ENV['GITHUB_STEP_SUMMARY'],'a') as f: print('\n'.join(lines),file=f)
    if failed: raise ValueError('review audit')

def reserve(key):
    base='https://api.github.com/repos/'+ENV['GITHUB_REPOSITORY']+'/git/'
    ref='tags/ads-sl-sent-'+key
    try:
        request(base+'ref/'+ref,token=ENV['GH_TOKEN'])
        return False
    except HTTPError as e:
        if e.code!=404: raise
    request(base+'refs',{'ref':'refs/'+ref,'sha':ENV['GITHUB_SHA']},ENV['GH_TOKEN'])
    return True

def post(series=False):
    if series:
        due=daily_photo()
    else:
        due=sorted((r for r in queue() if r.get('approved') is True and 0 <= (TODAY-dt.date.fromisoformat(r['date'])).days <= 2),key=lambda r:r['date'])
    for channel in (('FB',) if series else ('FB','TG')):
        token=ENV.get(channel+'_TOKEN')
        if not token and series: raise ValueError('missing token')
        if not token: continue
        for r in due:
            link=ROOT+r['page']
            key=channel.lower()+'-'+hashlib.sha256((link+r['text']).encode()).hexdigest()[:20]
            if series: key='fb-photo-'+TODAY.isoformat()
            if page(link): raise ValueError('destination')
            if channel=='FB':
                version,account=ENV['FB_VERSION'],ENV['FB_PAGE']
                if not re.fullmatch(r'v\d+\.\d+',version) or not account.isdigit(): raise ValueError('configuration')
                if series:
                    if account!='1174442845742316': raise ValueError('wrong destination')
                    identity=json.loads(request(f'https://graph.facebook.com/{version}/me?fields=id',token=token)[0])
                    if identity.get('id')!=account: raise ValueError('wrong token')
                endpoint=f'https://graph.facebook.com/{version}/{account}/feed'
                body={'message':r['text'],'link':link}
                if 'image' in r:
                    endpoint=f'https://graph.facebook.com/{version}/{account}/photos'
                    body=photo(r,link)
                auth=token
            else:
                if not re.fullmatch(r'\d+:[\w-]+',token): raise ValueError('configuration')
                endpoint='https://api.telegram.org/bot'+token+'/sendMessage'
                body={'chat_id':ENV['TG_CHANNEL'],'text':r['text']+'\n'+link}
                auth=None
            if not reserve(key): continue
            print('Reserved',key)
            result=json.loads(request(endpoint,body,auth)[0])
            if not (result.get('id') if channel=='FB' else result.get('ok')): raise ValueError('delivery')
            print('Delivered',key)
            break

def digest(end,week):
    # Only count distinct listing URLs. Never use titles, images, dates of
    # publication or contact information from advertiser submissions.
    start=end-dt.timedelta(days=7)
    parts=[u for u in urls(ROOT+'sitemap.xml') if re.fullmatch(r'ads-[1-9][0-9]*[.]xml',u.removeprefix(ROOT+'sitemaps/'))]
    if not 1<=len(parts)<=30: raise ValueError('unexpected ad sitemap count')
    changed=set()
    for u in parts:
        raw,_=request(local(u))
        if b'<!DOCTYPE' in raw.upper(): raise ValueError('doctype')
        tree=ET.fromstring(raw)
        if tree.tag.split('}')[-1]!='urlset': raise ValueError('ad sitemap')
        for item in tree.findall('{*}url'):
            loc=item.findtext('{*}loc','').strip()
            stamp=item.findtext('{*}lastmod','').strip()
            if not stamp or not loc.startswith(ROOT+'ad/'): continue
            if start<=dt.date.fromisoformat(stamp[:10])<end: changed.add(loc)
    if not changed:
        print('No dated listing updates this week. Skipping.')
        return []
    tips=['Viewing a room? Take a friend and ask about the deposit before paying.',
          'Selling something? Check your bank balance before handing it over.',
          'Planning a stay? Confirm the total price and the cancellation terms.']
    dates=start.strftime('%d %b')+' to '+(end-dt.timedelta(days=1)).strftime('%d %b %Y')
    text=f'Ads SL weekly update, {dates}. Listings marked as updated in our sitemap: {len(changed)}. '+tips[week%3]
    return [dict(period=end.isoformat(),page='safety-tips',image=['galle','colombo','ella'][week%3],text=text)]

def daily_photo():
    start=ENV.get('FB_PHOTOS_START','').strip()
    if not start or start.lower()=='off': return []
    days=(TODAY-dt.date.fromisoformat(start)).days
    if days<0: return []
    rows=queue(series=True)
    row=rows[days%len(rows)]
    if days>=len(rows) and days%7==0:
        report=digest(TODAY,days)
        if report: return report
    return [row]

if __name__=='__main__':
    try: {'audit':audit,'post':post,'daily-photo':lambda:post(True)}[sys.argv[1]]()
    except Exception as e:
        print('Stopped safely:',type(e).__name__,getattr(e,'code',''), 'Check configuration and any reserved post before retrying.')
        sys.exit(1)
