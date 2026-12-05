# OxideTerm CLI 帮助速查（v2.5.0）

> 由 `oxideterm <command> --help` 的原始输出生成。参数可能随版本变化，执行前以实际 `--help` 为准。

## 顶层命令
```text
OxideTerm headless management CLI for settings, saved connections, portable .oxide bundles, cloud sync, backups, and support diagnostics.

Usage: oxideterm [OPTIONS] <COMMAND>

Commands:
  settings        Read, validate, import, export, and edit OxideTerm settings
  connections     Inspect and manage saved SSH connections and groups
  ssh             Open a temporary SSH terminal in the native GUI
  terminal        Open a new local terminal tab in the native GUI
  open            Open an ssh://, telnet://, mosh://, rdp://, vnc://, or spice:// URI in the native GUI
  forwards        Inspect and manage saved SSH port forwards
  quick-commands  Inspect and manage terminal Quick Commands
  plugins         Inspect and manage plugins and plugin settings
  portable        Inspect and unlock the portable runtime
  secrets         Inspect and manage keychain-backed secrets
  oxide           Validate, import, and export portable .oxide bundles
  cloud-sync      Inspect, configure, and operate cloud sync
  mcp             Connect external MCP clients to the running native app
  paths           Print resolved OxideTerm config and data paths
  diagnose        Print a read-only diagnostics snapshot
  doctor          Run health checks for settings, connections, and cloud sync
  backup          Create, inspect, verify, and restore local backups
  batch           Apply multi-step CLI plans
  report          Generate a redacted support report
  completion      Generate shell completion scripts
  errors          List machine-readable CLI error codes
  help            Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm doctor --strict
  oxideterm settings validate --strict --json
  oxideterm connections search prod
  oxideterm backup create --output ./oxideterm-backup.json --json
  oxideterm oxide export ./profile.oxide --connection prod --password-stdin
  oxideterm cloud-sync push --dry-run --json
  oxideterm portable status --json
  oxideterm completion zsh > ~/.zfunc/_oxideterm
```

## settings sections
```text
general	default
terminalAppearance	default
terminalBehavior	default
appearance	default
connections	default
network	default
fileAndEditor	default
ai	optional
localTerminal	optional env-vars-optional
nativePreferences	optional
Audit capture failed; some records may be missing.
```

## oxideterm settings
```text
Read, validate, import, export, and edit OxideTerm settings without launching the GPUI app. Write commands default to dry-run unless confirmed with --yes.

Usage: oxideterm settings [OPTIONS] <COMMAND>

Commands:
  path      Print the settings file path
  sections  List exportable settings sections
  validate  Validate settings parsing, sanitization, and section coverage
  show      Print sanitized settings
  get       Read a settings value by JSON path
  set       Set an existing settings value by JSON path
  unset     Unset an existing settings value by JSON path
  apply     Apply a complete settings snapshot
  import    Import selected sections from a settings snapshot
  export    Export settings as an .oxide-compatible snapshot
  diff      Diff current settings against a settings snapshot
  help      Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm settings validate --strict
  oxideterm settings get ai.providers --json
  oxideterm settings set terminal.fontSize 14 --dry-run
  oxideterm settings import ./settings-snapshot.json --section appearance --yes
  oxideterm settings export --section general --json
```

## oxideterm connections
```text
Inspect and manage saved SSH connections and groups. Export and diagnostics output omit credential values; write commands default to dry-run unless confirmed with --yes.

Usage: oxideterm connections [OPTIONS] <COMMAND>

Commands:
  list            List saved connections
  show            Show one saved connection by id, name, host, or group
  open            Open a saved SSH connection in the native application
  groups          List connection groups
  search          Search saved connections
  export          Export connections without credential values
  diff            Diff current connections against a saved-connections snapshot
  validate        Validate saved connections
  create          Create a connection from a JSON spec or direct parameters
  batch-create    Create many connections from an SSH config template and a host list
  edit            Edit a connection from a JSON spec or direct parameters
  delete          Delete a saved connection
  rename          Rename a saved connection
  import          Import a saved-connections snapshot
  apply-snapshot  Apply a saved-connections sync snapshot
  group           Add, remove, or rename connection groups
  help            Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm connections list
  oxideterm connections search prod --json
  oxideterm connections open prod
  oxideterm connections create --spec ./connection.json --dry-run
  oxideterm connections rename prod production --yes
  oxideterm connections export --format raw-safe --json
  oxideterm connections export --format ssh-config --output ./oxideterm_ssh_config
```

