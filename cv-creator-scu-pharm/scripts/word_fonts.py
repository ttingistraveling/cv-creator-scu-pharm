"""Font policy for newly generated application documents."""
import string
import unicodedata
from copy import deepcopy
from itertools import groupby

from docx.oxml import OxmlElement

from docx.oxml.ns import qn

CHINESE = 'SimSun'
LATIN = 'Times New Roman'


def is_punctuation(char):
    return char in string.punctuation or unicodedata.category(char).startswith('P')


def split_punctuation(run):
    # Split text nodes only. Keep tabs, line breaks and drawings in their original order.
    props = run.get_or_add_rPr()
    for node in list(run):
        if node is props:
            continue
        if node.tag != qn('w:t'):
            pieces = [(False, node)]
        else:
            pieces = []
            for punctuation, chars in groupby(node.text or '', is_punctuation):
                text = deepcopy(node)
                text.text = ''.join(chars)
                if text.text != text.text.strip():
                    text.set(qn('xml:space'), 'preserve')
                pieces.append((punctuation, text))
        for punctuation, child in pieces:
            part = OxmlElement('w:r')
            part.attrib.update(run.attrib)
            part.append(deepcopy(props))
            part.append(child)
            run.addprevious(part)
            yield part, punctuation
    run.getparent().remove(run)


def apply_fonts(doc):
    # Override theme references as well as the direct fonts inherited from E10.
    def set_fonts(props, western=LATIN):
        fonts = props.get_or_add_rFonts()
        for key in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme'):
            fonts.attrib.pop(qn('w:' + key), None)
        for key, face in [('eastAsia', CHINESE), ('ascii', western), ('hAnsi', western)]:
            fonts.set(qn('w:' + key), face)

    set_fonts(doc.styles['Normal'].element.get_or_add_rPr())
    for run in doc.element.xpath('.//w:r[w:t]'):
        if not any(is_punctuation(c) for t in run.xpath('./w:t') for c in t.text or ''):
            set_fonts(run.get_or_add_rPr())
            continue
        for part, punctuation in split_punctuation(run):
            set_fonts(part.get_or_add_rPr(), CHINESE if punctuation else LATIN)
