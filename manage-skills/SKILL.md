---
name: manage-skills
description: 通过 skills-manager-cli 管理用户的共享 agent skill 库——按 agent 或按项目自身的 agent 目录安装、更新、删除、部署或取消部署 skill，管理预设、整理标签、搜索，以及纳管已有 skill。当用户希望 Claude Code、Codex、Cursor 或其他 agent 获得或移除某个 skill（全局或在某个仓库内）、想整理中央库，或询问已安装、已部署的 skill 时使用。优先使用本方式而非直接往 agent 目录安装，因为 Skills Manager 会保留来源元数据、预设归属、更新能力与跨 agent 部署状态。
---

## 开始之前

1. **先解析 CLI，再使用它打印出的路径。** 执行一次（POSIX shell）：

   ```bash
   D="$HOME/.skills-manager/bin"
   B="$D/skills-manager-cli"; [ -e "$B" ] || B="$B.exe"   # Windows 下为 .exe
   if [ -s "$D/.version" ] && [ -x "$B" ]; then
     echo "$B"
   elif [ -s "$D/.version" ] || [ -e "$B" ]; then
     echo BRIDGE_BROKEN
   else
     P="$(command -v skills-manager-cli 2>/dev/null || true)"
     [ -x "$P" ] && echo "$P"
   fi
   ```

   **把打印出的路径代入下面所有命令**，替换示例中的 `$SM`。不要把 `$SM` 当作 shell 变量保存：每条命令都在新的 shell 中运行，这里赋的值到下一条命令就没了。

   三种结果：

   - **`~/.skills-manager/bin` 下的路径**——桌面应用发布的副本，`.version` 标记只有在校验通过后才会出现，因此始终与用户正在运行的应用一致。直接使用。
   - **`BRIDGE_BROKEN`**——应用留下了东西但对不上：没有标记的二进制，或有标记但旁边没有二进制。两者都是半途失败的副本。**停止。** 不要再去寻找其他 CLI：那个二进制可能早于一次安全修复，而机器上的桌面应用版本这里无法匹配。请用户打开一次 Skills Manager 应用，它会重新发布。
   - **来自 PATH 的路径**——这里从未发布过任何东西，所以没有陈旧副本的顾虑：这是纯 CLI 机器（服务器安装、独立下载、手工构建的二进制）。可以使用，但注意如果同时装有桌面应用，它可能更旧。

   如果什么都没打印，本 skill 不适用——改用 find-skills，或让用户安装 Skills Manager。
2. **自己解析输出时始终加 `--json`。** 美化输出给人看；JSON 给你看。错误包含 `ok=false`、稳定的 `code`，以及 stderr 上的 `message`，并以非零退出码结束。

```bash
"$SM" --json skills list
```

### 部署被拒绝时

如果部署会覆盖不属于我们的东西，会直接拒绝——那些路径上的内容不会被删除，同一批次的其他内容也不会应用。失败是机器可读的，所以请报告实际路径而不是提示句：

```json
{"ok": false, "code": "TARGET_CONFLICT", "kind": "target_conflict",
 "message": "Refusing to deploy: 1 of 2 target(s) …",
 "details": {"conflicts": [{"path": "/Users/me/.claude/skills/db",
                            "reason": "is not a managed deployment"}]}}
```

告诉用户哪个路径挡路、其内容未被改动，并给出两条出路：把它纳入库（`skills adopt`），或移到别处后重试。绝不要替用户删除它。

项目命令也以同样方式拒绝，`reason` 如下：

| reason | 来源命令 | 该告诉用户什么 |
|---|---|---|
| `exists and is not this library skill` | `projects deploy` | 该目录里是别的东西；它未被改动，同一批次也没有写入任何内容 |
| `skills "…" (…) and "…" (…) would both be written here` | `projects deploy` | 两个库内 skill 的目录同名，只能留一个；问用户要哪个，然后只部署那一个 |
| `has content not in the library (…)` | `projects undeploy` | 项目副本可能有编辑、额外文件（`.gitignore`、`.git`、链接），或是用户指向别处的链接；先 `projects import`，或仅在用户确认可删除时用 `--force` |
| `library copy differs from the project copy` | `projects import` | 导入会覆盖库版本；仅在用户希望项目版本胜出时用 `--force` |
| `another copy of this skill also differs from the library` | `projects import` | 多个 agent 的副本被改得各不相同；必须由用户手动选一个 |

