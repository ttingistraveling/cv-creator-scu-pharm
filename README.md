# cv-creator-scu-pharm

为四川大学华西药学院同学制作升学简历，适用于夏令营、推免、考研复试和联系导师。生成可编辑的 **Word** 和 **PDF**。

[**下载 cv-creator-scu-pharm.zip**](https://github.com/ttingistraveling/cv-creator-scu-pharm/releases/latest/download/cv-creator-scu-pharm.zip)

## 怎么安装

解压后，把里面的 `cv-creator-scu-pharm` 文件夹整个放进 Agent 的技能目录。打开文件夹就能看到 `SKILL.md`。

| Agent | 技能目录 |
|---|---|
| DeepSeek Harness、Antigravity | `~/.agents/skills/` |
| Codex | `~/.codex/skills/` |
| Claude Code | `~/.claude/skills/` |

`~` 代表你的用户主目录。没有对应文件夹就新建一个。

## 怎么使用

新建对话，发一句话就能开始。

> 帮我做一份保研夏令营简历，重点写科研经历和个人贡献。

成绩单、答辩 PPT、旧简历，有什么就发什么。没有文件也可以直接说。DeepSeek Harness 还可以输入 `/cv-creator-scu-pharm` 调用。

新任务开始时，先在多选卡勾选「简历」「邮件」或同时勾选两项。两项都选时，先填写简历信息，收到 Word 和 PDF 后再填写邮件专属问题。已确认的资料无需重填。例如可以说“请根据这份简历给某校某学院的某老师写推免自荐邮件，并同步修改简历的未来规划”。

提供目标导师的学校、学院和姓名或官网链接后，Agent 会先联网打开官网核实身份与研究方向，列出来源和疑点，再定制材料。无法核实时可按个人兴趣写通用版。自荐时从已有经历中单选一项展开，其余略写。主题采用“2027年研究生自荐-四川大学-姓名”的格式，年份按申请入学年份填写。邮件默认交付可编辑的 Word 草稿，不发送。

首次使用可能需要联网下载排版组件。Agent 需要本地命令执行权限，无需手动安装 Python 或 LibreOffice。已在 Apple 芯片 Mac 上实测，Intel Mac、Windows x64 和 Linux x64 尚未真机验证。

---

这是个人设计的简历模板，非校方官方模板。代码采用 [MIT 许可](LICENSE)，校徽与院徽权益归原机构所有。
