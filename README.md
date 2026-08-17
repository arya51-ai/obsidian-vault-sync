---
lastSync: Sat Aug 15 2026 12:14:51 GMT+0100 (British Summer Time)
---
# obsidian-vault-sync

Automatically convert every Claude (and Copilot) conversation into a searchable, linked knowledge base in your Obsidian vault.

Two things make this different from the other sync tools out there:

1. **Your Claude memory lives inside the vault.** The memory index is symlinked directly — so the notes Claude keeps about your work are real Obsidian notes you can browse, backlink, and put in your graph. They stay current without any extra steps.
2. **Classification uses zero API calls.** Projects are assigned by keyword scoring (title weighted 3×, body 1×) — fast, deterministic, free to run. No model calls.

---

## What it does

- Converts each Claude Code session to a markdown note, organized by project and date
- **Multi-source support** — sync from multiple Claude project directories simultaneously (v2.0+)
- Symlinks your Claude memory folders into the vault so they become part of your graph
- Classifies conversations by project automatically (no API calls)
- Only processes new or changed transcripts on each run (manifest-based tracking)
- Notes update when a conversation continues — it's not a static one-time export
- Optional: sync exported GitHub Copilot Chat sessions into the same vault
- Optional: selective sync — only save conversations you tag with `#vault`
- Version tracking with `--version` flag

---

## Why this vs other sync tools