绝不要自行加 `--force`。

## 心智模型

所有 agent 共享**一个中央库**，位于 `~/.skills-manager/skills/`。每个 skill 都有来源元数据、预设归属、标签，以及零个或多个位于 agent 目录中的实际部署。**预设**是可复用的分组；可以同时部署多个预设。

区分三种状态：
- **库**：install/remove 控制 Skills Manager 是否拥有该 skill。
- **预设归属**：`presets add-skill/remove-skill` 只整理库。
- **部署**：`skills deploy/undeploy` 与 `presets deploy/undeploy` 控制 agent 实际能看到什么。

**项目部署是另一回事。** `projects deploy` 把库内 skill 放进某个项目的 agent 目录（例如 `<repo>/.claude/skills`）。它不会被记录为部署：`skills status` 和 `deployed_to` 永远不会显示它；用 `projects show` 查看。把预设部署到项目只复制它当前的成员一次，不会建立长期关联。

内部为了兼容 Git Backup，预设仍以 scenario 形式存储；CLI 和 UI 都称为 preset。

**路径约定**：skill 对外暴露的每个路径——CLI/脚本调用、文档示例、生成的配置——都必须使用中央库路径 `/home/lechi/.skills-manager/skills/<skill>/...`（等价于 `~/.skills-manager/skills/<skill>/...`）。绝不要写死某个 agent 的部署目录（`~/.workbuddy/skills/...`、`~/.claude/skills/...`）或项目内的 `.claude/skills/...`；它们只是指向中央库的部署位置，并非每个 agent 或项目都存在。`SKILL.md` 内部的相对链接（`scripts/foo.py`、`references/bar.md`）没问题，因为它们按 skill 根目录解析。

## 安装

```bash
# 来自 skills.sh 市场
"$SM" skills install vercel-labs/agent-skills@react-best-practices

# 任意 git URL。仓库根目录就是 skill 时直接安装；
# 否则用 /tree/branch/subpath 形式指向 skill 所在文件夹
"$SM" skills install https://github.com/foo/single-skill.git
"$SM" skills install https://github.com/anthropics/skills/tree/main/skills/pdf

# 本地文件夹（skill 本身，或只包含一个 skill 的文件夹）
"$SM" skills install ./my-skill

# ref 有歧义时强制指定来源类型
"$SM" skills install foo/bar --skillssh
"$SM" skills install ./looks-like/owner-repo --local
```

`skills install` 只接受一个 skill。它的查找位置与应用安装器一致：tree URL 或本地路径指向的文件夹，否则仓库根目录，再否则其 `skills/` 文件夹。如果该位置有多个 skill——按 `skills/` 分组的仓库、一个装满 skill 的文件夹——会以 `code: "MULTIPLE_SKILLS_FOUND"` 拒绝，且不安装任何内容。`details.candidates` 会列出每个候选，格式为 `{path, name}`，`path` 相对仓库根目录（或给定文件夹）。把名字展示给用户，然后逐个安装所选：GitHub 上用 `<repo>/tree/<branch>/<path>`；本地用 `<folder>/<path>`。任何位置都没有 `SKILL.md` 的来源会以 `code: "SKILL_NOT_FOUND"` 拒绝。

**默认只进库**——skill 会写入数据库，但不会出现在任何 agent 中。建议随后显式部署，让范围更明确：

```bash
"$SM" skills deploy <skill> --agent claude_code --agent codex
```

`--sync` 与 `--sync-preset` 仍是旧的独占式活动预设工作流的快捷方式。

**Ref 解析**是确定性的，不做路径存在性猜测：
1. 以 `./`、`../`、`/` 或 `~/` 开头 → 本地路径
2. 含 `://`、以 `.git` 结尾或以 `git@` 开头 → git URL
3. 匹配 `owner/repo`、`owner/repo/skill` 或 `owner/repo@skill` → skillssh
4. 其他情况 → 报错；用 `--local` / `--git` / `--skillssh` 消除歧义

