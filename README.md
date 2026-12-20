# cv-creator-scu-pharm（华西药学院升学科研简历共创 Skill）

面向**四川大学华西药学院学生升学场景**（夏令营、推免保研、考研复试、硕博申请及升学阶段联系导师）的中英文科研简历 / 学术 CV 共创 Agent Skill。

> **适用范围说明**：本 Skill 目前**仅适用于升学用途**（不面向求职或研究助理岗位招聘），默认沿用个人设计的**四川大学华西药学院 E10 单页排版母版**，支持从成绩单、项目书、答辩 PPT 或旧简历提取事实，经对话式核实后交付**可编辑 Word（`.docx`）与同源 PDF**。

## 核心特性

- **先选材料、按需追问**：首轮提供 9 类材料多选清单及离线单页 [科研简历准备表](cv-creator-scu-pharm/assets/intake.html)，仅围绕申请人确认提供的材料展开，不强制填表、不跨申请人推断或编造经历。
- **聚焦升学的科研表达**：围绕招生老师关注的学术基础、实验能力与研究判断组织内容；科研项目统一拆分为**研究背景、研究概述、个人贡献**三段行内小标题；专业技能默认按药学实验四类（**有机合成、仪器分析、细胞实验、动物实验**）区分独立完成、协助与课程训练。
- **E10 母版自动均衡排版**：通过 `fill_e10.py` 无损写入 `E10.docx` 副本，并由 `balance_e10.py` 基于 LibreOffice 实测 PDF 版心动态分配段前距与行距，固定页首、使末行自然贴近 A4 单页下沿。
- **交付前格式与文案质检**：内置 `check_cv.py` 自动筛查中点/斜杠拼接、冒号标签、设问标题、空泛套话以及中西文字体（宋体/黑体 + `Times New Roman`）设置。

## 目录结构

```text
cv-creator-scu-pharm/
├── LICENSE                      # MIT 许可证
├── README.md                    # 仓库说明与安装指南
└── cv-creator-scu-pharm/        # 标准 Skill 包目录
    ├── SKILL.md                 # 核心工作流与审美排版规范
    ├── LICENSE                  # 随 Skill 分发的 MIT 许可证副本
    ├── agents/
    │   └── openai.yaml          # Skill 展示名称、简介与默认提示词
    ├── references/
    │   ├── intake.md            # 对话式材料选择与分类追问题库
    │   ├── content.md           # 升学科研 CV 选材、项目三段式与旧简历改版指南
    │   └── e10.md               # E10 输入 JSON 结构与排版验收标准
    ├── scripts/
    │   ├── fill_e10.py          # 将整理后的材料写入 E10 母版副本并触发排版
    │   ├── balance_e10.py       # 基于 PDF 实测高度的单页间距均衡器
    │   └── check_cv.py          # 只读 DOCX 文案模式与字体合规检查器
    └── assets/
        ├── E10.docx             # 可编辑 E10 标准空白母版（无个人隐私数据）
        ├── intake.html          # 离线运行的科研简历准备表网页
        └── huaxi/               # 校徽、院徽与华西钟楼淡化背景/线稿素材
```

## 安装方法

### 1. Codex CLI / Codex App

使用内置 `$skill-installer` 直接从 GitHub 安装子目录：

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo ttingistraveling/cv-creator-scu-pharm \
  --path cv-creator-scu-pharm
```

或克隆仓库后软链接到 `~/.codex/skills/`：

```bash
git clone https://github.com/ttingistraveling/cv-creator-scu-pharm.git
ln -s "$(pwd)/cv-creator-scu-pharm/cv-creator-scu-pharm" ~/.codex/skills/cv-creator-scu-pharm
```

### 2. Google Antigravity / Claude Code

将 `cv-creator-scu-pharm/cv-creator-scu-pharm` 复制或软链接到全局技能目录（如 `~/.gemini/config/skills/cv-creator-scu-pharm` 或项目的 `.agents/skills/cv-creator-scu-pharm`）：

```bash
git clone https://github.com/ttingistraveling/cv-creator-scu-pharm.git
ln -s "$(pwd)/cv-creator-scu-pharm/cv-creator-scu-pharm" ~/.gemini/config/skills/cv-creator-scu-pharm
```

## 排版脚本依赖

生成与自动排版 Word / PDF 时，本机需具备：

- **Python 3.10+** 及依赖包：`python-docx`、`PyMuPDF`（`pymupdf`）
- **LibreOffice**（需确保 `soffice` 或 `libreoffice` 在 `PATH` 中，用于无头渲染测量与导出 PDF）

可使用 `pip` 或 `uv` 安装 Python 依赖：

```bash
pip install python-docx pymupdf
```

手工微调过已生成的 Word 简历后，也可单独调用均衡器与检查器（务必将个人材料与输出放在技能目录之外的工作文件夹）：

```bash
python3 cv-creator-scu-pharm/scripts/balance_e10.py /path/to/edited.docx /path/to/balanced.docx
python3 cv-creator-scu-pharm/scripts/check_cv.py /path/to/balanced.docx
```

## 许可与标识说明

- 本仓库中的代码、脚本与文档采用 [MIT License](LICENSE) 开源许可。
- E10 模板为个人科研简历版式设计，**并非学校或学院官方发布模板**；`assets/huaxi/` 中包含的四川大学校徽与华西药学院院徽标识权益归原机构所有，仅限相关学生在合规的个人升学学术简历场景中使用。
