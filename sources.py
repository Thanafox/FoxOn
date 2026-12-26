import json, re, html
import urllib.request as http
from urllib.parse import urlencode, urlsplit
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed

def clean(s):
    s = re.sub(r'<(script|style)\b.*?</\1>', '', s or '', flags=re.I|re.S)
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ', s)).split())

def timestamp(s):
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        d = parsedate_to_datetime(s)
    return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())

def read(url):
    req = http.Request(url, headers={"User-Agent":"FoxOn/2.0 (personal RSS reader)"})
    for attempt in range(2):
        try:
            with http.urlopen(req, timeout=25) as r:
                return r.read(6000000)
        except OSError as exc:
            if attempt or getattr(exc,'code',0) in (403,404,429):
                raise

def collect(name, kind, url):
    raw = read(url)
    rows = []
    def add(category, title, link, date, summary='', heat=0, detail=''):
        if not title or not link or urlsplit(link).scheme not in ('http','https'):
            return
        rows.append(dict(category=category, source=name, title=clean(title)[:180],
                         url=link.strip(), ts=timestamp(date), body=clean(summary)[:600],
                         heat=heat, detail=detail))
    if kind == 'rss':
        root = ET.fromstring(raw)
        for node in root.iter():
            node.tag = node.tag.split('}')[-1]
        for x in root.findall('.//item') + root.findall('.//entry'):
            try:
                link = x.findtext('link') or x.find('link').get('href')
                add('技术新闻', x.findtext('title'), link, x.findtext('pubDate') or x.findtext('published') or x.findtext('updated') or x.findtext('date'),
                    x.findtext('description') or x.findtext('summary') or x.findtext('content'))
            except (ValueError,TypeError,AttributeError):
                continue
        if not rows:
            raise ValueError("未解析到 RSS 条目")
        return rows
    data = json.loads(raw)
    if kind == 'gh':
        for x in data['items']:
            add('开源项目', x['full_name'], x['html_url'], x['created_at'], x['description'],
                x['stargazers_count'], f"新建 · {x['language'] or '语言未知'} · ★ {x['stargazers_count']}")
    elif kind == 'release':
        for x in data:
            if x['published_at'] and not x['prerelease']:
                add('开源项目', name+' '+x['tag_name'], x['html_url'], x['published_at'], x['body'], detail='正式发布')
    elif kind == 'hn':
        for x in data['hits']:
            add('社区热点', x.get('title'), 'https://news.ycombinator.com/item?id='+x['objectID'],
                x['created_at'], x.get('story_text'), x['points'], f"{x['points']} 分 · {x.get('num_comments')} 条评论")
    elif kind == 'papers':
        for y in data:
            x = y['paper']
            add('科研论文', x['title'], 'https://arxiv.org/abs/'+x['id'], x['publishedAt'], x.get('summary'), x.get('upvotes',0), '论文摘要')
    return rows

def fetch(cfg, start):
    jobs = [(k,'rss',v) for k,v in cfg['feeds'].items()]
    date = datetime.fromtimestamp(start,timezone.utc).date()
    jobs += [('GitHub','gh','https://api.github.com/search/repositories?'+urlencode(
        dict(q=f'created:>={date} stars:>=3 fork:false',sort='stars',per_page=100))),
        ('Hacker News','hn','https://hn.algolia.com/api/v1/search?'+urlencode(
        dict(tags='story',numericFilters=f'created_at_i>{start},points>10',hitsPerPage=100))),
        ('HF Papers','papers','https://huggingface.co/api/daily_papers?limit=100')]
    jobs += [(repo,'release',f'https://api.github.com/repos/{repo}/releases?per_page=10') for repo in cfg['repos']]
    rows, status = [], {}
    with ThreadPoolExecutor(10) as pool:
        work = {pool.submit(collect,*job):job[0] for job in jobs}
        for f in as_completed(work):
            try:
                items = f.result()
                rows.extend(items)
                status[work[f]] = len(items)
            except Exception as e:
                status[work[f]] = str(e)[:100]
    return rows, status