**安装后务必验证**：用 `skills list` 或 `skills show <name>` 确认 skill 已入库，并把预设 / 同步状态反馈给用户。

## 搜索

```bash
"$SM" --json skills search "react performance" --limit 5
```

每个结果包含 `install_ref`（直接粘进 `skills install`）、`installs`（热度参考）和 `skills_sh_url`。安装前展示前 1–3 个及安装量——1 万次以上经过实战检验；100 次以下需仔细看源仓库。

## 更新 / 检查

```bash
# 重新拉取单个 skill（git/skillssh 重新克隆，local/import 重新导入源目录）
"$SM" skills update <skill-name-or-id>

# 重新拉取所有可更新的 skill（website skill 返回 skipped: true）
"$SM" skills update --all

# 只探测远端版本，不改动文件
"$SM" skills check --all
```

如果有 skill 更新失败，`update` 会以非零退出码结束，并在 stderr 输出常规错误信封；每个 skill 的报告仍写到 stdout，失败项带 `error`，更新成功的保持更新。点名一个 website skill 就属于这种失败；`--all` 会跳过它。

git 更新如果在查找 skill（包括 skills.sh 定位回退）结束后确认它已不存在，现在会返回 `update_status: "source_gone"`、`refreshed: false`、`error: null`。这是来源的终态，不是刷新成功，也不是更新失败；本地副本和来源绑定都会保留。此前这种情况会返回非空 `error` 并让命令失败。脚本必须读取 `update_status`，而不是从 `refreshed: false` 推断“已是最新”。现在每份更新报告都包含 `update_status`。

后台检查和自动更新会跳过这些 skill。`skills update --all` 会把它们报告为 `skipped: true`。普通的 `skills check` 保留该状态；`skills check --force` 显式重试版本检查，`skills update <ref>` 重试完整查找，可恢复被移动或恢复的 skill。仅版本检查本身不能证明删除或定位恢复。网络失败、不安全路径和未解析的符号链接仍算错误。

`check` 是 `update` 的试运行搭档。从本地文件夹安装的 skill 会与该文件夹比较，而不是任何 Git 远端：`update_available` 表示文件夹在导入后发生了变化，`source_missing` 表示文件夹已不存在。这项检查总会运行；为一小时内避免 Git 远端往返的缓存（用 `--force` 绕过）不适用于它。website skill 没有可比对的对象，返回 `skipped: true`。

**update 会整体替换 skill 目录**，所以目录里新版没有的任何内容都会被销毁。CLI 检测到这种情况时会拒绝应用，并报告路径：

```jsonc
{ "name": "ppt-master", "refreshed": false,
  "held_back_removals": ["library: templates/mine.pptx"] }
```

没有内容被拦下时该字段完全省略，所以应判断字段是否存在，而不是判断是否为空数组。`refreshed: false` **且带** `held_back_removals` **不是失败，也不要重试**——skill 未被改动，仍是旧版本。把列出的路径给用户看并询问。没有 CLI 标志可以覆盖；只有桌面应用能确认并继续，因为只有人能判断那些文件可以放弃。路径带有来源前缀（`library`，或部署副本对应的 agent key）。

注意这**不**覆盖的情况：用户编辑过、且新版也包含的文件会被报告为“保留”，因为路径存在——更新会静默覆盖其编辑。提醒在 skill 文件夹内保留本地修改的人。

## 删除

```bash
# 删除多个之前总是先预览
"$SM" skills remove <skill> --dry-run

# 实际删除必须加 --yes；--json 模式不会自动确认
"$SM" skills remove <skill> --yes
```

remove 会删除中央库副本、各 agent 的所有同步目标以及数据库行。不重新安装则不可恢复。

## 部署 / 取消部署

```bash
"$SM" skills deploy <skill> --agent claude_code
"$SM" skills undeploy <skill> --agent codex
"$SM" skills deploy <skill-a> <skill-b> --agent codex --dry-run
"$SM" skills deploy <skill> --agent claude_code --agent codex
"$SM" --json skills status <skill>
```

这些命令会改变真实的受管部署，但不会删除中央库副本或改变预设归属。`skills enable/disable` 是已弃用的兼容命令，不会改变部署；不要使用。