## oxideterm forwards
```text
Manage saved SSH port forwards independently from portable .oxide bundles. Write commands default to dry-run unless confirmed with --yes.

Usage: oxideterm forwards [OPTIONS] <COMMAND>

Commands:
  list      List saved port forwards
  show      Show one saved port forward
  create    Create a saved port forward
  edit      Edit a saved port forward
  delete    Delete a saved port forward
  validate  Validate saved port forwards
  export    Export saved port forwards as a sync snapshot
  import    Import a saved port forwards sync snapshot
  help      Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm forwards list
  oxideterm forwards create --type local --bind-port 8080 --target-host localhost --target-port 80 --connection prod --yes
  oxideterm forwards edit web --bind-port 8081 --yes
  oxideterm forwards export --json
```

## oxideterm quick-commands
```text
Manage terminal Quick Commands independently from portable .oxide bundles.

Usage: oxideterm quick-commands [OPTIONS] <COMMAND>

Commands:
  list    List Quick Commands
  show    Show one Quick Command
  create  Create a Quick Command
  edit    Edit a Quick Command
  delete  Delete a Quick Command
  export  Export Quick Commands as a snapshot
  import  Import a Quick Commands snapshot
  help    Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm quick-commands list
  oxideterm quick-commands create --name Uptime --command uptime --category system --yes
  oxideterm quick-commands export --json
```

## oxideterm plugins
```text
Inspect and manage plugin state and plugin settings for headless workflows.

Usage: oxideterm plugins [OPTIONS] <COMMAND>

Commands:
  list      List installed/enabled plugin state when available
  settings  Plugin settings commands
  enable    Enable a plugin in the headless plugin-state file
  disable   Disable a plugin in the headless plugin-state file
  help      Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')
```

## oxideterm portable
```text
Inspect and manage OxideTerm's portable runtime keystore.

Usage: oxideterm portable [OPTIONS] <COMMAND>

Commands:
  status           Print portable runtime status
  setup            Create the portable keystore
  unlock           Unlock the portable keystore for this process
  change-password  Change the portable keystore password
  reset            Delete the portable keystore
  help             Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm portable status --json
  printf '%s' "$PORTABLE_PASSWORD" | oxideterm portable setup --password-stdin
  oxideterm portable unlock --password-env OXIDETERM_PORTABLE_PASSWORD
  oxideterm portable change-password --current-password-env OLD --new-password-env NEW
```

## oxideterm secrets
```text
Manage secret hints and keychain-backed secrets without printing secret values.

Usage: oxideterm secrets [OPTIONS] <COMMAND>

Commands:
  status  Show secret status/hints without values
  set     Set one secret from stdin or an environment variable
  clear   Clear one secret
  import  Import secrets from JSON
  help    Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm secrets status --scope ai --id builtin-openai --json
  oxideterm secrets set --scope ai --id provider-1 --stdin
  oxideterm secrets set --scope plugin --plugin-id my.plugin --key token --env TOKEN
  oxideterm secrets clear --scope cloud-sync --key token
```

## oxideterm oxide
```text
Validate, preview, import, and export portable .oxide bundles. Passwords can be supplied through stdin or an environment variable so they do not appear in shell history.

Usage: oxideterm oxide [OPTIONS] <COMMAND>

Commands:
  validate        Validate a portable .oxide bundle
  preview-import  Preview importing a portable .oxide bundle
  diff            Diff a portable .oxide bundle against local state
  import          Import a portable .oxide bundle
  export          Export portable .oxide bundle
  help            Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm oxide validate ./profile.oxide
  oxideterm oxide preview-import ./profile.oxide --password-stdin --json
  oxideterm oxide import ./profile.oxide --strategy merge --import-portable-secrets --yes
  oxideterm oxide export ./profile.oxide --connection prod --include-portable-secrets --password-env OXIDE_PASSWORD
  oxideterm oxide export ./profile.oxide --no-plugin-settings --overwrite
```

## oxideterm cloud-sync
```text
Inspect, configure, and operate OxideTerm cloud sync. Write operations default to dry-run unless confirmed with --yes, and secret commands print only hints/status.

Usage: oxideterm cloud-sync [OPTIONS] <COMMAND>

Commands:
  status           Show cloud-sync status
  configure        Update cloud-sync configuration
  preview          Inspect cached sync state; use sync --dry-run for a fresh remote preview
  diff             Compare cached section revisions with the last sync baseline
  sync             Merge and publish causal sync snapshots (close the desktop app first)
  change-password  Read a new sync password from stdin, verify a fresh namespace, then switch to it
  push             Merge and publish local and remote changes (alias of sync)
  pull             Merge remote changes and publish the combined state (alias of sync)
  apply            Apply a causal merge with --from remote --strategy merge
  resolve          Resolve a cloud-sync conflict
  state            Inspect cloud-sync persisted state
  history          List cloud-sync operation history
  backups          List cloud-sync rollback backups
  secrets          Inspect or update cloud-sync secrets
  backend          Configure cloud-sync backends with backend-specific validation
  help             Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm cloud-sync status --json
  oxideterm cloud-sync configure --backend webdav --endpoint https://example.invalid/sync --dry-run
  oxideterm cloud-sync diff --dirty-only --format table
  oxideterm cloud-sync push --dry-run --json
  oxideterm cloud-sync apply --from remote --strategy merge --yes
  oxideterm cloud-sync secrets set token --stdin
```

