"""Build a source archive from a fixed list, never by recursively zipping the installation."""
from zipfile import ZipFile, ZIP_DEFLATED
from settings import ROOT

FILES = (
    '.env.example', '.gitignore', 'README.md', 'LICENSE', 'config.example.json',
    'main.py', 'sources.py', 'dashboard.py', 'settings.py', 'scheduler.py',
    'foxon.py', 'release.py', 'foxon.cmd', 'dashboard.cmd', 'run.cmd', 'schedule.ps1',
    'web/app.js', 'web/index.html', 'web/style.css', 'web/radar.svg',
    'docs/screenshots/dashboard.png', 'docs/screenshots/focus.png', 'docs/screenshots/detail-dark.png',
    'test_radar.py', 'test_dashboard.py', 'test_settings.py',
)


def package(folder=ROOT/'dist'):
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/'FoxOn.zip'
    temp=target.with_suffix('.tmp')
    with ZipFile(temp,'w',compression=ZIP_DEFLATED) as z:
        for name in FILES:
            path=ROOT/name
            if path.resolve()!=path or not path.is_file():
                raise ValueError('Invalid release file: '+name)
            z.write(path,'FoxOn/'+name)
    temp.replace(target)
    return target