`skills deploy` 与 `skills undeploy` 始终要求至少一个显式 `--agent`，无论命令指定一个还是多个 skill。`skills status` 还会报告已注销的自定义 agent 留下的目标行，因此陈旧部署仍可见，并可在行存在时用显式 undeploy 清理。

## 旧的独占式同步

```bash
# 把当前活动预设同步到所有已启用的 agent
"$SM" skills sync

# 预览目标列表——安全，不写入
"$SM" skills sync --dry-run

# 切换唯一的旧式活动预设，然后同步
"$SM" skills sync --preset "Web Dev"

# 只同步到单个 agent（某个 agent 目录不同步时有用）
"$SM" skills sync --tool claude_code
```

## 纳管已安装在别处的 skill

如果 skill 已存在于某个 agent 目录（例如通过 `npx skills add` 或手动 `git clone` 安装），但不在中央库中，可以把它们拉进来：

```bash
# 先试运行扫描——只列出候选，不写入
"$SM" skills adopt ~/.claude/skills --dry-run

# 纳管发现的所有 skill——每个都会成为 source_type=local（无法从 git 自动更新）
"$SM" skills adopt ~/.claude/skills

# 纳管单个 skill 并绑定到 git 来源，以便之后 `update` 可用
"$SM" skills adopt ~/.claude/skills/react-best-practices \
  --git-url https://github.com/vercel-labs/agent-skills/tree/main/react-best-practices

# URL 只是仓库根目录时，显式传 --git-subpath
"$SM" skills adopt ~/.claude/skills/react-best-practices \
  --git-url https://github.com/vercel-labs/agent-skills \
  --git-subpath react-best-practices

# skill 位于仓库根目录？传空子路径
"$SM" skills adopt ~/.claude/skills/my-skill \
  --git-url https://github.com/me/my-skill --git-subpath ""
```

`adopt` 会自动排除数据库中已有的或已是同步目标的项，因此可安全重复执行。`--git-url` 要求 URL 带子路径（`/tree/branch/path`）或显式 `--git-subpath`——否则将来的 `update` 会重新克隆错误的目录，CLI 不会猜测。

`--git-url` 只在纳管那一刻生效，此时目录仍未受管。skill 进入库后，使用下面的 `set-source`。

## 把 skill 重新指向 git 来源

```bash
# 预览：解析来源并报告内容是否有差异。会克隆到临时目录，
# 但不会写入库或数据库。
"$SM" --json skills set-source <skill> --git-url you/skills --subpath my-skill --dry-run

# GitHub /tree/ URL 已携带分支和子路径
"$SM" skills set-source <skill> --git-url https://github.com/you/skills/tree/main/my-skill
```

这样 `local` skill 就能变成 git 托管，使 `update` 可用；也能修正指向错误仓库的 skill。它会**原地**更新记录，所以 skill id 保留，标签、预设归属和按 id 关联的各 agent 部署都不变。

- 这里的标志是 `--subpath`，不是 `--git-subpath`——后者属于 `adopt`。skill 位于仓库根目录时传 `--subpath ""`，此时根目录必须包含 `SKILL.md`。
- `--branch` 会覆盖 URL 中编码的分支。
- 报告包含 `content_changed`——单个布尔值，**不是**文件列表。它把新来源与库副本当前记录的哈希比较，而不是对磁盘目录重新计算哈希，因此之后在中央副本内做的编辑不会被视为差异。为 `false` 时库副本保持不动，那些编辑会保留；copy 模式的部署两种情况下都会重新同步。

**`--force` 是破坏性的，而且它和用户文件之间没有任何保护。**
没有它，内容有差异会被拒绝。有它，整个 skill 目录会被替换——暂存、换入、删除旧副本——因此库副本中新来源未提供的任何内容都会消失。与 `skills update` 不同，这条路径**没有** `held_back_removals` 检查：不会拦下任何东西，也不会询问。`--dry-run` 无法告诉你哪些文件受影响，只能说明有差异。绝不要替用户传 `--force`——报告 `content_changed: true`，说明继续会整体覆盖库副本，让用户决定。

## 标签

