"""Inspect final ZIP contents before publication. Never log matched values."""
import io
import re
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

config = Path.home() / '.local/share/cv-creator-scu-pharm'
private = {str(Path.home()) + '/', str(Path.home()).replace('/', '\\') + '\\'}
for filename in ('author.txt', 'private-terms.txt'):
    file = config / filename
    if file.is_file():
        private.update(s.strip() for s in file.read_text(encoding='utf8').splitlines() if s.strip())
patterns = {
    'personal name': r"""(?:姓名|学生|申请人|作者)["' ]*[:：]["' ]*(?!姓名|申请人|示例|本人|同学|测试)[一-龥]{2,4}(?![一-龥])""",
    'local path': r'(?i)(?:/Users/|/home/|[a-z]:[\\/]Users[\\/])[^/\\\s]+[/\\]',
    'phone': r'(?<![a-zA-Z0-9])1[3-9]\d[- ]?\d{4}[- ]?\d{4}(?![a-zA-Z0-9])',
    'email': r'(?i)[\w.+-]+@(?!example\.com\b)[\w.-]+\.[a-z]{2,}',
    'credential': r'gh[pousr]_[\w]{25,}|sk-[\w-]{30,}|AKIA[A-Z0-9]{16}|BEGIN (?:\w+ )?PRIVATE KEY',
    'identity number': r'(?<!\d)\d{6}(?:19|20)\d{10}[0-9Xx](?!\d)',
}
allowed = set("""SKILL.md LICENSE cv cv.cmd requirements.txt 使用说明.md agents/openai.yaml
references/advisor.md references/content.md references/e10.md references/email.md references/intake.md
assets/E10.docx assets/huaxi/clock-background.png assets/huaxi/clock-engraving.png assets/huaxi/clock.svg
assets/huaxi/pharmacy.jpg assets/huaxi/pharmacy.png assets/huaxi/scu.jpg assets/huaxi/scu.png assets/huaxi/section-mark.png
scripts/balance_e10.py scripts/bootstrap.py scripts/check_cv.py scripts/course_skills.py scripts/cv_runtime.py
scripts/fill_e10.py scripts/runtime-lock.json scripts/word_fonts.py scripts/write_email.py""".split())


def check(text):
    if any(term.casefold() in text.casefold() for term in private):
        raise ValueError('private term')
    for label, pattern in patterns.items():
        if re.search(pattern, text):
            raise ValueError(label)


def inspect(name, raw):
    if name.endswith('.docx'):
        with ZipFile(io.BytesIO(raw)) as doc:
            for part in doc.namelist():
                check(part)
                inspect(part, doc.read(part))
        return
    if name.endswith(('.png', '.jpg')):
        if any(term.encode() in raw for term in private):
            raise ValueError('private image metadata')
        return
    text = raw.decode('utf8')
    check(text)
    if name.endswith(('.xml', '.rels')):
        root = ElementTree.fromstring(text)
        if any(tag.tag.endswith(('}creator', '}lastModifiedBy')) and tag.text for tag in root.iter()):
            raise ValueError('template author')
        check(''.join(root.itertext()))


def audit(path):
    seen = set()
    needles = [v.encode() for v in private]
    with ZipFile(path) as archive:
        for i, member in enumerate(archive.infolist(), 1):
            name = member.filename
            check(name)
            if member.is_dir():
                continue
            folder, _, relative = name.partition('/')
            if folder != 'cv-creator-scu-pharm' or '..' in relative.split('/'):
                raise ValueError('unexpected archive path')
            if relative.startswith('.runtime/'):
                if relative.startswith('.runtime/python/') and ('__pycache__' in relative or relative.endswith('.pyc')):
                    raise ValueError('runtime bytecode')
                raw = archive.read(member)
                if any(term in raw for term in needles):
                    raise ValueError('runtime private term')
                continue
            if relative not in allowed or relative in seen:
                raise ValueError('unexpected file at index %d' % i)
            seen.add(relative)
            try:
                inspect(relative, archive.read(member))
            except ValueError as error:
                raise ValueError('%s: %s' % (relative, error)) from None
    if seen != allowed:
        raise ValueError('missing required files: ' + ', '.join(sorted(allowed - seen)))
    print('Privacy checks passed:', path.name)


if __name__ == '__main__':
    for argument in sys.argv[1:]:
        audit(Path(argument))
