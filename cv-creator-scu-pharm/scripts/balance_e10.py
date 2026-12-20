"""Balance E10 paragraph spacing from measured PDF extents. Never modify the input."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from . import cv_runtime
else:
    import cv_runtime

if __name__ == '__main__':
    cv_runtime.use_environment()

from docx import Document
from docx.shared import Pt
import pymupdf

ROOT = Path(__file__).resolve().parents[1]


def adjust(doc, factor):
    """Distribute space by hierarchy. Keep related labels and text together."""
    # The identity block is a table, excluded from doc.paragraphs.
    # Positive values are spare points. Negative values compress up to one unit.
    weights = []
    after_heading = False
    for p in doc.paragraphs:
        fmt = p.paragraph_format
        before = (fmt.space_before or Pt(0)).pt
        heading = bool(p._p.xpath('./w:pPr/w:pBdr/w:bottom[@w:val="single"]'))
        continuation = bool(fmt.left_indent and p.runs and not p.runs[0].text.strip())
        if heading:
            weight = 1.35
        elif after_heading or before >= 5:
            weight = 1.0
        elif continuation:
            weight = .35
        elif fmt.left_indent:
            weight = .85
        else:
            weight = .65
        weights.append(weight)
        after_heading = heading
    total = sum(weights)
    for p, weight in zip(doc.paragraphs, weights):
        fmt = p.paragraph_format
        before = (fmt.space_before or Pt(0)).pt
        line = fmt.line_spacing
        if factor >= 0:
            extra = factor * weight / total
            leading = min(5, extra*.25) if hasattr(line, 'pt') else 0
            fmt.space_before = Pt(before + extra - leading)
            if leading:
                fmt.line_spacing = Pt(line.pt + leading)
        else:
            fmt.space_before = Pt(before * (1 + factor * .72))
            if hasattr(line, 'pt'):
                size = max((r.font.size.pt for r in p.runs if r.font.size), default=11)
                reduction = min(1.4, max(0, line.pt-1.2*size))
                fmt.line_spacing = Pt(line.pt + factor * reduction)


def measure(path):
    with pymupdf.open(path) as pdf:
        page = pdf[0]
        if abs(page.rect.height-842) > 3 or abs(page.rect.width-595) > 3:
            raise ValueError('需要 A4 纵向 E10 文档')
        words = page.get_text('words')
        if not words:
            raise ValueError('无法读取 PDF 文字')
        # Exclude the floating clock tower. Include the masthead logos and portrait.
        tops = [w[1] for w in words] + [i['bbox'][1] for i in page.get_image_info()
                                       if i['bbox'][2]-i['bbox'][0] < 100]
        bottom = page.rect.height - max(w[3] for w in words)
        text = ''.join(''.join(pg.get_text().split()) for pg in pdf)
        return len(pdf), min(tops), bottom, text


def balance(source, dest):
    target = dest.with_suffix('.pdf')
    if ROOT in dest.resolve().parents or dest.suffix.lower() != '.docx':
        raise ValueError('请在技能目录外指定新的 DOCX 文件')
    if dest.exists() or target.exists():
        raise FileExistsError('输出已存在，请换用新文件名')
    office = cv_runtime.find_office()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        env = os.environ.copy()
        if sys.platform == 'darwin' and not env.get('FONTCONFIG_FILE'):
            cfg = folder/'fonts.conf'
            cfg.write_text('<fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir>'
                           '<dir>~/Library/Fonts</dir><cachedir prefix="xdg">fontconfig</cachedir></fontconfig>')
            env['FONTCONFIG_FILE'] = str(cfg)

        def trial(factor):
            doc = Document(source)
            if len(doc.sections) != 1 or not doc.tables:
                raise ValueError('仅支持单节 E10 简历')
            cv_runtime.set_local_author(doc)
            adjust(doc, factor)
            sec = doc.sections[0]
            sec.top_margin = Pt(27)
            sec.bottom_margin = Pt(28)
            file = folder/f'cv-{factor:.6f}.docx'
            doc.save(file)
            subprocess.run([office, '-env:UserInstallation='+(folder/'profile').as_uri(),
                            '--headless','--convert-to','pdf','--outdir',tmp,str(file)],
                           env=env, check=True, timeout=60, stdout=subprocess.PIPE)
            pages, top, bottom, text = measure(file.with_suffix('.pdf'))
            return pages, top, bottom, text, file

        initial = trial(0)
        goal = 34.5  # Last visible baseline area of the approved E10 PDF.
        count = len(Document(source).paragraphs)
        if not count:
            raise ValueError('没有可排版的正文')
        if initial[0] > 1 or initial[2] < goal-2:
            low, high = -1., 0.
            best = trial(low)
            if best[0] > 1:
                raise ValueError('收紧间距后仍超页，请先精简内容。未删除文字或覆盖文件。')
            if best[2] < goal-3:
                raise ValueError('页底留白不足，请先精简内容')
        else:
            low, high = 0., max(0,initial[2]-goal)*1.4
            best = initial
        if (best[2]-goal)/count > 14:
            print('材料较少。请复核技能和规划是否已充分体现现有材料。')
        rate = 1.0 if low >= 0 else max(1, count*4)
        for _ in range(10):
            gap = best[2]-goal
            if gap <= 1.5:
                break
            step = gap/rate
            value = low+step if low+step < high else (low+high)/2
            result = trial(value)
            if result[0] > 1 or result[2] < goal-1.5:
                high = value
                if result[0] == 1:
                    rate = max(.1,(best[2]-result[2])/(value-low))
            else:
                rate = max(.1,(best[2]-result[2])/(value-low))
                low, best = value, result
        if abs(best[2]-goal)>3 or abs(best[1]-initial[1])>.5:
            raise ValueError('上下边界偏离 E10，请检查分页与段落设置')
        if best[3] != initial[3]:
            raise ValueError('排版前后 PDF 提取文本不一致，请检查原稿')
        dest.parent.mkdir(parents=True, exist_ok=True)
        for original, out in [(best[4], dest), (best[4].with_suffix('.pdf'), target)]:
            with original.open('rb') as inp, out.open('xb') as fp:
                shutil.copyfileobj(inp,fp)
        print(f'原稿 {initial[0]} 页，成稿 1 页。上方留白 {best[1]:.1f} pt，下方留白 {best[2]:.1f} pt。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('dest',type=Path)
    args = parser.parse_args()
    balance(args.source,args.dest)
