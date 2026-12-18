# Windows Font Audit

把一次性的字体清理脚本整理为可复用的“先看清、先备份、再决定”工具。它核对用户自己选定的字体文件，生成可审查的计划和 SHA-256 校验备份；默认运行不会注销字体或安排重启删除。

![工作流程示意](docs/workflow.svg)

> 图为依据实际命令生成的流程示意，不是运行界面截图。

## 功能与适用场景

- 计划只接受 Windows Fonts 内的普通文件名，拒绝目录穿越、绝对路径、重复项及符号链接。
- 额外阻止一组系统、Office、数学和中文字体家族；该名单不能代替依赖调查。
- 先按文件校验计划，再将用户选定文件备份到新目录并验证 SHA-256。
- PowerShell 命令默认预览；实际注销与重启删除需要显式 `-Apply`、确认短语、匹配的备份和管理员会话。
- 不包含字体文件、个人字体清单、注册表导出或用户备份。

适合已经明确知道某批第三方字体用途、需要整理清理计划的 Windows 用户。不会根据“多久没用”自动决定哪些字体可以删。

## 技术栈

Python 3.10+ 标准库；Windows PowerShell 5.1 或 PowerShell 7。读取、备份脚本无需 pip 安装。真实清理只支持 Windows；测试可以使用隔离临时目录。

## 快速上手

### 1. 获取与检查

```powershell
git clone https://github.com/yangwei251003/windows-font-audit.git
cd windows-font-audit
python --version
python scripts/audit_plan.py --help
```

### 2. 编写你自己的计划

创建 `fonts_to_delete.txt`，每行格式：

```text
# 仅填写已确认不被系统和软件依赖的自选字体，下面是格式示例
YourCustomFont-Regular.ttf | Your Custom Font (TrueType)
```

示例文件名不是 Windows 自带字体，运行前需要替换为实际存在且自己确认可移除的文件。系统默认、中文、Office/WPS、LaTeX、CAD 和驱动相关字体应保留；不确定则不加入计划。

### 3. 只读审查与备份

```powershell
python scripts/audit_plan.py --list-file fonts_to_delete.txt
python scripts/backup_fonts.py --list-file fonts_to_delete.txt --backup-dir font-backup-001
```

备份目录必须是新目录，重复路径会拒绝覆盖。检查 `manifest.json` 后再决定是否继续；备份仅属于本机私有运行产物，不应提交 GitHub。

### 4. 可选：先预览系统操作

```powershell
./scripts/unregister_and_schedule.ps1 -ListFile fonts_to_delete.txt
```

这一步只预览。需要实际清理时，先阅读 [操作与恢复](docs/operation.md)，逐项确认后手工执行。工具不自动重启。

### 5. 作为 Skill 使用

将仓库目录复制到 `~/.agents/skills/windows-font-audit/`，或宿主实际支持的用户 Skill 目录；让 AI Agent 读取 `SKILL.md`。安装 Skill 不构成字体删除授权。

## 目录结构

```text
SKILL.md                         Agent 工作流入口
scripts/font_plan.py             只读路径、格式及保护规则
scripts/audit_plan.py            计划预览
scripts/backup_fonts.py          文件备份与 SHA-256 校验
scripts/unregister_and_schedule.ps1  默认预览；显式授权后才修改系统
tests/test_font_plan.py          隔离文件夹与拒绝路径测试
docs/                           流程示意、操作恢复说明
```

## 验证

```powershell
python -X utf8 -m unittest discover -s tests -p "test_*.py" -v
```

测试只使用临时假字体目录，不读取或修改真实系统字体和注册表。当前执行结果见 [VALIDATION.md](VALIDATION.md)。实际管理员清理、重启和恢复未在本次发布验收中执行。

## 限制

工具不能自动判定所有软件的字体依赖。应用私有目录、用户级字体目录和字体安装不在此工具的清理范围内。系统操作中途失败可能已发生部分修改，必须检查现状与私有备份，不能盲目重跑；备份应长期保留。

## 更新、来源与许可

更新和规划见 [CHANGELOG.md](CHANGELOG.md)。本地定制代码整理与安全改进采用 [MIT](LICENSE)，来源范围见 [PROVENANCE.md](PROVENANCE.md)。不包含 Windows 或字体本身的许可。

## 打印备份复核

在原 audit_plan.py 参数后加 `--manifest 备份目录/manifest.json --print-sheet review.html`，核对登记名和重新计算的摘要。打印文件仅在明确指定时创建，拒绝覆盖。没有实时注册表校验或卸载动作。
