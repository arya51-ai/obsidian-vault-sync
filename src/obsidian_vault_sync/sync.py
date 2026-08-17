"""
Obsidian Vault Sync - Convert Claude (and Copilot) sessions to Obsidian notes

Reads Claude Code transcripts (.jsonl) from multiple Claude project directories
and converts them to markdown notes in your Obsidian vault, classified
by project and linked to memory hubs. Memory index symlinks as a live link.

Optionally syncs exported GitHub Copilot Chat sessions (see COPILOT_DIR).

Usage:
    python3 sync.py [--version]

Configuration:
    Configuration is managed through two files:
    1. ~/.obsidian_vault_sync.conf - Global settings (auto-created on first run)
    2. {vault}/claude-chats/CLAUDE_PROJECTS.md - Project paths with checkbox syntax

    On first run, both files will be created with sensible defaults.
    Edit them to customize your setup.

Output structure:
    Vault/
    ├── Home.md
    ├── Memory/ (symlinks to ~/.claude/.../memory per project)
    ├── Conversations/
    │   ├── _Index.md (searchable index)
    │   ├── {project-name}/
    │   │   ├── YYYY-MM/
    │   │   │   └── YYYY-MM-DD - Title.md
    │   │   └── ...
    │   └── ...
    └── .sync/
        └── manifest.json (incremental tracking)
"""

import argparse
import glob
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from obsidian_vault_sync import __version__
from obsidian_vault_sync.config import APP_CONFIG


def _classify(title, body):
    """Classify conversation by keyword match (title 3x weight, body 1x)."""
    tl, bl = (title or "").lower(), (body or "").lower()
    best, best_score = None, 0
    for proj in APP_CONFIG.projects:
        score = sum((3 if k in tl else 0) + (1 if k in bl else 0) for k in proj["kw"])
        if score > best_score:
            best, best_score = proj, score
    return best or APP_CONFIG.misc_project


# ---------- helpers ---------------------------------------------------------


def _load_manifest():
    try:
        return json.loads(APP_CONFIG.manifest_path.read_text())
    except Exception:
        return {}


def _save_manifest(m):
    APP_CONFIG.manifest_path.parent.mkdir(parents=True, exist_ok=True)
    APP_CONFIG.manifest_path.write_text(json.dumps(m))


def _sanitize(name, maxlen=70):
    """Remove invalid filename characters."""
    name = re.sub(r'[\\/:\*\?"<>\|\n\r\t]', " ", name or "")
    name = name.replace("[", "(").replace("]", ")")
    name = re.sub(r"\s+", " ", name).strip()
    return name[:maxlen].strip() or "Untitled"


def _strip_noise(text):
    """Remove system tags from Claude transcripts."""
    if not text:
        return ""
    for tag in (
        "system-reminder",
        "command-message",
        "command-name",
        "local-command-stdout",
        "command-args",
    ):
        text = re.sub(rf"<{tag}>.*?</{tag}>", "", text, flags=re.DOTALL)
    return text.strip()


def _short(s, n=200):
    """Truncate string to n chars."""
    if not isinstance(s, str):
        s = json.dumps(s, ensure_ascii=False)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n] + ("..." if len(s) > n else "")


def _tool_summary(name, inp):
    """Format tool call as summary line."""
    inp = inp or {}
    detail = ""
    for k in (
        "command",
        "file_path",
        "path",
        "pattern",
        "query",
        "url",
        "prompt",
        "description",
        "skill",
    ):
        if inp.get(k):
            detail = f" - `{_short(inp[k], 110)}`"
            break
    return f"\U0001f527 **{name}**{detail}"


def _render_user(content):
    """Extract and format user turn content."""
    parts, human = [], False
    if isinstance(content, str):
        t = _strip_noise(content)
        if t:
            human, parts = True, [t]
    elif isinstance(content, list):
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text":
                t = _strip_noise(b.get("text", ""))
                if t:
                    human = True
                    parts.append(t)
            elif b.get("type") == "tool_result":
                c = b.get("content", "")
                if isinstance(c, list):
                    c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
                if c:
                    parts.append(f"> ↳ *result:* {_short(c, 200)}")
    return human, "\n\n".join(parts).strip()


