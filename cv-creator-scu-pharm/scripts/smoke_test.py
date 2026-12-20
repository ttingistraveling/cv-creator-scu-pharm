"""Run a complete temporary E10 export with fictional input."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv_runtime

if __name__ == '__main__':
    cv_runtime.use_environment()
    import pymupdf

    scripts = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix='E10 demo ') as folder:
        dest = Path(folder) / '示例简历.docx'
        for tool, args in [('fill_e10', [scripts.parent / 'examples/demo.json', dest]),
                           ('check_cv', [dest])]:
            subprocess.run([sys.executable, '-E', '-s', '-B', scripts / (tool + '.py'), *args],
                           check=True)
        with pymupdf.open(dest.with_suffix('.pdf')) as pdf:
            text = ''.join(pdf[0].get_text().split())
            if len(pdf) != 1 or not all(x in text for x in ('示例同学', '个人贡献', '独立绘制示例图2')):
                raise RuntimeError('示例简历页数或个人贡献校验失败')
    print('通过：Word、单页 PDF、学术成果贡献和格式质检')
