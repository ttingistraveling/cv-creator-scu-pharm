"""Fill an editable copy of E10. See references/e10.md for the input format."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
MASTER = ROOT / "assets/E10.docx"


def fill(data, dest, base):
    if dest.suffix.lower() != '.docx' or ROOT in dest.resolve().parents:
        raise ValueError('输出须为技能目录外的新 DOCX 文件')
    d = Document(MASTER)
    rows = d.paragraphs
    if len(rows) != 29 or [rows[i].text for i in (0,6,17,22,27)] != [
            '教育背景','科研经历','学术成果','专业技能','未来规划']:
        raise ValueError('E10 母版结构已变动，请检查行映射')
    bg = rows[0].runs[-1]._r
    rows[0]._p.remove(bg)
    a,b = d.tables[0].rows[0].cells
    name = data.get('姓名','')
    d.core_properties.title = (name+' 科研简历').strip()
    a.paragraphs[1].runs[0].text = name
    a.paragraphs[2].runs[0].text = '        '.join(
        key+'：'+str(data[key]) for key in ('电话','邮箱') if data.get(key))
    if data.get('照片'):
        image = b.paragraphs[0].add_run().add_picture(str(base / data['照片']))
        ratio = min(Pt(93)/image.height, Pt(76)/image.width)
        image.width, image.height = int(image.width*ratio), int(image.height*ratio)

    rendered = []
    def add(index, *values):
        node = deepcopy(rows[index]._p)
        rows[0]._p.addprevious(node)
        p = Paragraph(node, d._body)
        if values:
            if len(values) != len(p.runs):
                raise ValueError(f'母版第 {index+1} 行格式不匹配')
            for run, text in zip(p.runs, values):
                run.text = str(text)
        rendered.append(p)
        return p

    def details(index, mapping):
        for key, value in mapping.items():
            if value:
                add(index, key, '\t'+str(value))

    def heading(index, item):
        date = item.get('时间')
        add(index, item['题名'], '\t'+date if date else '')

    def role(index, item):
        person = ' '.join(filter(None,[item.get('导师'),item.get('职称')])) if item.get('导师') else ''
        identity = item.get('身份','')
        if identity or person:
            add(index, identity, '\t指导教师  '+person if person else '')

    edu = data.get('教育背景',{})
    if any(edu.values()):
        add(0)
        if edu.get('学校专业'):
            add(1,edu['学校专业'],'\t'+edu['时间'] if edu.get('时间') else '')
        scores = []
        for key in ('GPA','必修均分','专业排名'):
            if edu.get(key):
                scores.extend([key+'  ',str(edu[key])+'      '])
        if scores:
            add(2,*(scores+['']*(6-len(scores))))
        details(3,edu.get('条目',{}))

    projects = data.get('科研经历',[])
    if projects:
        add(6)
    for i, project in enumerate(projects):
        heading(7,project)
        role(8,project)
        for j,key in enumerate(['研究背景','研究概述','个人贡献']):
            if not project.get(key):
                raise ValueError(f'项目 {i+1} 缺少{key}，请先核实或省略该项目')
            index = 16 if j == 2 and i == len(projects)-1 else 9+j
            add(index,key,'\t'+project[key])

    results = data.get('学术成果',[])
    if results:
        add(17)
    for result in results:
        heading(18,result)
        if result.get('英文原题'):
            add(19,result['英文原题'])
        role(20,result)
        if result.get('说明'):
            add(21,result['说明'])

    for title,entries in data.get('其他栏目',{}).items():
        if any(entries.values()):
            add(22,title)
            details(24,entries)
    order = [p.runs[0].text for p in rows[23:27]]
    supplied = {k:v.strip() for k,v in data.get('专业技能',{}).items() if v and v.strip()}
    extras = [k for k in supplied if k not in order]
    if extras and data.get('允许其他技能分类') is not True:
        raise ValueError('请核对非默认技能分类，未经用户指定不另设类别：' + '、'.join(extras))
    skills = {k:supplied[k] for k in order + extras if k in supplied}
    if any(skills.values()):
        add(22).paragraph_format.keep_with_next = True
        first = len(rendered)
        details(24,skills)
        rendered[first].paragraph_format.space_before = Pt(7)
    if data.get('未来规划'):
        add(27)
        add(28,data['未来规划'])
    if not rendered:
        raise ValueError('只有页首信息，请先整理至少一个有内容的栏目')
    rendered[0]._p.append(bg)
    for p in rows:
        p._p.getparent().remove(p._p)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as output:
        d.save(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--draft', action='store_true', help='只填入内容，暂不均衡排版或导出 PDF')
    args = parser.parse_args()
    material = json.loads(args.source.read_text(encoding='utf-8'))
    if args.draft:
        fill(material,args.dest,args.source.parent)
    else:
        from tempfile import TemporaryDirectory
        from balance_e10 import balance
        with TemporaryDirectory() as temp:
            draft = Path(temp)/'draft.docx'
            fill(material,draft,args.source.parent)
            balance(draft,args.dest)