def _render_asst(content):
    """Extract and format assistant turn content."""
    parts = []
    if isinstance(content, str):
        if content.strip():
            parts.append(content.strip())
    elif isinstance(content, list):
        for b in content:
            if not isinstance(b, dict):
                continue
            bt = b.get("type")
            if bt == "text" and b.get("text", "").strip():
                parts.append(b["text"].strip())
            elif bt == "tool_use":
                parts.append(_tool_summary(b.get("name", "?"), b.get("input")))
    return "\n\n".join(parts).strip()


def _parse_ts(ts):
    """Parse ISO timestamp or unix ms timestamp."""
    if not ts:
        return None
    try:
        if isinstance(ts, (int, float)):
            ts = ts / 1000 if ts > 1e10 else ts
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except Exception:
        return None


def _write_note(turns, title, date, ym, sid, proj, conv_dir, source="claude"):
    """Write a conversation to a markdown note and return the output path."""
    hub = proj["hub"]
    outdir = conv_dir / ym
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"{date} - {_sanitize(title)}.md"
    if out.exists():
        out = outdir / f"{date} - {_sanitize(title, 60)} ({sid[:8]}).md"

    src_tag = "claude/conversation" if source == "claude" else "copilot/conversation"
    fm = [
        "---",
        f'title: "{title.replace(chr(34), chr(39))}"',
        f"date: {date}",
        f"project: {proj['label']}",
        f"source: {source}",
    ]
    if hub:
        fm.append(f'hub: "[[{hub}]]"')
    fm += [
        f"session: {sid}",
        f"turns: {len(turns)}",
        f"tags: [{src_tag}, project/{proj['tag']}]",
        "---",
        "",
    ]

    L = fm + [  # noqa: RUF005
        f"# {title}",
        "",
        "**Project:** "
        + (f"[[{hub}]]" if hub else proj["label"])
        + f"  ·  *{date}*  ·  *{len(turns)} turns*",
        "",
    ]
    last = None
    for kind, md in turns:
        if kind == "user":
            if last != "user":
                L += ["", "## \U0001f464 User", ""]
            L += [md, ""]
            last = "user"
        elif kind == "asst":
            label = "\U0001f916 Claude" if source == "claude" else "\U0001f916 Copilot"
            if last != "asst":
                L += ["", f"## {label}", ""]
            L += [md, ""]
            last = "asst"
        else:
            L += [md, ""]
    out.write_text("\n".join(L), encoding="utf-8")
    return out


# ---------- claude core -----------------------------------------------------


def _convert(path, manifest, conv_dir):
    """Convert a single Claude .jsonl transcript to a markdown note."""
    sid = Path(path).stem
    mtime = os.path.getmtime(path)
    rec = manifest.get(sid)
    if rec and abs(rec.get("mtime", 0) - mtime) < 1:
        out = rec.get("out", "")
        if out == "" or Path(out).exists():
            return None  # unchanged since last run

    title = None
    turns = []
    first_ts = None
    cwd = None
    first_human = ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            t = d.get("type")
            if t == "ai-title":
                title = d.get("aiTitle") or title
                continue
            if t not in ("user", "assistant"):
                continue
            if d.get("isSidechain"):
                continue
            first_ts = first_ts or d.get("timestamp")
            cwd = d.get("cwd") or cwd
            content = (d.get("message") or {}).get("content")
            if t == "user":
                human, md = _render_user(content)
                if md:
                    turns.append(("user" if human else "result", md))
                    if human and not first_human:
                        first_human = md[:500]
            else:
                md = _render_asst(content)
                if md:
                    turns.append(("asst", md))

    if not turns:
        manifest[sid] = {"mtime": mtime, "out": ""}
        return None

    # selective sync: skip unless #vault appears somewhere in the conversation
    if APP_CONFIG.selective_mode:
        all_text = " ".join(md for _, md in turns)
        if APP_CONFIG.vault_tag not in all_text:
            manifest[sid] = {"mtime": mtime, "out": "", "skipped": True}
            return None

    dt = _parse_ts(first_ts) or datetime.fromtimestamp(mtime, tz=timezone.utc)
    date = dt.strftime("%Y-%m-%d")
    ym = dt.strftime("%Y-%m")
    if not title:
        seed = next((x[1] for x in turns if x[0] == "user"), turns[0][1])
        title = _short(seed, 55)

    proj = _classify(title, first_human + " " + (Path(cwd).name if cwd else ""))
    hub = proj["hub"]

    out = _write_note(turns, title, date, ym, sid, proj, conv_dir, source="claude")

    old = (rec or {}).get("out")
    if old and old != str(out) and Path(old).exists():
        try:
            Path(old).unlink()
        except Exception:
            pass
    manifest[sid] = {
        "mtime": mtime,
        "out": str(out),
        "date": date,
        "project": proj["label"],
        "hub": hub,
    }
    return out