| Feature | obsidian-vault-sync | Most others |
|---|---|---|
| Memory symlink (Claude's memory = vault notes) | ✅ | ❌ |
| Multi-source support (sync multiple projects) | ✅ | ❌ |
| Zero API calls for classification | ✅ | ❌ (call a model) |
| Notes update as conversations continue | ✅ | Static snapshot |
| Copilot Chat support | ✅ | ❌ |
| Selective sync (`#vault` tag) | ✅ | ❌ |
| MCP tool (sync from inside Claude) | ✅ | ❌ |
| Pure Python, no external dependencies | ✅ | Varies |

---

## How incremental sync works

Every run, the script checks a manifest file (`vault/.sync/manifest.json`) that stores the last-seen modification timestamp for each transcript. If the transcript hasn't changed, the note is skipped. If a conversation continues and Claude adds new messages, the transcript's mtime changes, the manifest sees the delta, and the note is updated on the next sync.

This means:
- **Active conversations stay current** as long as you sync on a schedule (see [Auto-sync](#auto-sync))
- First run processes everything. After that, only new or changed sessions are touched.
- To force a full rebuild, bump `format_version` in `~/.obsidian_vault_sync.conf` by 1.

---

## Quick start

### 1. Install

**Option A: Install directly from GitHub (recommended)**

```bash
# Using pip
pip install git+https://github.com/arya51-ai/obsidian-vault-sync.git

# Or using uv
uv pip install git+https://github.com/arya51-ai/obsidian-vault-sync.git
```

**Option B: Clone and install from source**

```bash
# Clone the repository
git clone https://github.com/arya51-ai/obsidian-vault-sync.git
cd obsidian-vault-sync

# Install with uv (recommended)
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e .

# Or install with pip
pip install -e .
```

### 2. First run (interactive setup)

On first run, the app will guide you through an interactive setup (similar to cookiecutter):

```bash
obsidian-vault-sync
```

Or run the module directly:
```bash
python -m obsidian_vault_sync.sync
```

The interactive setup will prompt you for:
- **vault_path** - The location of your Obsidian vault (validates that .obsidian folder exists)
- **conversation_folder** - Where to store synced conversations (default: `claude-chats`)

Press Enter to accept the default value shown in brackets.

The default vault path is OS-specific:
- **macOS/Linux**: `~/Documents/obsidian/my-notes`
- **Windows**: `~/OneDrive/Documents/obsidian/my-notes` (if OneDrive exists), otherwise `~/Documents/obsidian/my-notes`

**Example:**
```
vault_path [/Users/you/Documents/obsidian/my-notes]: /Users/you/MyVault
conversation_folder [claude-chats]:
```

If validation fails, the app will exit with an error message. If everything checks out, the configuration is saved silently.

This creates two configuration files:

**`~/.obsidian_vault_sync.conf`** - Global settings
```json
{
  "vault_path": "<selected vault path>",
  "conversation_folder": "<selected folder>",
  "format_version": 4,
  "selective_mode": false,
  "vault_tag": "#vault",
  "copilot_dir": null
}
```

**`{vault}/claude-chats/CLAUDE_PROJECTS.md`** - Project paths with optional metadata
```markdown
## Active Projects

- [x] ~/.claude/projects/ | label: My App | hub: my_app | tag: myapp | kw: python,api
- [x] ~/src/my-project/.claude/config/projects/ | label: Work Project | tag: work

## Additional Projects

Add more paths below:
- [ ] ~/other/project/.claude/config/
```

**Re-run interactive setup:**

To reconfigure after initial setup, use the `--init` flag:

```bash
obsidian-vault-sync --init
```

### 3. Enable your Claude projects

Edit `CLAUDE_PROJECTS.md` (created in your vault under `claude-chats/`):

```bash
# You can edit this right in Obsidian, or from terminal
nano ~/path/to/vault/claude-chats/CLAUDE_PROJECTS.md
```

Enable projects by checking the boxes and optionally add metadata inline:
- `[x]` = enabled (will be synced)
- `[ ]` = disabled (will be skipped)

**Basic example:**
```markdown
- [x] ~/.claude/projects/
- [ ] ~/other/project/.claude/config/
```

**With inline metadata (optional):**
```markdown
- [x] ~/.claude/projects/ | label: My App | hub: project_myapp | tag: myapp | kw: python,api,backend
- [x] ~/work/.claude/config/projects/ | label: Work Notes | tag: work | kw: standup,sprint,jira
```

Metadata attributes:
- `label` — display name in the vault
- `hub` — your memory note filename (without `.md`)
- `tag` — Obsidian tag for filtering
- `kw` — comma-separated keywords that identify this project (title match = 3×, body = 1×)

All attributes are optional. Use pipe (`|`) to separate the path from metadata, and pipes to separate multiple attributes.

The script will automatically discover and sync all projects in each enabled base path. Each project's conversations will be organized into separate subdirectories under `Conversations/`, and memory folders will be symlinked separately under `Memory/`.

### 4. Run sync

```bash
obsidian-vault-sync
```

Or run the module directly:
```bash
python -m obsidian_vault_sync.sync
```

**Example output:**

```
Processing project: -Users-dad-src (87 sessions)
  5 new/updated

Processing project: -my-project (40 sessions)
  7 new/updated

Vault: /Users/you/MyVault
Claude: 127 scanned | 12 new/updated
Total notes: 89
```

Check the version:
```bash
obsidian-vault-sync --version
# obsidian-vault-sync 3.0.0
```

Open your vault in Obsidian — `Home.md` is the entry point, `Conversations/_Index.md` is the full searchable index, `Memory/` contains live Claude memory for each project.

---

## Auto-sync

### macOS (launchd — recommended)

```bash
cat > ~/Library/LaunchAgents/com.obsidian.vault-sync.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.obsidian.vault-sync</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/venv/bin/obsidian-vault-sync</string>
    </array>
    <key>StartInterval</key>
    <integer>1800</integer>
    <key>StandardErrorPath</key>
    <string>/tmp/vault-sync.err</string>
</dict>
</plist>
EOF
launchctl load ~/Library/LaunchAgents/com.obsidian.vault-sync.plist
```

### Linux / cron

```bash
# Every 30 minutes (adjust path to your installation)
*/30 * * * * /path/to/venv/bin/obsidian-vault-sync >> ~/.vault-sync.log 2>&1
```

---

## Sync from inside Claude (MCP)

Instead of waiting for cron, trigger a sync from within Claude chat using the MCP server.

### Setup

Add to `~/.claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "obsidian-vault-sync": {
      "command": "python3",
      "args": ["-m", "obsidian_vault_sync.mcp_server"]
    }
  }
}
```

Or if you installed to a specific virtual environment:
```json
{
  "mcpServers": {
    "obsidian-vault-sync": {
      "command": "/path/to/venv/bin/python3",
      "args": ["-m", "obsidian_vault_sync.mcp_server"]
    }
  }
}
```

Then in Claude, just ask: **"sync my vault"** — Claude calls the `sync_vault` tool and reports back what was updated.

---

## Selective sync

By default, every conversation is synced. If you only want to keep conversations that are actually worth storing, edit `~/.obsidian_vault_sync.conf`:

```json
{
  "selective_mode": true,
  "vault_tag": "#vault"
}
```

When `selective_mode` is `true`, a session is only synced if the `vault_tag` (default: `#vault`) appears anywhere in it — in a user message, a Claude response, anywhere. Just drop `#vault` in any message during a session you want to save.

Sessions without the tag are tracked in the manifest (so they aren't re-checked unless they change) but no note is written.

---

## Copilot Chat support

Export a session from VS Code: open the Copilot Chat panel → click `...` → **Export Chat...** → save as `.json`.

Set `copilot_dir` in `~/.obsidian_vault_sync.conf` to point at the folder where you save exports:

```json
{
  "copilot_dir": "/Users/you/copilot-exports"
}
```

Copilot notes land in the same vault, classified by the same project taxonomy, tagged `copilot/conversation` instead of `claude/conversation`.

---

## Vault structure

```
MyVault/
├── Home.md                           # entry point
├── Memory/                           # per-project memory symlinks
│   ├── -Users-you-src/  ──symlink──▶  ~/.claude/projects/-Users-you-src/memory/
│   │   ├── MEMORY.md                 # live memory index for this project
│   │   ├── project_myapp.md          # project memory note (hub)
│   │   └── ...
│   └── -my-project/  ──symlink──▶  ~/src/my-project/.claude/config/projects/-my-project/memory/
│       ├── MEMORY.md
│       └── ...
├── Conversations/
│   ├── _Index.md                     # searchable index, grouped by project
│   ├── -Users-you-src/               # conversations for first project
│   │   ├── 2025-06/
│   │   │   ├── 2025-06-15 - Auth flow redesign.md   → [[project_myapp]]
│   │   │   └── 2025-06-22 - Database migration.md   → [[project_myapp]]
│   │   └── 2025-07/
│   │       └── 2025-07-01 - Sprint planning.md      → [[project_work]]
│   └── -my-project/                  # conversations for second project
│       └── 2025-06/
│           └── 2025-06-20 - Feature implementation.md
└── .sync/
    └── manifest.json                 # tracks mtime per session
```

Each Claude project directory gets its own subfolder under `Conversations/` and its own memory symlink under `Memory/`. Obsidian Graph view shows project memory notes as hubs with conversations radiating as spokes.

---

## Customization

### Add a project

Edit `{vault}/claude-chats/CLAUDE_PROJECTS.md` and add a new line with optional metadata:

```markdown
- [x] ~/path/to/project/.claude/config/projects/ | label: New Project | hub: project_new | tag: new | kw: keyword1,keyword2
```

Run sync — new sessions matching those keywords are classified automatically.

### Enable or disable Claude project directories

Edit `{vault}/claude-chats/CLAUDE_PROJECTS.md` and use checkboxes:

```markdown
- [x] ~/.claude/projects/                    # enabled
- [x] ~/src/my-app/.claude/config/projects/  # enabled
- [ ] ~/old-project/.claude/config/          # disabled
```

You can edit this file right in Obsidian!

### Force a full rebuild

Edit `~/.obsidian_vault_sync.conf`:

```json
{
  "format_version": 5
}
```

Bump `format_version` by 1 to force a complete rebuild of all notes.

### Tune keyword weights

If you want to customize how projects are classified, edit the `_classify()` function in `src/obsidian_vault_sync/sync.py`:

```python
# In _classify() (sync.py:51)
score = sum((3 if k in tl else 0) + (1 if k in bl else 0) for k in proj["kw"])
#            ^ title weight          ^ body weight
```

---

## Troubleshooting

**"Configuration error: Vault path does not exist"**
Edit `~/.obsidian_vault_sync.conf` and set `vault_path` to point to your actual Obsidian vault directory.

**"No enabled projects found in CLAUDE_PROJECTS.md"**
Edit `{vault}/claude-chats/CLAUDE_PROJECTS.md` and check `[x]` at least one project path.

**"0 new/updated" after first run**
The manifest is up to date. If you want to force a rebuild, bump `format_version` in `~/.obsidian_vault_sync.conf`.

**"memory symlink failed: File exists"**
The symlink is already there from a previous run — not an error.

**"No .json files found" (Copilot)**
Make sure you exported sessions as `.json` from VS Code, not markdown. Check `copilot_dir` in `~/.obsidian_vault_sync.conf` points to the right folder.

**Copilot export format not recognized**
The reader handles two export formats. If yours looks different, open an issue with a redacted sample.

---

## FAQ

**Does it sync to Claude, or only from Claude?**
One-way only: Claude → Obsidian. Edits in Obsidian don't sync back.

**Does it work with Claude Web (claude.ai)?**
No — it reads Claude Code's local `.jsonl` transcript files. Web sessions aren't stored locally.

**Will notes update if I keep adding to a conversation?**
Yes. The manifest tracks modification timestamps. When a transcript changes, the note is updated on the next sync run.

**Can I use multiple Claude accounts / project directories?**
Yes! Starting with v2.0.0 (improved in v3.0.0), you can sync from multiple Claude project locations simultaneously. Edit `{vault}/claude-chats/CLAUDE_PROJECTS.md`:

```markdown
- [x] ~/.claude/projects/                    # personal projects
- [x] ~/work/.claude/config/projects/        # work projects
- [x] ~/src/my-app/.claude/config/projects/  # app-specific config
```

Each project directory will get its own subfolder under `Conversations/` and `Memory/`. You can easily enable/disable any project by toggling the checkbox!

**Can I rename a project after syncing?**
Yes — update the `label` in the `projects` array in `~/.obsidian_vault_sync.conf`. Old notes keep their old tag; new ones use the new label. To retag everything, bump `format_version` to trigger a full rebuild.

---

## License

MIT
