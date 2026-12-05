---
name: oxideterm
description: 使用 OxideTerm 的无头 CLI（oxideterm，v2.5.0）查看和修改终端设置、SSH 连接与分组、端口转发、Quick Commands、插件、密钥、云同步、本地备份和便携 .oxide 包，并可打开 GUI 终端/SSH 会话或桥接 MCP。触发词：OxideTerm、oxideterm、终端设置、SSH 连接管理、端口转发、Quick Commands、cloud sync、.oxide、OxideTerm 备份、OxideTerm 诊断、MCP bridge。当用户要求查询/导入/导出/修改 OxideTerm 配置，或排查其设置、连接、同步问题时使用。
---

# OxideTerm 管理（oxideterm CLI）

## 用途

OxideTerm 2.5.0 是带 GUI 的终端应用，同时提供无头管理 CLI。CLI 直接读写 `~/.oxideterm` 下的设置、连接、端口转发和云同步数据，不需要启动 GUI；`ssh`、`terminal`、`open` 则会把会话交给正在运行的 GUI。

- CLI：`/home/lechi/.local/bin/oxideterm`（软链到 `/opt/oxideterm/resources/cli-bin/x86_64-unknown-linux-gnu/oxideterm`，已在 PATH 中）
- GUI：`/opt/oxideterm/oxideterm-native`
- 配置目录：`/home/lechi/.oxideterm`

## 安全规则

- **写命令默认 dry-run**：`settings set/import/apply`、`connections create/edit/delete/rename/import`、`forwards`、`quick-commands`、`backup restore`、`oxide import` 等，只有加 `--yes` 才真正落盘。未经用户明确同意不要加 `--yes`；先跑 `--dry-run` 并把影响告诉用户。
- **密钥只走 stdin 或环境变量**：用 `--password-stdin`、`--password-env`、`--env`，不要把密码/令牌写进命令行参数；也不要把 `secrets` 的值打印出来。
- **云同步写操作要求先关闭桌面应用**（`cloud-sync sync/push/pull/apply`）。
- `backup restore`、`oxide import`、`portable reset`、批量删除属于破坏性操作，先 `--dry-run` 或 `preview/inspect/verify`。
- `ssh`、`terminal`、`open` 只是打开 GUI，不会在终端返回会话输出。
- `connections export`、`settings show`、`diagnose`、`report` 已脱敏，但内容仍按敏感配置对待。

## 配置与路径

```bash
/home/lechi/.local/bin/oxideterm --json paths
```

| 键 | 当前路径 |
|---|---|
| `configDir` / `settingsDir` | `/home/lechi/.oxideterm` |
| `settings` | `/home/lechi/.oxideterm/settings.json` |
| `connections` | `/home/lechi/.oxideterm/connections.json` |
| `forwards` | `/home/lechi/.oxideterm/forwards.json` |
| `cloudSync` | `/home/lechi/.oxideterm/cloud_sync.json` |
| `backupsDir` | `/home/lechi/.oxideterm/backups` |

- 用 `--profile <NAME>` 切换到配置目录下的命名档案。
- 用 `--config-dir <PATH>` 或环境变量 `OXIDETERM_CONFIG_DIR` 指定其他配置目录。
- 全局参数写在子命令前后均可，例如 `oxideterm --profile work connections list`。

## 只读查询

```bash
OX=/home/lechi/.local/bin/oxideterm

# 健康检查与诊断
"$OX" doctor --json            # 设置/连接/云同步检查，--strict 把警告当失败
"$OX" diagnose --json          # 只读快照：路径、文件、加载结果、SSH 算法
"$OX" report --json            # 脱敏支持报告；--bundle 输出报告包

# 设置
"$OX" settings path
"$OX" settings sections
"$OX" settings validate --strict --json
"$OX" settings show --json     # 脱敏后的完整设置
"$OX" settings get ai.providers --json

# 连接
"$OX" connections list --json
"$OX" connections search prod --json
"$OX" connections show <id|name|host|group> --json
"$OX" connections groups --json
"$OX" connections export --format raw-safe --json

# 端口转发 / Quick Commands / 插件 / 密钥
"$OX" forwards list --json
"$OX" quick-commands list --json
"$OX" plugins list --json
"$OX" secrets status --scope ai --id builtin-openai --json

# 云同步 / 备份 / 便携运行时
"$OX" cloud-sync status --json
"$OX" cloud-sync preview --json
"$OX" backup list --json
"$OX" backup inspect <backup> --summary
"$OX" portable status --json

# 错误码表
"$OX" errors --json
```

## 常用写操作

全部先 `--dry-run`，确认后再加 `--yes`。