# ---------- copilot core ----------------------------------------------------


def _parse_copilot_file(path):
    """
    Try to parse a Copilot Chat exported JSON file.
    Handles the VS Code Chat export format (VS Code 1.85+).

    To export: open Copilot Chat panel → "..." menu → "Export Chat..." → save as .json
    """
    with open(path, encoding="utf-8", errors="replace") as fh:
        data = json.load(fh)

    # VS Code chat export: {"sessionId": "...", "requests": [...]}
    if isinstance(data, dict) and "requests" in data:
        sid = data.get("sessionId") or Path(path).stem
        title = data.get("title") or None
        turns = []
        first_ts = None

        for req in data.get("requests", []):
            # user message
            user_text = ""
            msg = req.get("message", {})
            if isinstance(msg, str):
                user_text = msg
            elif isinstance(msg, dict):
                user_text = (
                    msg.get("text") or msg.get("parts", [{}])[0].get("text", "")
                    if msg.get("parts")
                    else msg.get("text", "")
                )

            if user_text:
                turns.append(("user", user_text.strip()))

            # timestamp (unix ms or ISO)
            if not first_ts:
                ts = req.get("timestamp") or req.get("time")
                first_ts = _parse_ts(ts)

            # assistant response — several possible shapes
            resp = req.get("response") or req.get("result") or ""
            resp_text = ""
            if isinstance(resp, str):
                resp_text = resp
            elif isinstance(resp, list):
                parts = []
                for r in resp:
                    if isinstance(r, str):
                        parts.append(r)
                    elif isinstance(r, dict):
                        parts.append(r.get("value") or r.get("text") or r.get("content") or "")
                resp_text = "\n\n".join(p for p in parts if p)
            elif isinstance(resp, dict):
                resp_text = resp.get("value") or resp.get("text") or ""

            if resp_text:
                turns.append(("asst", resp_text.strip()))

        return sid, title, turns, first_ts

    # Array of message objects: [{"role": "user"|"assistant", "content": "..."}, ...]
    if isinstance(data, list) and data and isinstance(data[0], dict) and "role" in data[0]:
        sid = Path(path).stem
        turns = []
        first_ts = None
        for msg in data:
            role = msg.get("role", "")
            content = msg.get("content") or msg.get("text") or ""
            if isinstance(content, list):
                content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
            if not content:
                continue
            if role == "user":
                turns.append(("user", content.strip()))
            elif role in ("assistant", "copilot", "model"):
                turns.append(("asst", content.strip()))
            if not first_ts:
                first_ts = _parse_ts(msg.get("timestamp") or msg.get("time"))
        return sid, None, turns, first_ts

    return None, None, [], None


