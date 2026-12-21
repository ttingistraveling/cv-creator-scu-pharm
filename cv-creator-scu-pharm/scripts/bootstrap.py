"""Prepare user-local, verified dependencies. No resume data goes to download tools."""
from pathlib import Path
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

if __package__:
    from . import cv_runtime as rt
else:
    import cv_runtime as rt

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / 'runtime-lock.json').read_text(encoding='utf-8'))
TOOLS = {'make': 'fill_e10', 'check': 'check_cv', 'doctor': 'cv_runtime',
         'balance': 'balance_e10', 'email': 'write_email'}


def packages(key, minor):
    return LOCK['common'] + [LOCK['lxml'][key][str(minor)], LOCK['pymupdf'][key]]


def transfer(url, out):
    subprocess.run(['curl.exe' if os.name == 'nt' else 'curl', '-q', '-fsSL',
                    '--proto', '=https', '--retry', '2', '--connect-timeout', '20',
                    '--max-time', '900', '-o', str(out), url], check=True)


def fetch(item, dest):
    url, digest = item
    print('准备本地组件', url.rsplit('/', 1)[-1], flush=True)
    transfer(url, dest)
    sha = hashlib.sha256()
    with dest.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(chunk)
    if sha.hexdigest() != digest:
        dest.unlink()
        raise ValueError('SHA-256 校验失败，已停止使用该下载文件')


def publish(src, dest):
    try:
        src.rename(dest)
    except OSError:
        if not dest.is_dir():
            raise


def libraries():
    rt.LIBS.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=rt.LIBS.parent) as tmp:
        stage = Path(tmp) / 'packages'
        for n, item in enumerate(packages(rt.KEY, sys.version_info.minor)):
            wheel = Path(tmp) / f'{n}.whl'
            fetch(item, wheel)
            with ZipFile(wheel) as z:
                z.extractall(stage)
        subprocess.run([sys.executable, '-I', '-S', '-B', '-c',
                        'import sys; sys.path.insert(0,sys.argv[1]); import docx,pymupdf,lxml.etree',
                        str(stage)], check=True)
        publish(stage, rt.LIBS)


def office():
    rt.OFFICE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=rt.OFFICE.parent) as tmp:
        base = Path(tmp)
        item = LOCK['office'][rt.KEY]
        src = base / item[0].rsplit('/', 1)[-1]
        try:
            fetch(item, src)
        except subprocess.CalledProcessError:
            fetch((item[0].replace('/libreoffice/stable/', '/libreoffice/old/'), item[1]), src)
        stage = base / 'office'
        stage.mkdir()
        run = lambda *args: subprocess.run(args, check=True)
        if sys.platform == 'darwin':
            mount = base / 'volume'
            run('hdiutil', 'attach', '-readonly', '-nobrowse', '-mountpoint', mount, src)
            try:
                app = stage / 'LibreOffice.app'
                run('ditto', mount / app.name, app)
                run('codesign', '--verify', '--deep', '--strict', app)
            finally:
                run('hdiutil', 'detach', mount)
        elif os.name == 'nt':
            # Administrative extraction creates an image, not a system installation.
            run('msiexec.exe', '/a', src, '/qn', '/norestart', 'TARGETDIR=' + str(stage))
        else:
            run('tar', '-xzf', src, '-C', base)
            for deb in sorted(base.glob('*/DEBS/*.deb')):
                run('dpkg-deb', '-x', deb, stage)
        if not rt.cached_office(stage):
            raise RuntimeError('解包后没有找到 LibreOffice，未更改系统安装')
        publish(stage, rt.OFFICE)


def prepare(action, args):
    if action == 'check':
        return
    try:
        import docx, pymupdf, lxml.etree
    except (ImportError, OSError):
        if rt.KEY not in LOCK['office'] or not 10 <= sys.version_info.minor <= 14:
            raise RuntimeError('当前平台缺少可用的 Python 组件') from None
        libraries()
    if action == 'email' or (action == 'make' and '--draft' in args):
        return
    try:
        rt.find_office()
    except RuntimeError:
        if os.getenv('CV_SOFFICE') or rt.bundled() or rt.KEY not in LOCK['office']:
            raise
        office()


if __name__ == '__main__':
    rt.use_environment()
    action = sys.argv[1] if len(sys.argv) > 1 else 'doctor'
    if action not in TOOLS:
        raise SystemExit('cv doctor | make | balance | check | email')
    args = sys.argv[2:]
    prepare(action, args)
    raise SystemExit(subprocess.call([sys.executable, '-E', '-s', '-B',
                                      HERE / (TOOLS[action] + '.py'), *args]))
