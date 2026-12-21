"""Write an editable email draft with the application letter paragraph style."""
from datetime import date, datetime
import argparse
import json
import re
from pathlib import Path

if __package__:
    from . import cv_runtime
else:
    import cv_runtime

if __name__ == '__main__':
    cv_runtime.use_environment()

from docx import Document
if __package__:
    from .word_fonts import apply_fonts
else:
    from word_fonts import apply_fonts
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


def configure_paragraphs(doc):
    normal = doc.styles['Normal']
    fmt = normal.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.space_before = fmt.space_after = Pt(0)
    fmt.left_indent = fmt.right_indent = Pt(0)
    fmt.line_spacing = 1.0
    props = normal.element.get_or_add_pPr()
    for tag, value in [('bidi', '0'), ('adjustRightInd', '1'), ('snapToGrid', '1')]:
        flag = OxmlElement('w:' + tag)
        flag.set(qn('w:val'), value)
        props.insert_element_before(flag, 'w:spacing')
    props.get_or_add_ind().set(qn('w:firstLineChars'), '200')
    # Header and signature paragraphs override the body indent.
    flush = doc.styles.add_style('Letter Flush', normal.type)
    flush.base_style = normal
    flush.element.get_or_add_pPr().get_or_add_ind().set(qn('w:firstLineChars'), '0')


def line(value):
    if not isinstance(value, str) or len(value.strip().splitlines()) != 1 or '\t' in value:
        raise ValueError('每段应为一行非空文字')
    return value.strip()


def subject_for(data):
    if data.get('subject'):
        return line(data['subject'])
    year = str(data.get('year', ''))
    if not re.fullmatch(r'[0-9]{4}', year):
        raise ValueError('请提供四位入学年份')
    return f"{year}年研究生自荐-四川大学-{line(data.get('name'))}"


def signature_lines(data):
    name, contact = data.get('name'), data.get('contact')
    day = date.fromisoformat(data['send_date']) if data.get('send_date') else None
    # Read earlier drafts that stored the signature as free-form lines.
    for item in data.get('signature', []):
        value = line(item)
        if re.fullmatch(r'\d{4}年\d{1,2}月\d{1,2}日', value):
            day = day or datetime.strptime(value, '%Y年%m月%d日').date()
        elif value.startswith(('联系方式', '手机', '电话', '邮箱')) or '@' in value or value.isdigit():
            contact = contact or re.sub(r'^联系方式[：:]\s*', '', value)
        elif not name:
            name = re.sub(r'^学生[：:]\s*', '', value)
    day = day or date.today()
    lines = ['学生：' + line(name), f'{day.year}年{day.month}月{day.day}日']
    if contact:
        lines.append('联系方式：' + line(contact))
    return lines


def write_email(data, output):
    subject = subject_for(data)
    doc = Document()
    configure_paragraphs(doc)
    props = doc.core_properties
    cv_runtime.set_local_author(doc)
    props.title = subject
    props.comments = ''
    doc.add_paragraph(style='Letter Flush').add_run('主题：' + subject).bold = True
    doc.add_paragraph(line(data['salutation']), style='Letter Flush')
    if not isinstance(data.get('body'), list) or not data['body']:
        raise ValueError('body 应为非空段落数组')
    for item in data['body']:
        text = line(item)
        if re.fullmatch(r'(此致|敬礼|此致敬礼)[！!。]?', ''.join(text.split())):
            raise ValueError('请去掉此致敬礼')
        doc.add_paragraph(text)
    signature = signature_lines(data)
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    for index, text in enumerate(signature):
        paragraph = doc.add_paragraph(text, style='Letter Flush')
        paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        paragraph.paragraph_format.keep_with_next = index < len(signature) - 1
    apply_fonts(doc)
    doc.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    write_email(json.loads(args.source.read_text(encoding='utf-8-sig')), args.output)