def _convert_copilot(path, manifest, conv_dir):
    """Convert a single exported Copilot Chat JSON file to a markdown note."""
    sid = f"copilot_{Path(path).stem}"
    mtime = os.path.getmtime(path)
    rec = manifest.get(sid)
    if rec and abs(rec.get("mtime", 0) - mtime) < 1:
        out = rec.get("out", "")
        if out == "" or Path(out).exists():
            return None

    _, title, turns, first_ts = _parse_copilot_file(path)
    if not turns:
        manifest[sid] = {"mtime": mtime, "out": ""}
        return None

    if APP_CONFIG.selective_mode:
        all_text = " ".join(md for _, md in turns)
        if APP_CONFIG.vault_tag not in all_text:
            manifest[sid] = {"mtime": mtime, "out": "", "skipped": True}
            return None

    dt = first_ts or datetime.fromtimestamp(mtime, tz=timezone.utc)
    date = dt.strftime("%Y-%m-%d")
    ym = dt.strftime("%Y-%m")
    if not title:
        seed = next((md for kind, md in turns if kind == "user"), turns[0][1])
        title = _short(seed, 55)

    first_human = next((md for kind, md in turns if kind == "user"), "")
    proj = _classify(title, first_human[:500])
    out = _write_note(turns, title, date, ym, sid, proj, conv_dir, source="copilot")

    old = (rec or {}).get("out")
    if old and old != str(out) and Path(old).exists():
        try:
            Path(old).unlink()
        except Exception:
            pass
    manifest[sid] = {
        "mtime": mtime,
        "out": str(out),
        "date": date,
        "project": proj["label"],
        "hub": proj["hub"],
    }
    return out


# ---------- vault setup -----------------------------------------------------


def _ensure_memory_link(mem_src, project_name):
    """Symlink memory into vault for a specific project."""
    mem_parent = APP_CONFIG.vault_path_resolved / "Memory"
    # If Memory is a symlink from old version, remove it
    if mem_parent.is_symlink():
        try:
            mem_parent.unlink()
        except Exception:
            pass
    # Create Memory directory if it doesn't exist
    if not mem_parent.exists():
        mem_parent.mkdir(parents=True, exist_ok=True)
    link = mem_parent / project_name
    if link.is_symlink() or link.exists():
        return
    try:
        link.symlink_to(mem_src, target_is_directory=True)
    except Exception as e:
        print(f"  ! memory symlink for {project_name}: {e}", file=sys.stderr)


def _ensure_home():
    """Create Home.md if missing."""
    home = APP_CONFIG.vault_path_resolved / "Home.md"
    if home.exists():
        return
    home.write_text(
        "---\ntitle: Obsidian Vault\ntags: [claude/home]\n---\n\n"
        "# \U0001f3e0 Obsidian Vault\n\n"
        "Your Claude work in Obsidian.\n\n"
        "- \U0001f9e0 [[Memory/MEMORY|Memory index]] - live, synced from Claude\n"
        "- \U0001f4ac [[Conversations/_Index|Conversations index]] - every session\n\n"
        "Each conversation links to its project's Memory note.\n\n"
        "## Refresh\n\n"
        "```sh\nobsidian-vault-sync\n```\n",
        encoding="utf-8",
    )


def _build_index(manifest):
    """Generate Conversations/_Index.md."""
    groups = defaultdict(list)
    for sid, rec in manifest.items():
        if sid == "_format":
            continue
        out = rec.get("out")
        if not out or not Path(out).exists():
            continue
        groups[rec.get("project", "Misc")].append(
            (rec.get("date", ""), Path(out).stem, rec.get("hub"))
        )
    order = [p["label"] for p in APP_CONFIG.projects] + ["Misc"]
    total = sum(len(v) for v in groups.values())
    L = [
        "---",
        "title: Conversations Index",
        "tags: [claude/index]",
        "---",
        "",
        f"# \U0001f4ac Conversations ({total})",
        "",
        "Grouped by project. Each heading links to that project's Memory hub.",
        "",
    ]
    for label in order:
        items = groups.get(label)
        if not items:
            continue
        hub = next((h for _, _, h in items if h), None)
        head = f"\n## {label} ({len(items)})"
        if hub:
            head += f"  ·  [[{hub}]]"
        L.append(head)
        L.append("")
        for _, stem, _ in sorted(items, reverse=True):
            L.append(f"- [[{stem}]]")
    (APP_CONFIG.conv_dir / "_Index.md").write_text("\n".join(L), encoding="utf-8")


