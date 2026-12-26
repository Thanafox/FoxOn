"""Local settings for the FoxOn CLI and report generator. No network calls."""
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / '.env'
DEFAULTS = {
    'FOXON_AI_ENABLED': 'off',
    'FOXON_AI_URL': 'https://api.deepseek.com',
    'FOXON_AI_MODEL': 'deepseek-flash',
    'FOXON_AI_KEY': '',
    'FOXON_AUTO_RUN': 'off',
    'FOXON_RUN_TIME': '08:00',
    'FOXON_TASK_NAME': 'FoxOn-Daily',
}


def read_local(path=LOCAL):
    values = {}
    if path.exists():
        for n, line in enumerate(path.read_text('utf-8-sig').splitlines(), 1):
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            name, sep, value = line.partition('=')
            name = name.strip()
            if not sep or name not in DEFAULTS:
                raise ValueError(f'.env 第 {n} 行不是有效的 FoxOn 设置')
            values[name] = value.strip()
    return values


def write_local(values, path=LOCAL):
    lines = []
    for k in DEFAULTS:
        if k in values:
            if len((values[k]+'!').splitlines()) != 1:
                raise ValueError(f'{k} 必须是单行文本')
            lines.append(f'{k}={values[k]}\n')
    with tempfile.NamedTemporaryFile('w', dir=path.parent, prefix='.env.', suffix='.tmp',
                                     encoding='utf8', delete=False) as f:
        tmp = Path(f.name)
        try:
            f.writelines(lines)
            f.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def switch(s):
    if s.lower() in ('on','true','1','yes'):
        return True
    if s.lower() in ('off','false','0','no'):
        return False
    raise ValueError('开关只接受 on/off、true/false、1/0 或 yes/no')


def endpoint(url):
    try:
        u = urlsplit(url)
        local = u.hostname in ('127.0.0.1','localhost','::1')
        valid = (u.hostname and (u.scheme == 'https' or (local and u.scheme == 'http'))
                 and u.port != 0 and u.username is None and not u.password
                 and not re.search(r'[\s\\?#]', url))
    except ValueError:
        valid = False
    if not valid:
        raise ValueError('请提供 HTTPS 地址，勿附带凭据、查询或片段。本机接口也允许 HTTP。')
    base = url.rstrip('/')
    return base if base.endswith('/chat/completions') else base+'/chat/completions'


@dataclass(frozen=True)
class Settings:
    ai: bool
    url: str
    model: str
    key: str = field(repr=False)
    auto: bool
    time: str
    task: str

    @property
    def deepseek(self):
        return urlsplit(self.url).netloc.lower() in ('api.deepseek.com','api.deepseek.com:443')

    @property
    def local(self):
        return urlsplit(self.url).hostname in ('127.0.0.1','localhost','::1')


def resolve(values=None, env=None):
    if values is None:
        values = read_local()
    if env is None:
        env = os.environ
    merged = {**DEFAULTS, **values, **{k:env[k] for k in DEFAULTS if k in env}}
    url = endpoint(merged['FOXON_AI_URL'])
    # Never silently reuse an API key from a different configuration layer on a new endpoint.
    key = merged['FOXON_AI_KEY']
    if 'FOXON_AI_URL' in env and 'FOXON_AI_KEY' not in env:
        if url != endpoint(values.get('FOXON_AI_URL',DEFAULTS['FOXON_AI_URL'])):
            key = ''
    if not key and urlsplit(url).netloc.lower() in ('api.deepseek.com','api.deepseek.com:443'):
        key = env.get('DEEPSEEK_API_KEY','')
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',merged['FOXON_RUN_TIME']):
        raise ValueError('运行时间应为 24 小时制 HH:MM，例如 08:30')
    if not re.fullmatch(r'[\w.-]{1,100}',merged['FOXON_TASK_NAME']):
        raise ValueError('任务名称无效')
    if not merged['FOXON_AI_MODEL'].strip():
        raise ValueError('模型名称不能为空')
    if key and (not key.isascii() or not key.isprintable() or ' ' in key):
        raise ValueError('密钥不能包含空格、控制字符或非 ASCII 字符')
    return Settings(switch(merged['FOXON_AI_ENABLED']),url,merged['FOXON_AI_MODEL'],
                    key,switch(merged['FOXON_AUTO_RUN']),merged['FOXON_RUN_TIME'],
                    merged['FOXON_TASK_NAME'])