## oxideterm mcp
```text
Bridge MCP JSON-RPC on standard input/output to the running OxideTerm loopback endpoint. The bearer credential is read from an environment variable and is never accepted as a command-line argument.

Usage: oxideterm mcp [OPTIONS] <COMMAND>

Commands:
  bridge  Bridge stdio MCP messages to the running OxideTerm app
  help    Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Example:
  OXIDETERM_MCP_TOKEN=... oxideterm mcp bridge

Set OXIDETERM_MCP_ENDPOINT only when automatic endpoint discovery is unavailable.
```

## oxideterm paths
```text
Print resolved OxideTerm config and data paths

Usage: oxideterm paths [OPTIONS]

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --json               Print machine-readable JSON output
      --format <FORMAT>    Output format: text, table, or json [possible values: text, table, json]
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

## oxideterm diagnose
```text
Print a read-only diagnostics snapshot

Usage: oxideterm diagnose [OPTIONS]

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --json               Print machine-readable JSON output
      --format <FORMAT>    Output format: text, table, or json [possible values: text, table, json]
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

## oxideterm doctor
```text
Run health checks for settings, connections, and cloud sync

Usage: oxideterm doctor [OPTIONS]

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --strict             Treat warnings as failures
      --json               Print machine-readable JSON output
      --profile <NAME>     Use a named profile under the config directory
      --format <FORMAT>    Output format: text, table, or json [possible values: text, table, json]
  -h, --help               Print help
```

## oxideterm backup
```text
Create, inspect, verify, and restore local OxideTerm backups. Restore supports section-limited dry-runs and requires --yes for real writes.

Usage: oxideterm backup [OPTIONS] <COMMAND>

Commands:
  preview  Preview the backup document without writing it
  create   Create a backup of settings, connections, and cloud-sync metadata
  list     List local CLI backups
  inspect  Inspect a backup summary or section
  verify   Verify a backup can be read and recognized
  restore  Restore settings, connections, or cloud-sync metadata from a backup
  diff     Diff current state against a backup restore plan
  help     Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm backup preview --json
  oxideterm backup create --output ./oxideterm-backup.json
  oxideterm backup inspect oxideterm-backup-123 --summary
  oxideterm backup inspect ./backup.json --section connections --json
  oxideterm backup restore ./backup.json --section settings --dry-run
```

## oxideterm batch
```text
Apply a multi-step OxideTerm CLI plan. The plan can combine settings import, connections snapshot import, and cloud-sync configuration in one dry-run or confirmed write.

Usage: oxideterm batch [OPTIONS] <COMMAND>

Commands:
  apply  Apply a JSON batch plan
  help   Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Example plan:
  {
    "settings": { "path": "settings.json", "sections": ["appearance"] },
    "connections": { "path": "connections.json", "strategy": "merge" },
    "cloudSync": { "configure": { "backend": "webdav", "endpoint": "https://example.invalid/sync" } }
  }

Examples:
  oxideterm batch apply ./plan.json --dry-run
  oxideterm batch apply ./plan.json --yes --json
```

## oxideterm report
```text
Generate a redacted support report

Usage: oxideterm report [OPTIONS]

Options:
      --bundle <PATH>      Write a redacted report bundle to PATH
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --json               Print machine-readable JSON output
      --profile <NAME>     Use a named profile under the config directory
      --format <FORMAT>    Output format: text, table, or json [possible values: text, table, json]
  -h, --help               Print help
```

## oxideterm completion
```text
Generate a shell completion script for OxideTerm. The script is printed to stdout so callers can redirect it to the location required by their shell.

Usage: oxideterm completion [OPTIONS] [SHELL] [COMMAND]

Commands:
  generate  Print a shell completion script to stdout
  path      Print the recommended completion install path
  install   Install a shell completion script at the recommended path
  help      Print this message or the help of the given subcommand(s)

Arguments:
  [SHELL]
          Shell to generate completions for
          
          [possible values: bash, elvish, fish, power-shell, zsh]

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm completion zsh > ~/.zfunc/_oxideterm
  oxideterm completion bash > ~/.local/share/bash-completion/completions/oxideterm
  oxideterm completion fish > ~/.config/fish/completions/oxideterm.fish
```

