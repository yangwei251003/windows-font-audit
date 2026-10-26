---
name: windows-font-audit
description: Audit a user-selected Windows system-font cleanup plan, verify file scope and backups, and preview any system changes before explicit confirmation. Use for Windows font audit and cleanup; not for installing fonts or silently deleting unused fonts.
---

# Windows Font Audit

先确定用户要审查的字体、目标机器及授权范围。该技能不能把“整理字体”自行扩展成删除所有不常用或外文字体。

## 保留边界

1. 保留系统默认、Office/WPS、中文、LaTeX 数学、CAD 和驱动所依赖的字体；不确定就保留。脚本保护名单只是附加检查，不能代替依赖核实。
2. 不删除应用私有目录或用户级字体目录。这里只接受当前 Windows Fonts 目录中的普通文件名；禁止路径跳转、链接和目录目标。
3. 任何系统修改前，必须备份并验证文件 SHA-256；备份不可覆盖旧版本，注册表导出也保留在私有备份中。
4. 列出准确计划，并取得用户针对该计划的明确删除授权。默认只预览；不得代填确认短语以绕过缺失授权。
5. 操作失败可能已部分修改。先检查当前注册项、待重启操作和备份，再判断下一步；不要自动重试或重启机器。

## 工作流

1. 只读列举 HKLM/HKCU 的 Fonts 注册项，识别系统依赖、应用私有路径和重复注册名；不公开这些本机记录。
2. 用户选择可移除的第三方字体后，编写 `fonts_to_delete.txt`，格式 `filename | registry font name`。每个文件只出现一次，不包含路径。
3. 运行 `python scripts/audit_plan.py --list-file <计划>`，展示实际文件、大小、哈希和未核实依赖。
4. 运行 `python scripts/backup_fonts.py --list-file <计划> --backup-dir <新备份目录>`，核对每个备份哈希。
5. 运行 `scripts/unregister_and_schedule.ps1 -ListFile <计划>` 只读预览。
6. 用户明确授权后，按 [操作与恢复](docs/operation.md) 显式 Apply。脚本再次检查路径、备份、确认和管理员条件，然后导出注册表、删除匹配注册项并用 Windows API 添加重启删除项；不会主动重启。
7. 报告已执行、未执行和失败状态；保留备份，并说明重启后才可核实最终删除结果。

独立预检和测试命令见 [README.md](README.md)。换机后必须重新编写计划，不带走旧清单、注册表导出或本地备份。
