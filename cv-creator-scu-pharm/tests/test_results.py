import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from docx import Document
from scripts.fill_e10 import fill
from scripts.check_cv import review


class ResultContributions(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / 'test.docx'
        self.data = {
            '姓名': '测试', '电话': '123', '教育背景': {'专业': '药学', '入学年份': '2023'},
            '科研经历': [], '专业技能': {}, '未来规划': '拟开展药剂学研究。',
            '学术成果': [
                {'题名': '论文甲', '身份': '共同第一作者', '说明': '已接收',
                 '个人贡献': ['整理实验数据', '绘制图表']},
                {'题名': '专利乙', '身份': '第二发明人', '个人贡献': '核对实施例数据'},
            ],
        }

    def render(self):
        fill(self.data, self.dest, self.dest.parent)
        return Document(self.dest)

    def test_missing_second(self):
        self.data['学术成果'][1].pop('个人贡献')
        with self.assertRaisesRegex(ValueError, '学术成果 2.*个人贡献'):
            self.render()

    def test_each_result(self):
        doc = self.render()
        lines = [p.text.strip() for p in doc.paragraphs]
        i = lines.index('已接收')
        self.assertEqual(lines[i+1:i+4], ['个人贡献\t整理实验数据', '绘制图表', '专利乙'])
        self.assertIn('个人贡献\t核对实施例数据', lines)
        self.assertFalse(review(self.dest))
        p = doc.paragraphs[lines.index('个人贡献\t核对实施例数据')]._p
        p.getparent().remove(p)
        doc.save(self.dest)
        self.assertEqual(review(self.dest)['学术成果缺少个人贡献'], 1)

    def test_no_results(self):
        self.data.pop('学术成果')
        self.assertNotIn('学术成果', [p.text for p in self.render().paragraphs])
        self.assertFalse(review(self.dest))