## oxideterm errors
```text
List stable CLI error codes for scripts and CI integrations.

Usage: oxideterm errors [OPTIONS]

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --json
          Print machine-readable JSON output

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm errors --json
  oxideterm errors
```

## oxideterm ssh
```text
Open a temporary SSH terminal in the native GPUI application. Passwords are accepted only from stdin so they do not appear in shell history or process lists.

Usage: oxideterm ssh [OPTIONS] <TARGET>

Arguments:
  <TARGET>
          SSH target in user@host form

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

  -p, --port <PORT>
          

      --password-stdin
          Read the SSH password from stdin

      --profile <NAME>
          Use a named profile under the config directory

  -h, --help
          Print help (see a summary with '-h')

Examples:
  oxideterm ssh user@example.com
  oxideterm ssh user@example.com -p 2222
  printf '%s' "$SSH_PASSWORD" | oxideterm ssh user@example.com --password-stdin
```

## oxideterm terminal
```text
Open a new local terminal tab in the native GUI

Usage: oxideterm terminal [OPTIONS] [-- <PROGRAM [ARG...]>...]

Arguments:
  [PROGRAM [ARG...]]...  

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --cwd <DIRECTORY>    Working directory (defaults to the caller's directory)
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help

Examples:
  oxideterm terminal --cwd ~/project
  oxideterm terminal --cwd ~/project -- claude --resume SESSION_ID
  oxideterm terminal --cwd ~/project -- /bin/zsh -lc 'echo hello'

Arguments after -- are passed literally. Shell syntax requires an explicit shell.
```

## oxideterm open
```text
Open an ssh://, telnet://, mosh://, rdp://, vnc://, or spice:// URI in the native GUI

Usage: oxideterm open [OPTIONS] <URI>

Arguments:
  <URI>  Connection URI using ssh://, telnet://, mosh://, rdp://, vnc://, or spice://

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

## 常用嵌套命令

### oxideterm backup create
```text
Create a backup of settings, connections, and cloud-sync metadata

Usage: oxideterm backup create [OPTIONS]

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --output <PATH>      Write the backup to a specific path
      --json               Print machine-readable JSON output
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

### oxideterm backup restore
```text
Restore settings, connections, or cloud-sync metadata from a backup

Usage: oxideterm backup restore [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Backup file path, file name, or backup id

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --section <SECTION>    Restore only one backup section [possible values: connections, settings, cloud-sync]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm backup verify
```text
Verify a backup can be read and recognized

