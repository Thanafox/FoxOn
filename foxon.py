"""FoxOn command line. Use 'python foxon.py --help' for usage."""
import argparse
import getpass
import os
import subprocess
import sys
import warnings

from settings import DEFAULTS, ROOT, endpoint, read_local, resolve, write_local
from scheduler import apply_schedule


def show(cfg):
    print('FoxOn  ·  当前有效设置')
    print('AI 摘要    ', 'on' if cfg.ai else 'off')
    print('接口地址   ', cfg.url)
    print('模型       ', cfg.model)
    print('密钥       ', '已配置' if cfg.key else ('本机免密' if cfg.local else '未配置'))
    print('计划设置   ', 'on' if cfg.auto else 'off', cfg.time, '（本机时间）')
    print('任务名称   ', cfg.task)
    if cfg.ai and not (cfg.key or cfg.local):
        print('缺少密钥，将使用原文摘录。')


def read_key(stdin):
    if stdin:
        key = sys.stdin.readline().strip()
    else:
        with warnings.catch_warnings():
            warnings.simplefilter('error',getpass.GetPassWarning)
            key = getpass.getpass('API Key（输入隐藏）: ').strip()
    if not key:
        raise ValueError('密钥不能为空，移除本地密钥请用 --clear-key')
    return key


def configure(args):
    local = read_local()
    changes = {k:v for k,v in {
        'FOXON_AI_ENABLED':args.ai, 'FOXON_AI_URL':args.url,
        'FOXON_AI_MODEL':args.model, 'FOXON_AUTO_RUN':args.auto,
        'FOXON_RUN_TIME':args.time
    }.items() if v is not None}
    if args.url is not None and endpoint(args.url)!=endpoint(local.get('FOXON_AI_URL',DEFAULTS['FOXON_AI_URL'])):
        if os.getenv('FOXON_AI_KEY') and 'FOXON_AI_URL' not in os.environ:
            raise ValueError('请先清除进程中的 FOXON_AI_KEY，或将 FOXON_AI_URL 和新密钥一起设置。')
        if local.pop('FOXON_AI_KEY',None):
            print('接口变更，旧的本地密钥将被移除。') 
    if args.clear_key:
        local.pop('FOXON_AI_KEY',None)
    if args.key or args.key_stdin:
        changes['FOXON_AI_KEY'] = read_key(args.key_stdin)
    if not changes and not args.clear_key:
        show(resolve(local))
        return
    conflicts = [k for k,v in changes.items() if k in os.environ and os.environ[k] != v]
    if conflicts:
        raise ValueError('请先移除冲突的环境变量：'+', '.join(conflicts))
    local.update(changes)
    resolve(local,{})  # validate the saved settings even when environment overrides them
    cfg = resolve(local)
    if args.auto is not None or args.time is not None:
        print('Windows 计划任务', apply_schedule(cfg))
    write_local(local)
    show(cfg)


def main():
    p = argparse.ArgumentParser(prog='foxon',description='FoxOn · 聚焦技术情报')
    sub = p.add_subparsers(dest='op',required=True)
    sub.add_parser('show',help='查看配置（隐藏密钥，不检查系统任务）')
    c = sub.add_parser('config',help='保存本机设置，调整时间或开关时同步 Windows 任务')
    c.add_argument('--ai',choices=['on','off'],help='AI 摘要开关')
    c.add_argument('--url',help='兼容 Chat Completions 的基础地址或完整地址')
    c.add_argument('--model',help='服务商提供的模型名')
    key = c.add_mutually_exclusive_group()
    key.add_argument('--key',action='store_true',help='交互输入密钥，保存至本机 .env')
    key.add_argument('--key-stdin',action='store_true',help='从标准输入读取一行密钥')
    key.add_argument('--clear-key',action='store_true',help='移除 .env 中的密钥')
    c.add_argument('--auto',choices=['on','off'],help='自动运行开关')
    c.add_argument('--time',metavar='HH:MM',help='本地每日运行时间，24 小时制')
    sub.add_parser('schedule',help='将有效的计划设置同步到 Windows')
    r = sub.add_parser('run',help='立即生成日报')
    r.add_argument('--hours',type=int,choices=[24,48,72])
    sub.add_parser('web',help='启动并打开本地看板')
    sub.add_parser('package',help='生成只含发布文件的 ZIP')
    args = p.parse_args()
    try:
        if args.op=='show':
            show(resolve())
        elif args.op=='config':
            configure(args)
        elif args.op=='schedule':
            print('Windows 计划任务',apply_schedule(resolve()))
        elif args.op=='package':
            from release import package
            print(package())
        else:
            cmd = ['dashboard.py','--open'] if args.op=='web' else ['main.py']
            if args.op=='run' and args.hours:
                cmd.extend(['--hours',str(args.hours)])
            return subprocess.call([sys.executable,'-X','utf8',*cmd],cwd=ROOT)
    except (OSError,ValueError,RuntimeError,EOFError,getpass.GetPassWarning,subprocess.TimeoutExpired) as e:
        p.exit(1,f'FoxOn 设置失败，请检查输入及终端权限。{e}\n')


if __name__=='__main__':
    sys.exit(main())