```bash
# 设置：按 JSON 路径改值、导入快照、整份应用
"$OX" settings set terminal.fontSize 14 --dry-run
"$OX" settings set terminal.fontSize 14 --yes
"$OX" settings unset <json.path> --dry-run
"$OX" settings import ./settings-snapshot.json --section appearance --yes
"$OX" settings export --section general --json
"$OX" settings diff ./settings-snapshot.json --json

# 连接：创建/修改/删除/改名校验
"$OX" connections create --spec ./connection.json --dry-run
"$OX" connections edit <id|name> --spec ./connection.json --dry-run
"$OX" connections rename prod production --yes
"$OX" connections delete <id|name> --dry-run
"$OX" connections batch-create --template-file ./ssh_config_template --data-file ./hosts.txt --dry-run
"$OX" connections group add <group> --dry-run
"$OX" connections group remove <group> --dry-run

# 端口转发
"$OX" forwards create --type local --bind-port 8080 --target-host localhost --target-port 80 --connection prod --yes
"$OX" forwards edit web --bind-port 8081 --yes
"$OX" forwards delete web --dry-run

# Quick Commands
"$OX" quick-commands create --name Uptime --command uptime --category system --yes
"$OX" quick-commands edit Uptime --command 'uptime -p' --yes

# 插件
"$OX" plugins enable <plugin-id> --dry-run
"$OX" plugins disable <plugin-id> --dry-run

# 备份与恢复
"$OX" backup create --output ./oxideterm-backup.json
"$OX" backup verify ./oxideterm-backup.json
"$OX" backup restore ./oxideterm-backup.json --section settings --dry-run

# 便携 .oxide 包
"$OX" oxide validate ./profile.oxide
"$OX" oxide preview-import ./profile.oxide --password-stdin --json
"$OX" oxide import ./profile.oxide --strategy merge --import-portable-secrets --yes
"$OX" oxide export ./profile.oxide --connection prod --include-portable-secrets --password-env OXIDE_PASSWORD

# 批量计划：设置导入 + 连接快照 + 云同步配置一次完成
"$OX" batch apply ./plan.json --dry-run
```

## 打开 GUI

```bash
"$OX" ssh user@example.com
"$OX" ssh user@example.com -p 2222
printf '%s' "$SSH_PASSWORD" | "$OX" ssh user@example.com --password-stdin
"$OX" terminal --cwd ~/project
"$OX" terminal --cwd ~/project -- claude --resume SESSION_ID
"$OX" open ssh://user@example.com:2222
"$OX" open rdp://user@host
```

`terminal --` 之后的参数会原样传给程序；需要 shell 语法时显式调用 shell，例如 `"$OX" terminal -- /bin/zsh -lc 'echo hello'`。

## 云同步

```bash
"$OX" cloud-sync status --json
"$OX" cloud-sync configure --backend webdav --endpoint https://example.invalid/sync --dry-run
"$OX" cloud-sync diff --dirty-only --format table
"$OX" cloud-sync push --dry-run --json    # 真正执行前先关闭桌面应用
"$OX" cloud-sync apply --from remote --strategy merge --yes
"$OX" cloud-sync secrets set token --stdin
```

## MCP 桥接

把 stdio MCP 消息桥接到正在运行的 OxideTerm 应用；令牌只从环境变量读取，不能写在参数里：

```bash
OXIDETERM_MCP_TOKEN=... /home/lechi/.local/bin/oxideterm mcp bridge
```

只有在无法自动发现端点时才设置 `OXIDETERM_MCP_ENDPOINT`。

## 错误码

| code | 退出码 | 含义 |
|---|---|---|
| `runtime_error` | 1 | 底层存储、文件系统、后端或领域操作失败 |
| `serialization_failed` | 1 | CLI 无法序列化响应 |
| `connection_not_found` | 2 | 连接查询没有匹配到已保存连接 |
| `settings_key_not_found` | 2 | 设置 JSON 路径不存在 |
| `write_confirmation_required` | 1 | 请求真实写入但没有 `--yes` |
| `completion_install_exists` | 1 | 补全文件已存在且未加 `--force` |
| `completion_install_failed` | 1 | 无法创建或写入补全文件 |
| `home_dir_not_found` | 1 | 无法解析用于 shell 集成的 home 目录 |

## 典型流程

1. **体检**：先 `doctor --json`；设置有问题再 `settings validate --strict --json`，文件路径异常用 `diagnose --json`。
2. **查连接**：`connections search <关键词> --json` → `connections show` → 需要交互时 `connections open` 或 `ssh`。
3. **批量改动**：先 `backup create`，再 `batch apply plan.json --dry-run`，确认后 `--yes`。
4. **迁移/分享**：`oxide export` 前用 `--password-env` 提供密码；导入方先 `oxide validate` + `preview-import`。
5. **云同步冲突**：`cloud-sync diff` 看差异，`cloud-sync preview` 看远端，`resolve` 处理冲突；所有写操作先 `--dry-run`。

## 参考

- `references/cli-help.md`：各子命令 `--help` 的原始输出（v2.5.0）与 `settings sections` 列表。
- 参数可能随版本变化，执行前以 `oxideterm <command> --help` 为准。
