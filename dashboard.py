"""Local, read-only FoxOn dashboard for the daily Markdown archive."""
import json
import re
import sys
import webbrowser
from datetime import datetime
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT.parent / '技术情报日报'
PORT = 8740
HOME = f'http://127.0.0.1:{PORT}/'
FILE = re.compile(r'\d{4}-\d\d-\d\d(?:-\d{6})?\.md')
LINK = re.compile(r'\[(.*)\]\(<(https?://[^\s<>]+)>\)')
ASSETS = {'/':('index.html','text/html'), '/app.js':('app.js','text/javascript'),
          '/style.css':('style.css','text/css'), '/radar.svg':('radar.svg','image/svg+xml')}

def unescape(s):
    return re.sub(r'\\(.)',r'\1',s)

def parse(name, raw):
    lines = [s.strip() for s in raw.splitlines() if s.strip()]
    start, end, count, mode = re.search(
        r'(.{16}) 至 (.{16})（本机时间） · 窗口内 (\d+) 条 · 精选 \d+ 条 · (.*)',lines[1]).groups()
    dt = lambda x:datetime.strptime(x,'%Y-%m-%d %H:%M')
    result = dict(name=name, date=end, hours=round((dt(end)-dt(start)).total_seconds()/3600),
                  count=int(count), mode=mode, leads=[], sources=[], items=[])
    category = ''
    item = None
    for line in lines[2:]:
        if line.startswith('## '):
            category = line[3:]
            item = None
        elif line.startswith('- ') and category=='今日必看':
            if m:=LINK.search(line):
                result['leads'].append(m[2])
        elif line.startswith('- ') and category=='采集记录':
            result['sources'].append(unescape(line[2:]))
        elif line.startswith('### '):
            item = None
            if m:=LINK.fullmatch(line[4:]):
                item = dict(title=unescape(m[1]),url=m[2],cat=category,tags=[],summary='',label='',tip='')
        elif item is not None:
            if m:=re.fullmatch(r'(.+) · (\d{4}-\d\d-\d\d \d\d:\d\d)(.*?) · 推荐分 (\d+)',line):
                item.update(source=m[1],time=m[2],detail=m[3].removeprefix(' · '),score=int(m[4]))
                result['items'].append(item)
            elif m:=re.match(r'\*\*(.+?)\*\*\s*(.*)',line):
                if m[1]=='关注方向':
                    tags,_,item['tip']=m[2].partition('。')
                    item['tags']=tags.split('、')
                elif not item['summary'] or m[1] in ('中文导读','AI 摘要'):
                    item.update(label=m[1],summary=unescape(m[2]))
    return result

@lru_cache(maxsize=512)
def cached(path, modified):
    return parse(path.name,path.read_text('utf-8-sig'))

def archive():
    reports,errors=[],[]
    for p in REPORTS.glob('*.md'):
        if not FILE.fullmatch(p.name) or p.is_symlink():
            continue
        try:
            data=cached(p,p.stat().st_mtime_ns)
            reports.append({k:data[k] for k in ('name','date','hours','count','mode')} |
                           {'total':len(data['items'])})
        except (OSError,AttributeError,ValueError,IndexError):
            errors.append(p.name)
    reports.sort(key=lambda r:(r['date'],len(r['name']),r['name']),reverse=True)
    return dict(reports=reports,errors=errors)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}'):
            return self.send_error(403)
        route=self.path.split('?')[0]
        kind='application/json'
        try:
            if route in ASSETS:
                name,kind=ASSETS[route]
                body=(ROOT/'web'/name).read_bytes()
            elif route=='/api/archive':
                body=json.dumps(archive(),ensure_ascii=False).encode()
            elif route.startswith(('/api/report/','/download/')) and FILE.fullmatch(route.split('/')[-1]):
                p=REPORTS/route.split('/')[-1]
                if p.is_symlink():
                    return self.send_error(403)
                if route.startswith('/download/'):
                    body=p.read_bytes()
                    kind='text/markdown'
                else:
                    body=json.dumps(cached(p,p.stat().st_mtime_ns),ensure_ascii=False).encode()
            else:
                return self.send_error(404)
        except (OSError,AttributeError,ValueError,IndexError):
            return self.send_error(404)
        self.send_response(200)
        if kind=='text/markdown':
            self.send_header('Content-Disposition',f'attachment; filename="{p.name}"')
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__=='__main__':
    launch='--open' in sys.argv
    try:
        server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    except OSError:
        if launch and b'FoxOn' in urlopen(HOME,timeout=2).read(1024):
            webbrowser.open(HOME)
            sys.exit()
        raise
    print(HOME,flush=True)
    if launch:
        webbrowser.open(HOME)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
