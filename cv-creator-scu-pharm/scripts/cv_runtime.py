"""Shared CLI bootstrap. No package installs or shell configuration changes."""
import os
from pathlib import Path
import platform
import shutil
import sys

BUNDLE = Path(__file__).resolve().parents[1] / '.runtime'
HOME = Path.home()


def bundled():
    return sys.platform == 'darwin' and platform.machine() == 'arm64' and BUNDLE.is_dir()



VENV = HOME / '.local/share/cv-creator-scu-pharm/venv'


KEY = platform.system() + '-' + platform.machine().lower().replace('amd64', 'x86_64')
CACHE = VENV.parent / 'portable' / KEY
LIBS = CACHE / ('libs-v1-' + sys.implementation.cache_tag)
OFFICE = CACHE / 'office-26.8.3'


def cached_office(folder):
    if not folder.is_dir():
        return None
    if sys.platform == 'darwin':
        paths = [folder / 'LibreOffice.app/Contents/MacOS/soffice']
    elif os.name == 'nt':
        paths = folder.rglob('program/soffice.exe')
    else:
        paths = folder.glob('opt/libreoffice*/program/soffice')
    return next((str(p) for p in paths if p.is_file() and os.access(p, os.X_OK)), None)


def use_environment():
    if bundled():
        prefix = BUNDLE / 'python'
        python = prefix / 'bin/python3'
        if not python.is_file():
            raise RuntimeError('内置 Python 不完整，请重新解压整个离线包')
    elif LIBS.is_dir():
        sys.path.insert(0, str(LIBS))
        return
    else:
        prefix = VENV
        python = VENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if python.is_file() and Path(sys.prefix).resolve() != prefix.resolve():
        os.execv(str(python), [str(python), '-E', '-s', '-B', *sys.argv])


def set_local_author(doc):
    # Local metadata only. Never use this value as the applicant's name.
    doc.core_properties.author = doc.core_properties.last_modified_by = ''
    path = VENV.parent / 'author.txt'
    if path.is_file():
        author = path.read_text(encoding='utf-8').strip()
        if author:
            doc.core_properties.author = author
            doc.core_properties.last_modified_by = author


def find_office():
    explicit = os.getenv('CV_SOFFICE')
    if explicit:
        office = shutil.which(os.path.expanduser(explicit))
        if not office:
            raise RuntimeError('CV_SOFFICE 未指向可执行程序，请修正路径或取消设置')
        return office
    if bundled():
        office = BUNDLE / 'LibreOffice.app/Contents/MacOS/soffice'
        if not office.is_file() or not os.access(office, os.X_OK):
            raise RuntimeError('内置 LibreOffice 不完整或不可执行，请重新解压离线包')
        return str(office)
    cached = cached_office(OFFICE)
    if cached:
        return cached
    for cmd in ('soffice', 'libreoffice'):
        path = shutil.which(cmd)
        if path:
            return path
    candidates = []
    if sys.platform == 'darwin':
        candidates = [root / 'LibreOffice.app/Contents/MacOS/soffice'
                      for root in (Path('/Applications'), HOME / 'Applications')]
        candidates.append(HOME / '.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/soffice')
    elif os.name == 'nt':
        candidates = [Path(os.environ[k]) / 'LibreOffice/program/soffice.exe'
                      for k in ('ProgramFiles', 'ProgramFiles(x86)') if os.environ.get(k)]
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    raise RuntimeError('未找到 LibreOffice，请安装或将 CV_SOFFICE 设为 soffice 可执行文件路径')


if __name__ == '__main__':
    use_environment()
    print('Python', sys.executable)
    import docx
    import pymupdf
    print('python-docx', docx.__version__, 'PyMuPDF', pymupdf.VersionBind)
    print('LibreOffice', find_office())
