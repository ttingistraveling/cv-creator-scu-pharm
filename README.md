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

首次使用可能需要联网下载排版组件。Agent 需要本地命令执行权限，无需手动安装 Python 或 LibreOffice。已在 Apple 芯片 Mac 上实测，Intel Mac、Windows x64 和 Linux x64 尚未真机验证。

---

这是个人设计的简历模板，非校方官方模板。代码采用 [MIT 许可](LICENSE)，校徽与院徽权益归原机构所有。