```bash
"$SM" skills tag add <skill> web frontend
"$SM" skills tag remove <skill> frontend
"$SM" skills tag set <skill> web frontend
"$SM" skills tag rename frontend web
"$SM" skills tag delete obsolete --dry-run
"$SM" skills tag delete obsolete --yes
"$SM" skills tag list <skill>   # 单个 skill 的标签
"$SM" skills tag list           # 所有不同标签
```

有用的整理查询：

```bash
"$SM" --json skills list --untagged
"$SM" --json skills list --no-preset
"$SM" --json skills list --tag frontend
"$SM" --json skills list --preset "Web Dev"
"$SM" --json skills list --deployed-to codex
```

## 预设

```bash
"$SM" presets list
"$SM" presets current
"$SM" presets show "Web Dev"
"$SM" presets create "Web Dev" --description "Frontend work"
"$SM" presets update "Web Dev" --name "Frontend"
"$SM" presets delete "Old" --dry-run
"$SM" presets delete "Old" --yes

"$SM" presets add-skill <preset> <skill>...
"$SM" presets remove-skill <preset> <skill>...

"$SM" presets deploy <preset>                  # 所有已启用的编码 agent
"$SM" presets deploy <preset> --agent codex
"$SM" presets undeploy <preset> --agent claude_code
"$SM" presets undeploy <preset>                # 所有拥有该预设目标行的 agent
"$SM" --json presets status <preset>
```

`deploy/undeploy` 是增量式的，与应用的 Preset 药丸一致。显式的 `presets apply/deactivate` 命令仍保留给旧的独占式活动预设模型；正常的“打开/关闭某预设”请求不要使用它们。

不带 `--agent` 时的默认行为有意不同：deploy 面向所有已安装且启用的编码 agent；undeploy 会找到该预设实际的目标行并删除，即使某个 agent 现在已禁用、卸载或注销。要“在所有地方关闭该预设”，用不带 agent 的 undeploy。

预设的 create/update/delete 与 add-skill/remove-skill 只是整理型的 CLI 操作，绝不会隐式部署或取消部署 agent 文件。

## 项目

任何项目命令操作前，项目必须先注册。`<project>` 可以是 id、项目路径（任意写法；在项目内时 `.` 即可）或精确名称。

```bash
"$SM" --json projects list                     # 已注册项目；path_exists=false 表示文件夹已不存在
"$SM" projects add .                           # 注册当前仓库（创建 .claude/skills 和 .claude/skills-disabled）
"$SM" --json projects show .                   # agent 目录（含 shared_by）及其中发现的 skill
"$SM" --json projects show . --agent codex

"$SM" projects deploy . <skill>... --agent claude_code --dry-run
"$SM" projects deploy . <skill>... --agent claude_code
"$SM" projects deploy . --preset "Web Dev" --agent claude_code --agent codex

"$SM" projects undeploy . <skill>... --agent claude_code --dry-run
"$SM" projects undeploy . <skill>...           # 项目中的每个 agent 目录

"$SM" projects import . <relative_path> --agent claude_code --dry-run
"$SM" projects import . <relative_path> --agent claude_code

"$SM" projects remove . --dry-run              # 仅取消注册；文件保留
```

- `deploy` 至少需要一个 `--agent`，且该 agent 必须已安装并启用。重复执行安全：目标已持有该 skill 时报告 `already_deployed` 及其 `sync_status`。
- 多个 agent 可能读同一个项目目录（`.agents/skills` 会被 Cline、Warp、GitLab Duo 等读取）。它们的任意 key 都可以；输出中的 `shared_by` 说明还有谁会看到这次变更，`agent` 是该目录归档所用的 key。
- `undeploy` 只删除与库内 skill 匹配的副本。仅存在于项目中的 skill（`sync_status: project_only`）永远不会被 CLI 删除；如果用户想删掉它，告诉他们去应用里操作。
- `import` 接受 `projects show` 报告的 `relative_path`。`action` 为 `create`（新建库 skill）、`overwrite` 或 `unchanged`。
- 如果项目路径已不存在（`path_exists: false`），`deploy`、`undeploy` 和 `import` 会被拒绝。问用户是否移动过；不要替他们 `projects add` 新路径。`projects remove` 仍可用来取消注册。
- 项目命令不能与 `--skills-root` 组合使用。

## 健康检查

当同步异常或命令报错难以理解时：