Usage: oxideterm backup verify [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Backup file path, file name, or backup id

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --section <SECTION>  Inspect only one backup section [possible values: connections, settings, cloud-sync]
      --profile <NAME>     Use a named profile under the config directory
      --summary            Print only a compact summary
      --full               Print the full backup JSON
      --json               Print machine-readable JSON output
  -h, --help               Print help
```

### oxideterm cloud-sync configure
```text
Update cloud-sync configuration

Usage: oxideterm cloud-sync configure [OPTIONS]

Options:
      --backend <BACKEND>
          Backend type: webdav, http-json, dropbox, onedrive, google-drive, github-gist, s3, or git [possible values: webdav, http-json, dropbox, onedrive, google-drive, github-gist, s3, git]
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --auth-mode <AUTH_MODE>
          Authentication mode for the backend [possible values: bearer, basic, none]
      --profile <NAME>
          Use a named profile under the config directory
      --endpoint <ENDPOINT>
          Backend endpoint URL
      --namespace <NAMESPACE>
          Remote namespace/prefix
      --s3-bucket <S3_BUCKET>
          S3 bucket name
      --s3-region <S3_REGION>
          S3 region
      --git-repository <GIT_REPOSITORY>
          Git repository URL
      --git-branch <GIT_BRANCH>
          Git branch
      --github-oauth-client-id <GITHUB_OAUTH_CLIENT_ID>
          GitHub OAuth client ID for Gist device login
      --microsoft-oauth-client-id <MICROSOFT_OAUTH_CLIENT_ID>
          Microsoft OAuth client ID for OneDrive device login
      --google-oauth-client-id <GOOGLE_OAUTH_CLIENT_ID>
          Google OAuth client ID for Drive desktop login
      --auto-upload-enabled <AUTO_UPLOAD_ENABLED>
          Enable or disable automatic upload [possible values: true, false]
      --auto-upload-interval-mins <AUTO_UPLOAD_INTERVAL_MINS>
          Automatic upload interval in minutes
      --default-conflict-strategy <DEFAULT_CONFLICT_STRATEGY>
          Default conflict strategy [possible values: merge, replace, skip, rename]
      --dry-run
          Preview planned changes without writing files
      --yes
          Confirm a write operation; required for real writes
      --no-backup
          Skip automatic backup creation before writing
      --backup-before-write
          Force backup creation before writing
      --json
          Print machine-readable JSON output
      --format <FORMAT>
          Output format: text, table, or json [possible values: text, table, json]
  -h, --help
          Print help
```

### oxideterm cloud-sync secrets
```text
Inspect or update cloud-sync secrets

Usage: oxideterm cloud-sync secrets [OPTIONS] <COMMAND>

Commands:
  status  Show configured secret hints without secret values
  set     Set one cloud-sync secret from stdin or an environment variable
  clear   Clear one cloud-sync secret
  import  Import cloud-sync secrets from a JSON file
  help    Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

### oxideterm connections batch-create
```text
Create saved connections from an OpenSSH-style template plus one data line per host.
Data lines look like [user@]host[:port][?name=…&group=…&profile=…&tags=a,b]; the template owns shared user, port, identity and ProxyCommand settings.

Usage: oxideterm connections batch-create [OPTIONS]

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory
          
          [env: OXIDETERM_CONFIG_DIR=]

      --spec <PATH>
          Path to a batch JSON spec

      --profile <NAME>
          Use a named profile under the config directory

      --template-file <PATH>
          Path to the SSH config template text

      --data-file <PATH>
          Path to the per-host data list

      --duplicate <DUPLICATE>
          Behavior when a generated display name already exists

          Possible values:
          - skip:   Leave the existing connection untouched
          - rename: Append a numeric suffix until the display name is free
          
          [default: skip]

      --password-stdin
          Read password from stdin when the template has no IdentityFile/CertificateFile

      --password-env <VAR>
          Read password from an environment variable when the template has no IdentityFile/CertificateFile

      --key-path <KEY_PATH>
          Private key path used when the template has no IdentityFile/CertificateFile

      --dry-run
          Preview planned changes without writing files

      --yes
          Confirm a write operation; required for real writes

      --no-backup
          Skip automatic backup creation before writing

      --backup-before-write
          Force backup creation before writing

      --json
          Print machine-readable JSON output

      --format <FORMAT>
          Output format: text, table, or json
          
          [possible values: text, table, json]

  -h, --help
          Print help (see a summary with '-h')
```

### oxideterm connections create
```text
Create a connection from a JSON spec or direct parameters

Usage: oxideterm connections create [OPTIONS]

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --spec <PATH>
          Path to a connection JSON spec
      --name <NAME>
          Connection display name
      --profile <NAME>
          Use a named profile under the config directory
      --host <HOST>
          SSH host name or address
      --user <USERNAME>
          SSH username
      --port <PORT>
          SSH port
      --group <GROUP>
          Connection group
      --notes <NOTES>
          Free-form connection notes; do not store passwords or keys
      --color <COLOR>
          Connection color
      --tag <TAGS>
          Connection tag; repeat to set multiple tags
      --auth <AUTH>
          Authentication type [possible values: agent, password, key, certificate]
      --totp-credential <ID_OR_NAME>
          Use an existing TOTP credential by id or name
      --clear-totp-credential
          Remove the connection's TOTP credential binding
      --password-stdin
          Read password from stdin
      --password-env <VAR>
          Read password from environment variable
      --save-password <SAVE_PASSWORD>
          Persist the provided password through the connection store [possible values: true, false]
      --key-path <KEY_PATH>
          Private key path for key or certificate auth
      --cert-path <CERT_PATH>
          Certificate path for certificate auth
      --passphrase-stdin
          Read key passphrase from stdin
      --passphrase-env <VAR>
          Read key passphrase from environment variable
      --agent-forwarding <AGENT_FORWARDING>
          Enable or disable SSH agent forwarding [possible values: true, false]
      --legacy-ssh-compatibility <LEGACY_SSH_COMPATIBILITY>
          Enable older SSH algorithms for this connection only [possible values: true, false]
      --post-connect-command <POST_CONNECT_COMMAND>
          Command to run after connecting
      --pre-connect-command <PRE_CONNECT_COMMAND>
          Local command to run before connecting
      --dry-run
          Preview planned changes without writing files
      --yes
          Confirm a write operation; required for real writes
      --no-backup
          Skip automatic backup creation before writing
      --backup-before-write
          Force backup creation before writing
      --json
          Print machine-readable JSON output
      --format <FORMAT>
          Output format: text, table, or json [possible values: text, table, json]
  -h, --help
          Print help
```

### oxideterm connections delete
```text
Delete a saved connection

Usage: oxideterm connections delete [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Connection query: id, name, host, or group

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm connections edit
```text
Edit a connection from a JSON spec or direct parameters

Usage: oxideterm connections edit [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Connection query: id, name, host, or group

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --spec <PATH>
          Path to a connection JSON spec
      --name <NAME>
          Connection display name
      --profile <NAME>
          Use a named profile under the config directory
      --host <HOST>
          SSH host name or address
      --user <USERNAME>
          SSH username
      --port <PORT>
          SSH port
      --group <GROUP>
          Connection group
      --notes <NOTES>
          Free-form connection notes; do not store passwords or keys
      --color <COLOR>
          Connection color
      --tag <TAGS>
          Connection tag; repeat to set multiple tags
      --auth <AUTH>
          Authentication type [possible values: agent, password, key, certificate]
      --totp-credential <ID_OR_NAME>
          Use an existing TOTP credential by id or name
      --clear-totp-credential
          Remove the connection's TOTP credential binding
      --password-stdin
          Read password from stdin
      --password-env <VAR>
          Read password from environment variable
      --save-password <SAVE_PASSWORD>
          Persist the provided password through the connection store [possible values: true, false]
      --key-path <KEY_PATH>
          Private key path for key or certificate auth
      --cert-path <CERT_PATH>
          Certificate path for certificate auth
      --passphrase-stdin
          Read key passphrase from stdin
      --passphrase-env <VAR>
          Read key passphrase from environment variable
      --agent-forwarding <AGENT_FORWARDING>
          Enable or disable SSH agent forwarding [possible values: true, false]
      --legacy-ssh-compatibility <LEGACY_SSH_COMPATIBILITY>
          Enable older SSH algorithms for this connection only [possible values: true, false]
      --post-connect-command <POST_CONNECT_COMMAND>
          Command to run after connecting
      --pre-connect-command <PRE_CONNECT_COMMAND>
          Local command to run before connecting
      --dry-run
          Preview planned changes without writing files
      --yes
          Confirm a write operation; required for real writes
      --no-backup
          Skip automatic backup creation before writing
      --backup-before-write
          Force backup creation before writing
      --json
          Print machine-readable JSON output
      --format <FORMAT>
          Output format: text, table, or json [possible values: text, table, json]
  -h, --help
          Print help
```

### oxideterm connections export
```text
Export connections without credential values

Usage: oxideterm connections export [OPTIONS]

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --format <FORMAT>    Export format [default: sync] [possible values: sync, raw-safe, ssh-config]
  -o, --output <PATH>      Write exported output to a standalone file instead of stdout
      --profile <NAME>     Use a named profile under the config directory
      --json               Print machine-readable JSON output
  -h, --help               Print help
```

### oxideterm connections group
```text
Add, remove, or rename connection groups

Usage: oxideterm connections group [OPTIONS] <COMMAND>

Commands:
  add     Create a connection group
  remove  Remove a connection group
  rename  Rename a connection group
  help    Print this message or the help of the given subcommand(s)

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

### oxideterm connections open
```text
Open a saved SSH connection in the native application

Usage: oxideterm connections open [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Saved connection id or name

Options:
      --config-dir <PATH>  Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --json               Print machine-readable JSON output
      --profile <NAME>     Use a named profile under the config directory
  -h, --help               Print help
```

### oxideterm connections rename
```text
Rename a saved connection

Usage: oxideterm connections rename [OPTIONS] <QUERY> <NAME>

Arguments:
  <QUERY>  Connection query: id, name, host, or group
  <NAME>   New connection name

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm forwards create
```text
Create a saved port forward

Usage: oxideterm forwards create [OPTIONS] --bind-port <BIND_PORT>

Options:
      --config-dir <PATH>            Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --type <FORWARD_TYPE>          Forward type [default: local] [possible values: local, remote, dynamic]
      --bind-address <BIND_ADDRESS>  Bind address [default: 127.0.0.1]
      --profile <NAME>               Use a named profile under the config directory
      --bind-port <BIND_PORT>        Bind port
      --target-host <TARGET_HOST>    Target host; required for local/remote forwards
      --target-port <TARGET_PORT>    Target port; required for local/remote forwards
      --connection <CONNECTION>      Saved connection id/name to own this forward
      --session-id <SESSION_ID>      Forward session id for runtime association
      --description <DESCRIPTION>    Forward description
      --auto-start                   Auto-start this forward when the owner connection opens
      --dry-run                      Preview planned changes without writing files
      --yes                          Confirm a write operation; required for real writes
      --no-backup                    Skip automatic backup creation before writing
      --backup-before-write          Force backup creation before writing
      --json                         Print machine-readable JSON output
      --format <FORMAT>              Output format: text, table, or json [possible values: text, table, json]
  -h, --help                         Print help
```

### oxideterm forwards delete
```text
Delete a saved port forward

Usage: oxideterm forwards delete [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Forward query: id, description, bind port, or target host

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm forwards edit
```text
Edit a saved port forward

Usage: oxideterm forwards edit [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Forward query: id, description, bind port, or target host

Options:
      --config-dir <PATH>            Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --type <FORWARD_TYPE>          Forward type [possible values: local, remote, dynamic]
      --bind-address <BIND_ADDRESS>  Bind address
      --profile <NAME>               Use a named profile under the config directory
      --bind-port <BIND_PORT>        Bind port
      --target-host <TARGET_HOST>    Target host
      --target-port <TARGET_PORT>    Target port
      --description <DESCRIPTION>    Forward description
      --auto-start <AUTO_START>      Enable or disable auto-start [possible values: true, false]
      --dry-run                      Preview planned changes without writing files
      --yes                          Confirm a write operation; required for real writes
      --no-backup                    Skip automatic backup creation before writing
      --backup-before-write          Force backup creation before writing
      --json                         Print machine-readable JSON output
      --format <FORMAT>              Output format: text, table, or json [possible values: text, table, json]
  -h, --help                         Print help
```

### oxideterm oxide export
```text
Export portable .oxide bundle

Usage: oxideterm oxide export [OPTIONS] <PATH>

Arguments:
  <PATH>  Path to write the .oxide bundle

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --connection <CONNECTION_QUERIES>
          Connection query to export; repeat to select multiple
      --forward <FORWARD_QUERIES>
          Forward query/id to export; repeat to select multiple
      --profile <NAME>
          Use a named profile under the config directory
      --description <DESCRIPTION>
          Human-readable bundle description
      --embed-keys
          Embed private key files in the bundle
      --no-app-settings
          Skip app settings
      --no-forwards
          Skip forwards
      --no-quick-commands
          Skip quick commands
      --no-plugin-settings
          Skip plugin settings
      --include-portable-secrets
          Include portable secrets in encrypted form
      --include-local-terminal-env-vars
          Include local terminal environment variables
      --overwrite
          Overwrite an existing output file
      --password-stdin
          Read .oxide password from stdin
      --password-env <VAR>
          Read .oxide password from environment variable VAR
      --json
          Print machine-readable JSON output
  -h, --help
          Print help
```

### oxideterm oxide import
```text
Import a portable .oxide bundle

Usage: oxideterm oxide import [OPTIONS] <PATH>

Arguments:
  <PATH>  Path to a .oxide bundle

Options:
      --config-dir <PATH>        Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --strategy <STRATEGY>      Conflict strategy for existing records [default: rename] [possible values: skip, rename, replace, merge]
      --name <SELECTED_NAMES>    Connection name to import; repeat to select multiple
      --profile <NAME>           Use a named profile under the config directory
      --no-forwards              Skip importing forwards
      --forward <FORWARD_IDS>    Forward id to import; repeat to select multiple
      --no-app-settings          Skip importing app settings
      --section <SECTIONS>       App settings section to import; repeat to select multiple
      --no-quick-commands        Skip importing quick commands
      --no-plugin-settings       Skip importing plugin settings
      --plugin <PLUGIN_IDS>      Plugin id to import settings for; repeat to select multiple
      --import-portable-secrets  Import portable secrets into the local secret store
      --password-stdin           Read .oxide password from stdin
      --password-env <VAR>       Read .oxide password from environment variable VAR
      --dry-run                  Preview planned changes without writing files
      --yes                      Confirm a write operation; required for real writes
      --no-backup                Skip automatic backup creation before writing
      --backup-before-write      Force backup creation before writing
      --json                     Print machine-readable JSON output
      --format <FORMAT>          Output format: text, table, or json [possible values: text, table, json]
  -h, --help                     Print help
```

### oxideterm plugins disable
```text
Disable a plugin in the headless plugin-state file

Usage: oxideterm plugins disable [OPTIONS] <PLUGIN_ID>

Arguments:
  <PLUGIN_ID>  Plugin id

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm plugins enable
```text
Enable a plugin in the headless plugin-state file

Usage: oxideterm plugins enable [OPTIONS] <PLUGIN_ID>

Arguments:
  <PLUGIN_ID>  Plugin id

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm quick-commands create
```text
Create a Quick Command

Usage: oxideterm quick-commands create [OPTIONS] --name <NAME> --command <COMMAND>

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --name <NAME>
          Command name
      --command <COMMAND>
          Shell command text
      --profile <NAME>
          Use a named profile under the config directory
      --category <CATEGORY>
          Category id [default: custom]
      --description <DESCRIPTION>
          Optional description
      --host-pattern <HOST_PATTERN>
          Allowed host pattern; repeat for multiple patterns
      --protocol <PROTOCOL>
          Allowed target protocol; repeat for multiple protocols [possible values: local, ssh, mosh, telnet, serial, tmux]
      --parameters-json <PARAMETERS_JSON>
          JSON array of Quick Command parameter definitions
      --confirmation <CONFIRMATION>
          Execution confirmation policy [default: inherit] [possible values: inherit, always]
      --dry-run
          Preview planned changes without writing files
      --yes
          Confirm a write operation; required for real writes
      --no-backup
          Skip automatic backup creation before writing
      --backup-before-write
          Force backup creation before writing
      --json
          Print machine-readable JSON output
      --format <FORMAT>
          Output format: text, table, or json [possible values: text, table, json]
  -h, --help
          Print help
```

### oxideterm quick-commands edit
```text
Edit a Quick Command

Usage: oxideterm quick-commands edit [OPTIONS] <QUERY>

Arguments:
  <QUERY>  Command query: id or name

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --name <NAME>
          Command name
      --command <COMMAND>
          Shell command text
      --profile <NAME>
          Use a named profile under the config directory
      --category <CATEGORY>
          Category id
      --description <DESCRIPTION>
          Optional description
      --clear-description
          Remove the description
      --host-pattern <HOST_PATTERN>
          Replace allowed host patterns; repeat for multiple patterns
      --clear-host-patterns
          Remove all host restrictions
      --protocol <PROTOCOL>
          Replace allowed target protocols; repeat for multiple protocols [possible values: local, ssh, mosh, telnet, serial, tmux]
      --clear-protocols
          Allow every target protocol
      --parameters-json <PARAMETERS_JSON>
          JSON array replacing parameter definitions
      --clear-parameters
          Remove all parameter definitions
      --confirmation <CONFIRMATION>
          Execution confirmation policy [possible values: inherit, always]
      --dry-run
          Preview planned changes without writing files
      --yes
          Confirm a write operation; required for real writes
      --no-backup
          Skip automatic backup creation before writing
      --backup-before-write
          Force backup creation before writing
      --json
          Print machine-readable JSON output
      --format <FORMAT>
          Output format: text, table, or json [possible values: text, table, json]
  -h, --help
          Print help
```

### oxideterm settings diff
```text
Diff current settings against a settings snapshot

Usage: oxideterm settings diff [OPTIONS] <PATH>

Arguments:
  <PATH>  Path to a settings snapshot JSON file

Options:
      --config-dir <PATH>   Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --section <SECTIONS>  Section id to diff; repeat to select multiple sections
      --json                Print machine-readable JSON output
      --profile <NAME>      Use a named profile under the config directory
  -h, --help                Print help
```

### oxideterm settings export
```text
Export settings as an .oxide-compatible snapshot

Usage: oxideterm settings export [OPTIONS]

Options:
      --config-dir <PATH>
          Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --section <SECTIONS>
          Section id to export; repeat to select multiple sections
      --include-local-terminal-env-vars
          Include local terminal environment variables in the export
      --profile <NAME>
          Use a named profile under the config directory
      --json
          Print machine-readable JSON output
  -h, --help
          Print help
```

### oxideterm settings import
```text
Import selected sections from a settings snapshot

Usage: oxideterm settings import [OPTIONS] <PATH>

Arguments:
  <PATH>  Path to a settings snapshot JSON file

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --section <SECTIONS>   Section id to import; repeat to select multiple sections
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm settings set
```text
Set an existing settings value by JSON path

Usage: oxideterm settings set [OPTIONS] <KEY> <VALUE>

Arguments:
  <KEY>    Existing settings JSON path to update
  <VALUE>  JSON value to write, for example true or '{"enabled":true}'

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

### oxideterm settings unset
```text
Unset an existing settings value by JSON path

Usage: oxideterm settings unset [OPTIONS] <KEY>

Arguments:
  <KEY>  Existing settings JSON path to remove

Options:
      --config-dir <PATH>    Use PATH as the OxideTerm config directory [env: OXIDETERM_CONFIG_DIR=]
      --dry-run              Preview planned changes without writing files
      --profile <NAME>       Use a named profile under the config directory
      --yes                  Confirm a write operation; required for real writes
      --no-backup            Skip automatic backup creation before writing
      --backup-before-write  Force backup creation before writing
      --json                 Print machine-readable JSON output
      --format <FORMAT>      Output format: text, table, or json [possible values: text, table, json]
  -h, --help                 Print help
```

