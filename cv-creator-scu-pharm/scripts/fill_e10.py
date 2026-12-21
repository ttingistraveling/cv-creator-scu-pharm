"""Fill an editable copy of E10. See references/e10.md for the input format."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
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
if __package__:
    from .course_skills import COURSE_SKILLS, skill_text
else:
    from course_skills import COURSE_SKILLS, skill_text
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "assets/E10.docx"
DEFAULT_COLLEGE = "四川大学 华西药学院"
KNOWN_MAJORS = {
    "药学": "药学",
    "药学（拔尖计划）": "药学（拔尖计划）",
    "药学(拔尖计划)": "药学（拔尖计划）",
    "临床药学": "临床药学",
}
PRACTICE_TERMS = ("实践", "见习", "实习", "志愿", "社团", "社会服务", "学生工作")


def _is_practice(label):
    text = str(label or "").strip()
    return any(term in text for term in PRACTICE_TERMS)


def _resolve_school_major(edu):
    school_major = str(edu.get("学校专业") or "").strip()
    major = str(edu.get("专业") or "").strip()
    college = str(edu.get("学校学院") or DEFAULT_COLLEGE).strip()
    if school_major in KNOWN_MAJORS:
        return f"{college}    {KNOWN_MAJORS[school_major]}"
    if not school_major and major:
        normalized = KNOWN_MAJORS.get(major, major)
        return f"{college}    {normalized}"
    if not school_major:
        raise ValueError("请在教育背景中填写学校专业（或专业名称）")
    return school_major


def _resolve_duration(edu, school_major):
    is_clinical = "临床药学" in school_major or "临床药学" in str(edu.get("专业") or "")
    raw = edu.get("学制")
    if raw is not None and str(raw).strip() != "":
        cleaned = str(raw).strip().replace("年制", "").replace("年", "")
        cn_map = {"四": 4, "五": 5}
        if cleaned in cn_map:
            duration = cn_map[cleaned]
        elif cleaned.isascii() and cleaned.isdigit() and int(cleaned) in (4, 5):
            duration = int(cleaned)
        else:
            raise ValueError("学制须为 4 或 5（药学/药学拔尖计划 4 年制，临床药学 5 年制）")
        if is_clinical and duration != 5:
            raise ValueError("临床药学为 5 年制，请将学制设为 5 或省略学制字段自动换算")
        return duration
    return 5 if is_clinical else 4


def _split_lines(raw, split_semicolon=False):
    if isinstance(raw, (list, tuple)):
        chunks = []
        for item in raw:
            chunks.extend(str(item or "").splitlines())
    else:
        text = str(raw or "").strip()
        chunks = text.splitlines() if text else []
        if split_semicolon and len(chunks) == 1 and re.search(r"[；;]", chunks[0]):
            chunks = re.split(r"[；;]+", chunks[0])
    out = []
    for chunk in chunks:
        cleaned = chunk.strip().rstrip("；;")
        if cleaned and cleaned not in ("暂无", "无"):
            out.append(cleaned)
    return out


def _clean_mapping(mapping, omit_practice=False):
    if not isinstance(mapping, dict):
        return {}
    cleaned = {}
    for key, value in mapping.items():
        k = str(key or "").strip()
        if not k or (omit_practice and _is_practice(k)):
            continue
        lines = _split_lines(value, split_semicolon=False)
        if lines:
            cleaned[k] = lines
    return cleaned


def fill(data, dest, base):
    if dest.suffix.lower() != '.docx' or ROOT in dest.resolve().parents:
        raise ValueError('输出须为技能目录外的新 DOCX 文件')
    if not str(data.get('姓名') or '').strip() or not any(
            str(data.get(k) or '').strip() for k in ('电话', '邮箱')):
        raise ValueError('请提供姓名和至少一种联系方式')
    edu = data.get('教育背景')
    if not isinstance(edu, dict) or not edu:
        raise ValueError('请填写教育背景（必填栏目）')
    if not isinstance(data.get('科研经历'), list):
        raise ValueError('请填写科研项目（含毕业设计），确认无项目时传空列表')
    if '学术成果' in data and not isinstance(data.get('学术成果'), list):
        raise ValueError('学术成果须为列表，无成果时可省略或传空列表')
    if not isinstance(data.get('专业技能'), dict):
        raise ValueError('请填写专业技能，采用课程默认文案时传空对象')
    if not str(data.get('未来规划') or '').strip():
        raise ValueError('请提供未来规划（必填栏目），请直接写拟开展的研究内容')

    def records(key):
        items = []
        for item in data.get(key, []):
            if not isinstance(item, dict):
                continue
            has_val = any(
                bool(_split_lines(v)) if isinstance(v, (list, tuple)) else bool(str(v or '').strip())
                for v in item.values()
            )
            if has_val:
                items.append(item)
        if any(not str(item.get('题名') or '').strip() for item in items):
            raise ValueError(key + '缺少题名')
        return items

    projects = records('科研经历')
    results = records('学术成果')
    keep_practice = bool(data.get('保留实践经历'))
    omit_practice = (len(projects) + len(results) >= 2) and not keep_practice

    d = Document(MASTER)
    cv_runtime.set_local_author(d)
    rows = d.paragraphs
    if len(rows) != 29 or [rows[i].text.strip() for i in (0, 6, 17, 22, 27)] != [
            '教育背景', '科研经历', '学术成果', '专业技能', '未来规划']:
        raise ValueError('E10 母版结构已变动，请检查行映射')

    bg = None
    for row in rows:
        anchors = row._p.xpath('./w:r[w:drawing/wp:anchor]')
        if anchors:
            bg = anchors[0]
            row._p.remove(bg)
            break
    if bg is None:
        raise ValueError('E10 母版缺少钟楼背景锚点')

    a, b = d.tables[0].rows[0].cells
    name = str(data.get('姓名', '')).strip()
    d.core_properties.title = (name + ' 科研简历').strip()
    a.paragraphs[1].runs[0].text = name
    a.paragraphs[2].runs[0].text = '        '.join(
        key + '：' + str(data[key]).strip() for key in ('电话', '邮箱') if str(data.get(key) or '').strip())
    if data.get('照片'):
        image = b.paragraphs[0].add_run().add_picture(str(base / data['照片']))
        ratio = min(Pt(93) / image.height, Pt(76) / image.width)
        image.width, image.height = int(image.width * ratio), int(image.height * ratio)

    rendered = []

    def add(index, *values):
        node = deepcopy(rows[index]._p)
        rows[0]._p.addprevious(node)
        p = Paragraph(node, d._body)
        if values:
            text_runs = [r for r in p.runs if not r._r.xpath('.//*[local-name()="drawing"]')]
            if len(values) != len(text_runs):
                raise ValueError(f'母版第 {index + 1} 行格式不匹配')
            for run, text in zip(text_runs, values):
                run.text = str(text)
        rendered.append(p)
        return p

    def contributions(item, name, divider=False):
        lines = _split_lines(item.get('个人贡献'), split_semicolon=True)
        if not lines:
            raise ValueError(f'{name}（{item["题名"]}）缺少个人贡献，请核实本人承担的工作')
        for k, line in enumerate(lines):
            last = k == len(lines) - 1
            row = (11 if divider else 16) if last else 10
            label = '个人贡献' if k == 0 else '\u3000' * 4
            paragraph = add(row, label, '\t' + line)
            if k:
                paragraph.paragraph_format.space_before = Pt(0.5)

    def details(index, mapping):
        for key, value in mapping.items():
            lines = value if isinstance(value, list) else _split_lines(value)
            pad = '\u3000' * max(1, min(4, len(key)))
            for k, line in enumerate(lines):
                p = add(index, key if k == 0 else pad, '\t' + str(line))
                if k > 0:
                    p.paragraph_format.space_before = Pt(0.5)

    def heading(index, item):
        date = str(item.get('时间') or '').strip()
        add(index, str(item['题名']).strip(), '\t' + date if date else '')

    def role(index, item):
        person = ' '.join(filter(None, [
            str(item.get('导师') or '').strip(),
            str(item.get('职称') or '').strip(),
        ])) if str(item.get('导师') or '').strip() else ''
        identity = str(item.get('身份') or '').strip()
        if identity or person:
            add(index, identity, '\t指导教师  ' + person if person else '')

    school_major = _resolve_school_major(edu)
    duration = _resolve_duration(edu, school_major)
    year = str(edu.get('入学年份', '')).strip()
    if not (year.isascii() and year.isdigit() and len(year) == 4 and 1000 <= int(year) <= 9999 - duration):
        raise ValueError('请填写有效的四位入学年份，例如 2023')
    period = str(edu.get('在校时间') or '').strip() or f'{year}.09-{int(year) + duration}.06'

    add(0)
    add(1, school_major, f'\t{period}')
    scores = []
    for key in ('GPA', '必修均分', '专业排名'):
        value = edu.get(key)
        text = str(value).strip() if value is not None else ''
        scores.extend([key + '  ', text + '      '])
    add(2, *scores)
    exams = ('CET-6', 'CET-4', '雅思', '托福', 'GRE')
    english = edu.get('英语成绩', {})
    raw_edu_entries = edu.get('条目', {})
    if not isinstance(english, dict) or set(english).difference(exams) or (
            isinstance(raw_edu_entries, dict) and '英语成绩' in raw_edu_entries):
        raise ValueError('请在教育背景的英语成绩中按 CET-6、CET-4、雅思、托福、GRE 分项填写')
    parts = []
    for exam in exams:
        value = str(english.get(exam) or '').strip()
        if value or exam in exams[:2]:
            parts.append(f'{exam}  {value}')
    add(3, '英语成绩', '\t' + '      '.join(parts))
    details(3, _clean_mapping(raw_edu_entries, omit_practice=omit_practice))

    if projects:
        add(6)
    for i, project in enumerate(projects):
        heading(7, project)
        role(8, project)
        for j, key in enumerate(('研究背景', '研究概述')):
            val = str(project.get(key) or '').strip()
            if not val:
                raise ValueError(f'项目 {i + 1} 缺少{key}，请先核实或省略该项目')
            add(9 + j, key, '\t' + val)

        contributions(project, f'项目 {i + 1}', divider=i < len(projects) - 1)

    if results:
        add(17)
    for n, result in enumerate(results, 1):
        heading(18, result)
        if str(result.get('英文原题') or '').strip():
            add(19, str(result['英文原题']).strip())
        role(20, result)
        if str(result.get('说明') or '').strip():
            add(21, str(result['说明']).strip())
        contributions(result, f'学术成果 {n}')

    extra_sections = {}
    if isinstance(data.get('其他栏目'), dict):
        extra_sections.update(data['其他栏目'])
    if isinstance(data.get('实践经历'), dict) and '实践经历' not in extra_sections:
        extra_sections['实践经历'] = data['实践经历']

    for title, entries in extra_sections.items():
        section_title = str(title or '').strip()
        if not section_title:
            continue
        if omit_practice and _is_practice(section_title):
            continue
        cleaned_entries = _clean_mapping(entries, omit_practice=omit_practice)
        if cleaned_entries:
            add(22, section_title)
            details(24, cleaned_entries)

    order = tuple(COURSE_SKILLS)
    supplied = data.get('专业技能', {})
    if set(supplied).difference(order) or '专业技能' in extra_sections:
        raise ValueError('专业技能固定为有机合成、仪器分析、细胞实验、动物实验四类')
    add(22).paragraph_format.keep_with_next = True
    for i, key in enumerate(order):
        line = add(23 + i, key, '\t' + skill_text(key, supplied))
        if i == 0:
            line.paragraph_format.space_before = Pt(7)

    plan = str(data.get('未来规划') or '').strip()
    if plan:
        add(27)
        add(28, plan)

    if not rendered:
        raise ValueError('只有页首信息，请先整理至少一个有内容的栏目')
    anchor_host = rendered[1] if len(rendered) > 1 else rendered[0]
    anchor_host._p.append(bg)
    for p in rows:
        p._p.getparent().remove(p._p)
    dest.parent.mkdir(parents=True, exist_ok=True)
    apply_fonts(d)
    with dest.open('xb') as output:
        d.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--draft', action='store_true', help='只填入内容，暂不均衡排版或导出 PDF')
    parser.add_argument('--keep-practice', action='store_true', help='用户明确要求时，强制保留实践经历栏目')
    args = parser.parse_args()
    material = json.loads(args.source.read_text(encoding='utf-8'))
    if args.keep_practice:
        material['保留实践经历'] = True
    if args.draft:
        fill(material, args.dest, args.source.parent)
    else:
        from tempfile import TemporaryDirectory
        from balance_e10 import balance
        with TemporaryDirectory() as temp:
            draft = Path(temp) / 'draft.docx'
            fill(material, draft, args.source.parent)
            balance(draft, args.dest)
