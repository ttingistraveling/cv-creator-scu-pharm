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
}

def review(path):
    findings = Counter()
    with ZipFile(path) as doc:
        for part in doc.namelist():
            if not re.fullmatch(r'word/(document|header\d+|footer\d+)\.xml', part):
                continue
            root = ET.fromstring(doc.read(part))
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
