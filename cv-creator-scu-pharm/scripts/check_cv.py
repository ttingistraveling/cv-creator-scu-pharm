"""Read-only DOCX style review. Findings need human review, never auto-rewrite."""
import argparse
from collections import Counter
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
HAN = re.compile(r'[㐀-鿿]')
CN = {'黑体', 'SimHei', 'Heiti SC', '宋体', 'SimSun', 'Songti SC', '微软雅黑', 'Microsoft YaHei'}
RULES = {
    '中点拼接': r'·',
    '装饰性分隔': r'(?<=[^\s\d])\s+/\s+(?=[^\s\d])|[|｜]',
    '冒号标签': r'^(?!\s*(?:电话|邮箱)\s*[：:])\s*[一-龥]{2,10}\s*[：:]',
    '设问式开头': r'^\s*(为什么|为何|如何)',
    '空泛或重复标签': r'^\s*(总结反思|核心优势|能力提升|成果展示|项目名称|负责内容)(?:[\s：:]|$)',
    '兴趣来源套话': r'产生.{0,6}兴趣|浓厚.{0,3}兴趣|激发.{0,6}兴趣',
}

def missing_contributions(root):
    # E10 成果题名为 12 pt，署名行另有 195 pt 导师制表位。
    active = False
    pending = None
    for n, p in enumerate(root.iter(W+'p'), 1):
        text = ''.join(t.text or '' for t in p.iter(W+'t')).strip()
        if p.find(W+'pPr/'+W+'pBdr/'+W+'bottom') is not None:
            if pending:
                yield pending
                pending = None
            active = text == '学术成果'
        elif active and text:
            size = p.find(W+'r/'+W+'rPr/'+W+'sz')
            tabs = p.findall(W+'pPr/'+W+'tabs/'+W+'tab')
            if text.startswith('个人贡献') and text[4:].strip():
                pending = None
            elif size is not None and size.get(W+'val') == '24' and not any(
                    t.get(W+'pos') == '3900' for t in tabs):
                if pending:
                    yield pending
                pending = n
    if pending:
        yield pending


def review(path):
    findings = Counter()
    with ZipFile(path) as doc:
        for part in doc.namelist():
            if not re.fullmatch(r'word/(document|header\d+|footer\d+)\.xml', part):
                continue
            root = ET.fromstring(doc.read(part))
            if part == 'word/document.xml':
                issue = '学术成果缺少个人贡献'
                for n in missing_contributions(root):
                    if findings[issue] < 3:
                        print(f'{part} 第 {n} 段  {issue}')
                    findings[issue] += 1
            for n, p in enumerate(root.iter(W+'p'), 1):
                issues = set()
                chunks = []
                for run in p.iter(W+'r'):
                    t = ''.join(node.text or '' for node in run.findall(W+'t'))
                    chunks.append(t)
                    fonts = run.find(W+'rPr/'+W+'rFonts')
                    for key, needed, allowed in [
                        ('eastAsia', HAN.search(t), CN),
                        ('ascii', re.search('[A-Za-z0-9]', t), {'Times New Roman'}),
                    ]:
                        if not needed:
                            continue
                        name = fonts.get(W+key) if fonts is not None else None
                        if not name:
                            issues.add(key+' 需核对继承字体')
                        elif name not in allowed:
                            issues.add(key+' 字体 '+name)
                text = ''.join(chunks)
                issues.update(k for k, pattern in RULES.items() if re.search(pattern, text))
                for issue in sorted(issues):
                    if findings[issue] < 3:
                        print(f'{part} 第 {n} 段  {issue}')
                    findings[issue] += 1
    return findings

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    results = review(parser.parse_args().file)
    print(f'共 {sum(results.values())} 项待复核，每类最多显示三处。仍需预览成品。')
    raise SystemExit(int(bool(results)))