```bash
"$SM" --json repo status   # 基础目录、skill / 预设数量、活动预设
"$SM" --json agents list   # 检测到的 agent 及其目标路径
"$SM" agents enable codex
"$SM" agents disable claude_code
```

`repo status` 与 `agents list` 是只读的，是回答“为什么 Cursor 里看不到这个 skill”的第一项检查。`agents disable` 是真实变更：会移除该 agent 的所有受管部署。`agents enable` 会让该 agent 全局可用，并在存在旧活动预设时重新同步；如果期望的是增量状态，之后请使用显式的 skill 或预设部署。

当用户想整体关闭某个 Agent 集成，或想把所有受管 skill 从其中移除时，使用 `agents disable <agent>`。如果只想移除某个 skill 或预设、同时保留该 Agent 供以后部署，改用 `skills undeploy` 或 `presets undeploy`。

## 典型工作流

### “帮我找一个做 X 的 skill” / “安装一个能做 X 的 skill”

1. `skills search "X" --limit 5`——展示前 1–3 个结果及安装量、来源。
2. 有明确胜出者：`skills install <install_ref>`。
3. 有歧义：让用户选择。
4. 用 `skills deploy` 部署到用户指定的 agent。
5. `skills status <name>` 确认库与部署状态。

### “我有哪些 skill？”

```bash
"$SM" --json skills list
```

`preset_ids`、`presets`、`deployed_to`、`tags` 和 `source_type` 字段通常信息量最大。旧的 `enabled` 字段不是部署状态。

### “把这个仓库里的 skill X 加到 Claude Code”

1. `projects show .`。如果提示项目未注册，运行 `projects add .`（告诉用户它会创建 `.claude/skills`）。
2. `projects deploy . X --agent claude_code --dry-run`，然后去掉 `--dry-run` 再执行。
3. 如果 X 还不在库里，先安装（`skills install`）；除非用户要求，不要全局部署。

### “把这个仓库里我写的 skill 保存到库”

1. `projects show .`，找到它的 `relative_path` 和 `agent`。
2. `projects import . <relative_path> --agent <agent> --dry-run`。如果被拒绝，报告路径（见上方拒绝表）。
3. 去掉 `--dry-run` 再执行。

### “把我 agent 目录里已安装的 skill 拉进来”

1. `skills adopt ~/.claude/skills --dry-run`（以及用户提到的其他 agent 目录）——展示候选列表。
2. 用户确认后：`skills adopt ~/.claude/skills`。
3. 对用户知道原始仓库的已纳管 skill，用 `skills set-source <skill> --git-url ... --subpath ...` 恢复更新链接。

### “更新全部”

```bash
"$SM" skills check --all     # 查看哪些有上游变更
"$SM" skills update --all    # 应用
```

报告哪些 skill 实际刷新了（JSON 中 `refreshed: true`），哪些本来就是最新。

## 常见陷阱

- **安装成功但 agent 里看不到 skill** → install 默认只进库。用 `skills deploy <skill> --agent <key>`。
- **预设归属变了但 agent 文件没变** → 归属只用于整理。用户同时要求可见时，随后执行 `presets deploy` 或 `skills deploy`。
- **没有活动预设**只影响旧的 `skills sync` / `presets apply`；增量部署命令不需要它。
- **纳管的 skill 无法从 git `update`** → `npx skills add` 与手动 `git clone` 不会留下来源元数据，因此 adopt 只能把它们当作 `local`。用 `skills set-source` 重新指向。这里**不要**用 `adopt --git-url`：adopt 只会创建新的库条目，所以对已纳管的 skill 会以 `--git-url requires exactly one adoptable skill, found 0` 拒绝（`--dry-run` 也一样拒绝）。也**不要**先删除再重装——那会丢掉 skill id，以及随它的标签、预设归属和每个 agent 的部署。
- **部署到项目了但 `skills status` 不显示** → 正常。项目部署用 `projects show` 查看。
- **`projects ...` 提示 “project not registered”** → 仅在用户希望该文件夹受管时运行 `projects add <path>`。
- 批量 remove、tag delete、preset delete、deploy 或 undeploy（包括 `projects` 系列）之前先 `--dry-run`。`update` 之前先 `check`。