# ---------- main ------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Obsidian Vault Sync - Convert Claude (and Copilot) sessions to Obsidian notes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", "-v", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--init",
        action="store_true",
        help="Run interactive configuration setup (will overwrite existing config)",
    )
    args = parser.parse_args()

    # Handle --init flag
    if args.init:
        from obsidian_vault_sync.config import init_config

        init_config(force=True)
        return

    APP_CONFIG.conv_dir.mkdir(parents=True, exist_ok=True)
    _ensure_home()
    manifest = _load_manifest()
    if manifest.get("_format") != APP_CONFIG.format_version:
        for m in APP_CONFIG.conv_dir.rglob("*.md"):
            if m.name != "_Index.md":
                try:
                    m.unlink()
                except Exception:
                    pass
        manifest = {"_format": APP_CONFIG.format_version}

    total_files = 0
    total_new = 0

    # Iterate over all Claude project paths
    for base_path_str in APP_CONFIG.claude_project_paths:
        base_path = Path(base_path_str).expanduser()
        if not base_path.exists():
            print(f"  ! Path does not exist: {base_path}", file=sys.stderr)
            continue

        # Find all project directories in this base path
        project_dirs = [d for d in base_path.iterdir() if d.is_dir()]

        for project_dir in project_dirs:
            project_name = project_dir.name
            mem_src = project_dir / "memory"
            conv_dir = APP_CONFIG.conv_dir / project_name

            # Ensure memory link for this project
            if mem_src.exists():
                _ensure_memory_link(mem_src, project_name)

            # Claude sessions for this project
            files = sorted(glob.glob(str(project_dir / "*.jsonl")))
            if not files:
                continue

            print(f"\nProcessing project: {project_name} ({len(files)} sessions)")
            new = 0
            for i, p in enumerate(files):
                try:
                    if _convert(p, manifest, conv_dir):
                        new += 1
                except Exception as e:
                    print(f"  ! {Path(p).name}: {e}", file=sys.stderr)
                if (i + 1) % 150 == 0:
                    print(f"  ...{i + 1}/{len(files)}")

            total_files += len(files)
            total_new += new
            print(f"  {new} new/updated")

    # Copilot sessions (opt-in)
    cop_new = 0
    if APP_CONFIG.copilot_dir:
        cop_files = sorted(glob.glob(str(Path(APP_CONFIG.copilot_dir) / "*.json")))
        if not cop_files:
            print(
                f"  ! COPILOT_DIR set but no .json files found in {APP_CONFIG.copilot_dir}",
                file=sys.stderr,
            )
        else:
            # Use default CONV_DIR for Copilot sessions
            for p in cop_files:
                try:
                    if _convert_copilot(p, manifest, APP_CONFIG.conv_dir):
                        cop_new += 1
                except Exception as e:
                    print(f"  ! copilot {Path(p).name}: {e}", file=sys.stderr)

    _save_manifest(manifest)
    _build_index(manifest)

    total = len([m for m in APP_CONFIG.conv_dir.rglob("*.md") if not m.name.startswith("_")])
    print(f"\nVault: {APP_CONFIG.vault_path_resolved}")
    mode = f" [selective: {APP_CONFIG.vault_tag}]" if APP_CONFIG.selective_mode else ""
    print(f"Claude: {total_files} scanned | {total_new} new/updated{mode}")
    if APP_CONFIG.copilot_dir:
        print(f"Copilot: {cop_new} new/updated")
    print(f"Total notes: {total}")


# uv run src/obsidian_vault_sync/sync.py

if __name__ == "__main__":
    main()
