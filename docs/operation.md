# 操作与恢复

实际清理是可选阶段，快速上手只到预览。保留所有系统、软件、中文和数学依赖字体；脚本没有能力证明每个候选都无人使用。

## 显式执行

完成只读审查、用户对确切计划的授权和备份验证后，由用户在管理员 PowerShell 中手工执行：

```powershell
./scripts/unregister_and_schedule.ps1 -ListFile fonts_to_delete.txt -BackupDirectory font-backup-001 -Apply -Confirmation 'REMOVE USER-SELECTED FONTS'
```

PowerShell 还会通过 ShouldProcess 提示确认。命令不会自动重启。脚本只处理核实过的计划，不会清空其他程序的重启操作。

## 停止和恢复

- Apply 前可以直接停止，不会修改注册表。
- 出错后不要重试同一批操作；先检查当前字体文件、字体注册项和待重启操作。
- 保留文件备份与 `font-hklm.reg`、`font-hkcu.reg`。如需恢复，按实际差异恢复目标字体和对应注册项，不把旧注册表整体覆盖到已经变化的系统。
- 若需要撤回尚未执行的重启删除，请由具备系统管理经验的人仅移除本次目标文件对应的项目，保留其他程序的项目。工具目前不提供一键取消或一键恢复。
- 重启后的效果与软件显示必须单独验证；本次开源整理未执行真实清理、重启或恢复。

## 官方依据

- [PowerShell CmdletBinding 的 ShouldProcess 与 Confirm 支持](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_functions_cmdletbindingattribute)
- [Windows MoveFileEx API 的重启延迟操作](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw)

以上接口文档只解释机制，不证明某个字体可以删除。
