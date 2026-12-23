#!/usr/bin/env python3
"""messages_db.py — read-only CLI over the local macOS Messages database.

Clean-room implementation. Uses only the Python standard library.

All commands open ~/Library/Messages/chat.db strictly read-only via a
`file:...?mode=ro` URI. The Messages app does NOT need to be running.
The host process (terminal/agent) needs Full Disk Access for this file.

Subcommands (all emit JSON on stdout):
    check        probe DB readability + schema version facts
    chats        list conversations (stable chat.guid key, unread_count,
                 send_allowed)
    read         read messages of one conversation (reactions incl. custom
                 emoji tapbacks, date_edited)
    search       full-history text search (FTS if present, else LIKE)
    stats        per-day / per-chat message activity counts
    attachments  attachment metadata + resolved absolute paths for a chat
    allowlist    manage the send-approvals JSON file (never touches chat.db)

Exit codes: 0 = ok; 1 = operational error (JSON error on stderr); 2 = usage.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

# ---------------------------------------------------------------------------
# Constants — keep every date/field mapping here
# ---------------------------------------------------------------------------

APPLE_EPOCH_OFFSET = 978307200          # 2001-01-01T00:00:00Z vs Unix epoch
NS_PER_SEC = 1_000_000_000

DB_RELATIVE_PATH = Path("Library/Messages/chat.db")

CONNECT_TIMEOUT_S = 5.0                 # sqlite busy/lock timeout
QUERY_DEADLINE_S = 15.0                 # hard cap per statement via progress handler

PREVIEW_MAX_CHARS = 120
SNIPPET_CONTEXT_CHARS = 60
DEFAULT_ATTACHMENTS_LIMIT = 200

# Tapback / reaction associated_message_type -> name (approximate mapping).
# These rows point at the original message via associated_message_guid,
# formatted as "bp:<original-guid>" (whole balloon) or "p:<part>/<original-guid>".
# 2006 = custom-emoji tapback: the emoji itself lives in
# message.associated_message_emoji (verified on this schema; the sibling
# column name associated_message_text does NOT exist here — the plain `text`
# column only holds a localized system phrase like "Reacted 😅 to an image").
TAPBACK_TYPES = {
    2000: "love",
    2001: "like",
    2002: "dislike",
    2003: "laugh",
    2004: "emphasize",
    2005: "question",
    2006: "custom_emoji",
}
# 3000+N rows are the "removed tapback <N>" counterpart events (text holds
# phrases like "收回了赞：…"). Processing adds/removes in date order yields
# the currently-visible reaction set.
TAPBACK_REMOVE_BASE = 3000
# Candidate columns (first present wins at runtime) holding the 2006 emoji.
TAPBACK_EMOJI_COLUMNS = ("associated_message_emoji", "associated_message_text")
TAPBACK_GUID_RE = re.compile(r"^(?:p:\d+/|bp:)(.+)$")

# Columns the newer features use when present; absence degrades the specific
# output field to null instead of failing (reported by `check`).
OPTIONAL_COLUMNS = {
    "chat": {
        "last_read_message_timestamp": "chats.unread_count / chats.last_read",
    },
    "message": {
        "date_edited": "read.date_edited",
        "associated_message_emoji": "read.reactions emoji for type 2006",
    },
}

# Send-approval allowlist (pure JSON config; never touches chat.db).
ALLOWLIST_RELATIVE_PATH = Path(".config/messages-skill/send-approvals.json")

# Real, user-visible messages: not tapbacks, not stickers, not edited-parts
# bookkeeping rows (associated_message_type 2/3/1000/...). Those exist in the
# table but are metadata, not transcript entries.
REAL_MESSAGE_WHERE = "(m.associated_message_type IS NULL OR m.associated_message_type = 0)"

# Minimum schema this tool relies on, per table (introspected before querying).
REQUIRED_COLUMNS = {
    "message": {"ROWID", "guid", "text", "handle_id", "date", "is_from_me",
                "service", "date_delivered", "date_read",
                "associated_message_guid", "associated_message_type"},
    "chat": {"ROWID", "guid", "chat_identifier", "display_name",
             "service_name", "style"},
    "chat_message_join": {"chat_id", "message_id", "message_date"},
    "handle": {"ROWID", "id", "service"},
    "chat_handle_join": {"chat_id", "handle_id"},
    "attachment": {"ROWID", "guid", "filename", "mime_type", "total_bytes",
                   "transfer_state", "transfer_name", "is_outgoing", "uti"},
    "message_attachment_join": {"message_id", "attachment_id"},
}

FDA_HINT = (
    "系统设置 → 隐私与安全性 → 完全访问（Full Disk Access）→ "
    "为运行本命令的宿主终端/agent 进程（及其父进程）开启授权后重试。"
    "注意：读取 chat.db 不需要「信息」App 运行或登录，只需要全盘访问。"
)

# Error substrings that mean TCC / Full Disk Access denial. "authorization
# denied" arrives as sqlite3.DatabaseError (not OperationalError) on macOS.
ACCESS_DENIED_MARKERS = (
    "unable to open database file",
    "disk i/o error",
    "operation not permitted",
    "not authorized",
    "authorization denied",
    "permission denied",
)


class CliError(Exception):
    """Operational error carrying a machine-readable code + human hint."""

    def __init__(self, code, message, hint=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint


# ---------------------------------------------------------------------------
# DB open / introspection helpers
# ---------------------------------------------------------------------------

def db_file_path():
    return Path.home() / DB_RELATIVE_PATH


def open_ro():
    """Open chat.db strictly read-only. Raises CliError with actionable hints."""
    path = db_file_path()
    if not path.exists():
        raise CliError(
            "db_missing",
            f"未找到 {path}：本机可能从未使用「信息」App，或当前用户无此数据库。",
            hint="确认此 Mac 已登录并在「信息」App 中产生过会话。",
        )
    uri = "file:" + quote(str(path)) + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=CONNECT_TIMEOUT_S)
        conn.row_factory = sqlite3.Row
        deadline = time.monotonic() + QUERY_DEADLINE_S

        def _guard():
            return 1 if time.monotonic() > deadline else 0

        conn.set_progress_handler(_guard, 100_000)
        conn.execute(f"PRAGMA busy_timeout = {int(CONNECT_TIMEOUT_S * 1000)}")
        # Force a real open+read now so permission errors surface here.
        conn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
        return conn
    except sqlite3.DatabaseError as exc:
        msg = str(exc)
        if any(marker in msg.lower() for marker in ACCESS_DENIED_MARKERS):
            raise CliError(
                "db_access_denied",
                f"无法读取 {path}（{msg}）。这几乎总是 TCC 全盘访问被拒。",
                hint=FDA_HINT,
            ) from exc
        if "interrupted" in msg.lower() or "timeout" in msg.lower():
            raise CliError("query_timeout", f"查询超时：{msg}") from exc
        raise CliError("db_error", f"打开数据库失败：{msg}") from exc


def introspect(conn):
    """Return {table_name: set(column_names)} for the current schema."""
    cols = {}
    for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall():
        table = row["name"]
        cols[table] = {r["name"] for r in conn.execute(
            f'PRAGMA table_info("{table}")'
        ).fetchall()}
    return cols


def require_schema(schema, tables=None):
    """Verify required tables/columns exist; raise a clear error otherwise."""
    missing = []
    for table in (tables or REQUIRED_COLUMNS):
        if table not in schema:
            missing.append(f"表 {table} 整体缺失")
            continue
        for col in REQUIRED_COLUMNS[table] - schema[table]:
            missing.append(f"{table}.{col}")
    if missing:
        raise CliError(
            "schema_unsupported",
            "chat.db schema 与本工具预期不符（可能是全新或未来版本）："
            + "；".join(sorted(missing)),
            hint="检查 macOS 版本；必要时更新本 skill。",
        )


# ---------------------------------------------------------------------------
# Value mapping helpers (dates, text, paths)
# ---------------------------------------------------------------------------

def apple_ns_to_iso(ns):
    """Apple epoch nanoseconds (2001-01-01 based) -> local ISO-8601 string."""
    if ns is None or ns <= 0:
        return None
    seconds = ns // NS_PER_SEC + APPLE_EPOCH_OFFSET
    try:
        return datetime.fromtimestamp(seconds).isoformat(timespec="seconds")
    except (OverflowError, OSError, ValueError):
        return None


def iso_to_apple_ns(text):
    """Parse an ISO date/datetime or a relative offset like -7d/-12h/-30m/-2w
    (interpreted in local time) into Apple epoch nanoseconds."""
    rel = re.fullmatch(r"(-?\d+)([dDhHmMwW])", text.strip())
    if rel:
        n, unit = int(rel.group(1)), rel.group(2).lower()
        delta = {"d": timedelta(days=n), "h": timedelta(hours=n),
                 "m": timedelta(minutes=n), "w": timedelta(weeks=n)}[unit]
        epoch = time.time() + delta.total_seconds()
    else:
        norm = text.strip().replace("T", " ")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(norm, fmt)
                break
            except ValueError:
                continue
        else:
            raise CliError(
                "bad_time_arg",
                f"无法解析时间参数：{text!r}（支持 ISO 日期/时间或 -7d/-12h/-30m/-2w）",
            )
        epoch = dt.timestamp()
    return int((epoch - APPLE_EPOCH_OFFSET) * NS_PER_SEC)


def preview(text):
    if text is None:
        return None
    flat = " ".join(text.split())
    if len(flat) > PREVIEW_MAX_CHARS:
        flat = flat[: PREVIEW_MAX_CHARS - 1] + "…"
    return flat


def snippet(text, term):
    """Case-insensitive window around the first match of term."""
    if text is None:
        return None
    low, tlow = text.lower(), term.lower()
    idx = low.find(tlow)
    if idx < 0:
        return preview(text)
    start = max(0, idx - SNIPPET_CONTEXT_CHARS)
    end = min(len(text), idx + len(term) + SNIPPET_CONTEXT_CHARS)
    out = text[start:end]
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return prefix + out + suffix


def like_escape(term):
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def resolve_attachment_path(filename):
    """attachment.filename is relative to ~ (starts with '~'); expand it."""
    if not filename:
        return None
    if filename.startswith("~"):
        return str(Path.home() / filename[1:].lstrip("/"))
    return filename


TRANSFER_STATE_LABELS = {0: "complete"}


def transfer_state_label(state):
    return TRANSFER_STATE_LABELS.get(state, "unknown_or_pending")


# ---------------------------------------------------------------------------
# Chat resolution (--chat accepts guid / ROWID / exact display name)
# ---------------------------------------------------------------------------

def fetch_chat_row(conn, ref):
    rows = None
    if re.fullmatch(r"\d+", ref.strip()):
        rows = conn.execute(
            "SELECT ROWID, guid, chat_identifier, display_name, service_name, style"
            " FROM chat WHERE ROWID = ?", (int(ref),)
        ).fetchall()
    if not rows:
        rows = conn.execute(
            "SELECT ROWID, guid, chat_identifier, display_name, service_name, style"
            " FROM chat WHERE guid = ?", (ref,)
        ).fetchall()
    if not rows:
        rows = conn.execute(
            "SELECT ROWID, guid, chat_identifier, display_name, service_name, style"
            " FROM chat WHERE display_name = ? COLLATE NOCASE"
            " OR chat_identifier = ? COLLATE NOCASE",
            (ref, ref),
        ).fetchall()
    if not rows:
        raise CliError(
            "chat_not_found",
            f"找不到会话：{ref!r}（可用 chats 命令列出 guid/ROWID/名称）",
        )
    if len(rows) > 1:
        cands = [
            {"rowid": r["ROWID"], "guid": r["guid"],
             "name": r["display_name"] or r["chat_identifier"]}
            for r in rows
        ]
        raise CliError(
            "chat_ambiguous",
            f"名称 {ref!r} 匹配到 {len(rows)} 个会话，请改用 guid 或 ROWID 消歧。",
            hint=json.dumps(cands, ensure_ascii=False),
        )
    return rows[0]


def chat_label(row):
    return row["display_name"] or row["chat_identifier"] or row["guid"]


# ---------------------------------------------------------------------------
# Send-approval allowlist (~/.config/messages-skill/send-approvals.json)
# Pure JSON file operations — this never opens chat.db.
# ---------------------------------------------------------------------------

def allowlist_path():
    return Path.home() / ALLOWLIST_RELATIVE_PATH


def load_allowlist():
    """Read the approvals file; missing file = empty list (feature off)."""
    path = allowlist_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CliError(
            "allowlist_unreadable",
            f"无法读取放行表 {path}：{exc}",
            hint="修复或删除该 JSON 文件后重试（删除 = 全部撤销放行）。",
        )
    if not isinstance(data, list):
        raise CliError(
            "allowlist_unreadable",
            f"放行表 {path} 内容不是 JSON 数组。",
            hint="修复或删除该 JSON 文件后重试。",
        )
    return [e for e in data if isinstance(e, dict) and e.get("guid")]


def save_allowlist(entries):
    path = allowlist_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(entries, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.chmod(path, 0o600)


def allowlist_guids():
    return {e["guid"] for e in load_allowlist()}


def cmd_allowlist(args):
    path = allowlist_path()
    if args.allowlist_command == "list":
        entries = load_allowlist()
        emit({"ok": True, "data": {
            "file": str(path),
            "exists": path.exists(),
            "count": len(entries),
            "entries": entries,
        }})
        return
    if args.allowlist_command == "add":
        entries = load_allowlist()
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        existing = next((e for e in entries if e["guid"] == args.chat), None)
        if existing:
            # Preserve prior scope unless a new explicit grant is supplied.
            if args.display_name is not None:
                existing["display_name"] = args.display_name
            entry = existing
            added = False
        else:
            entry = {"guid": args.chat,
                     "display_name": args.display_name,
                     "added_at": now}
            entries.append(entry)
            added = True
        if args.scope is not None:
            entry["scope"] = args.scope
            entry["scope_updated_at"] = now
        save_allowlist(entries)
        emit({"ok": True, "data": {
            "file": str(path), "added": added, "entry": entry,
        }})
        return
    if args.allowlist_command == "remove":
        entries = load_allowlist()
        remaining = [e for e in entries if e["guid"] != args.chat]
        if len(remaining) == len(entries):
            raise CliError(
                "not_in_allowlist",
                f"guid {args.chat!r} 不在放行表中（可能已移除）。",
                hint="用 allowlist list 查看当前条目。",
            )
        save_allowlist(remaining)
        emit({"ok": True, "data": {
            "file": str(path), "removed": args.chat,
            "count": len(remaining),
        }})
        return


# ---------------------------------------------------------------------------
# Subcommand implementations
# ---------------------------------------------------------------------------

def cmd_check(_args):
    path = db_file_path()
    info = {
        "db_path": str(path),
        "db_exists": path.exists(),
        "readable": False,
    }
    if path.exists():
        try:
            info["size_bytes"] = path.stat().st_size
            info["mtime"] = datetime.fromtimestamp(path.stat().st_mtime).isoformat(
                timespec="seconds")
        except OSError:
            pass

    conn = open_ro()
    try:
        schema = introspect(conn)
        missing = []
        for table, need in REQUIRED_COLUMNS.items():
            if table not in schema:
                missing.append(table)
            else:
                missing += sorted(need - schema[table])
        info.update({
            "readable": True,
            "schema_ok": not missing,
            "missing_schema_items": missing,
            "tables_present": sorted(set(REQUIRED_COLUMNS) & set(schema)),
            "fts": detect_fts(conn)[0],
        })
        optional = {}
        for table, cols in OPTIONAL_COLUMNS.items():
            for col, feature in cols.items():
                present = table in schema and col in schema[table]
                optional[f"{table}.{col}"] = {
                    "present": present,
                    "used_for": feature,
                }
        info["optional_columns"] = optional
        info["supports_unread_count"] = optional.get(
            "chat.last_read_message_timestamp", {}).get("present", False)
        info["supports_date_edited"] = optional.get(
            "message.date_edited", {}).get("present", False)
        info["supports_custom_emoji_tapback"] = optional.get(
            "message.associated_message_emoji", {}).get("present", False)
        if not missing:
            row = conn.execute(
                "SELECT COUNT(*) AS n, MIN(date) AS lo, MAX(date) AS hi FROM message"
            ).fetchone()
            info["message_count"] = row["n"]
            info["oldest_message"] = apple_ns_to_iso(row["lo"])
            info["newest_message"] = apple_ns_to_iso(row["hi"])
            info["chat_count"] = conn.execute(
                "SELECT COUNT(*) FROM chat").fetchone()[0]
        emit({"ok": True, "data": info})
    finally:
        conn.close()


def detect_fts(conn):
    """Runtime introspection for an FTS virtual table exposing message text.
    Returns (name_or_None, {fts_table: columns}). Never hardcodes a name."""
    candidates = {}
    rows = conn.execute(
        "SELECT name, sql FROM sqlite_master"
        " WHERE type = 'table' AND lower(sql) LIKE '%using fts%'"
    ).fetchall()
    for row in rows:
        cols = [r["name"] for r in conn.execute(
            f'PRAGMA table_info("{row["name"]}")').fetchall()]
        candidates[row["name"]] = cols
    usable = None
    for name, cols in candidates.items():
        if "text" in [c.lower() for c in cols]:
            usable = name
            break
    return usable, candidates


def chat_participants(conn, chat_rowid):
    rows = conn.execute(
        "SELECT DISTINCT h.id, h.service FROM chat_handle_join chj"
        " JOIN handle h ON h.ROWID = chj.handle_id WHERE chj.chat_id = ?"
        " ORDER BY h.id", (chat_rowid,)
    ).fetchall()
    return [{"id": r["id"], "service": r["service"]} for r in rows]


def cmd_chats(args):
    conn = open_ro()
    try:
        schema = introspect(conn)
        require_schema(schema)
        has_frontier = ("chat" in schema
                        and "last_read_message_timestamp" in schema["chat"])
        allowed = allowlist_guids()
        where, params = ["1=1"], []
        if args.query:
            needle = f"%{like_escape(args.query)}%"
            where.append(
                "(chat.display_name LIKE ? ESCAPE '\\'"
                " OR chat.chat_identifier LIKE ? ESCAPE '\\'"
                " OR EXISTS (SELECT 1 FROM chat_handle_join chj JOIN handle h"
                "   ON h.ROWID = chj.handle_id WHERE chj.chat_id = chat.ROWID"
                "   AND h.id LIKE ? ESCAPE '\\'))"
            )
            params += [needle, needle, needle]
        frontier_col = ", chat.last_read_message_timestamp" if has_frontier else ""
        chats = conn.execute(
            f"SELECT chat.ROWID, chat.guid, chat.chat_identifier, chat.display_name,"
            f" chat.service_name, chat.style{frontier_col},"
            f" (SELECT MAX(cmj.message_date) FROM chat_message_join cmj"
            f"   WHERE cmj.chat_id = chat.ROWID) AS last_date"
            f" FROM chat WHERE {' AND '.join(where)}"
            f" ORDER BY last_date DESC LIMIT ? OFFSET ?",
            params + [args.limit, args.offset],
        ).fetchall()

        out = []
        for c in chats:
            last = conn.execute(
                f"SELECT m.text, m.date FROM message m"
                f" JOIN chat_message_join cmj ON cmj.message_id = m.ROWID"
                f" WHERE cmj.chat_id = ? AND {REAL_MESSAGE_WHERE}"
                f" ORDER BY m.date DESC LIMIT 1", (c["ROWID"],)
            ).fetchone()
            count = conn.execute(
                f"SELECT COUNT(*) FROM chat_message_join cmj JOIN message m"
                f" ON m.ROWID = cmj.message_id WHERE cmj.chat_id = ?"
                f" AND {REAL_MESSAGE_WHERE}", (c["ROWID"],)
            ).fetchone()[0]
            # Precise unread count: messages strictly newer than the chat's
            # read frontier (chat.last_read_message_timestamp, same 2001-epoch
            # nanosecond unit as message.date). frontier = 0 means "never
            # marked read" -> every inbound message counts as unread (blue
            # dot stays until the chat is opened), which the same comparison
            # yields naturally since all real dates are positive.
            unread = None
            if has_frontier:
                unread = conn.execute(
                    "SELECT COUNT(*) FROM message m"
                    " JOIN chat_message_join j ON j.message_id = m.ROWID"
                    " WHERE j.chat_id = ?"
                    "   AND m.is_from_me = 0"
                    "   AND COALESCE(m.associated_message_type, 0) = 0"
                    "   AND m.date > (SELECT last_read_message_timestamp"
                    "                 FROM chat WHERE ROWID = ?)",
                    (c["ROWID"], c["ROWID"]),
                ).fetchone()[0]
            out.append({
                "rowid": c["ROWID"],
                "guid": c["guid"],
                "chat_identifier": c["chat_identifier"],
                "display_name": c["display_name"],
                "service_name": c["service_name"],
                "is_group": (";+;" in (c["guid"] or "")) or c["style"] == 43,
                "participants": chat_participants(conn, c["ROWID"]),
                "message_count": count,
                "unread_count": unread,
                "last_read": (apple_ns_to_iso(c["last_read_message_timestamp"])
                              if has_frontier else None),
                "send_allowed": c["guid"] in allowed,
                "last_message": {
                    "date": apple_ns_to_iso(last["date"]) if last else None,
                    "text_preview": preview(last["text"]) if last else None,
                } if last else None,
            })
        data = {
            "chats": out,
            "limit": args.limit, "offset": args.offset,
            "query": args.query,
        }
        if not has_frontier:
            data["notes"] = {
                "unread_count": "chat.last_read_message_timestamp 列不存在，"
                                "unread_count/last_read 为 null（run check 看缺失项）。",
            }
        emit({"ok": True, "data": data})
    finally:
        conn.close()


def cmd_read(args):
    conn = open_ro()
    try:
        schema = introspect(conn)
        require_schema(schema)
        msg_cols = schema.get("message", set())
        has_date_edited = "date_edited" in msg_cols
        emoji_col = next((c for c in TAPBACK_EMOJI_COLUMNS if c in msg_cols), None)
        chat = fetch_chat_row(conn, args.chat)
        where = [f"cmj.chat_id = ?", REAL_MESSAGE_WHERE]
        params = [chat["ROWID"]]
        if args.before:
            where.append("m.date < ?")
            params.append(iso_to_apple_ns(args.before))
        if args.after:
            where.append("m.date > ?")
            params.append(iso_to_apple_ns(args.after))
        edited_sel = ", m.date_edited" if has_date_edited else ", NULL AS date_edited"
        msgs = conn.execute(
            f"SELECT m.ROWID, m.guid, m.text, m.handle_id, m.is_from_me, m.date,"
            f" m.service, m.date_delivered, m.date_read{edited_sel},"
            f" h.id AS handle_id_value, h.service AS handle_service"
            f" FROM message m"
            f" JOIN chat_message_join cmj ON cmj.message_id = m.ROWID"
            f" LEFT JOIN handle h ON h.ROWID = m.handle_id"
            f" WHERE {' AND '.join(where)}"
            f" ORDER BY m.date DESC LIMIT ? OFFSET ?",
            params + [args.limit, args.offset],
        ).fetchall()
        rows = [dict(m) for m in msgs]
        guids = [r["guid"] for r in rows]

        # Tapback aggregation: replay add (2000-2006) and remove (3000-3006)
        # events in date order per (target message, sender). Apple writes a
        # new 2000+N row when a sender changes their tapback and a 3000+N row
        # when they remove it, so the replay ends on the currently-visible set.
        emoji_sel = (f"m.{emoji_col} AS emoji_body" if emoji_col
                     else "NULL AS emoji_body")
        reaction_state = {}   # (target_guid, sender_key) -> entry dict
        reaction_order = {}   # target_guid -> [keys in first-seen order]
        for tb in conn.execute(
            f"SELECT m.associated_message_guid, m.associated_message_type,"
            f" m.is_from_me, m.handle_id, m.date, {emoji_sel} FROM message m"
            f" WHERE (m.associated_message_type BETWEEN 2000 AND 2006"
            f"    OR m.associated_message_type BETWEEN 3000 AND 3006)"
            f" ORDER BY m.date, m.ROWID"
        ).fetchall():
            match = TAPBACK_GUID_RE.match(tb["associated_message_guid"] or "")
            if not match or match.group(1) not in guids:
                continue
            target = match.group(1)
            atype = tb["associated_message_type"]
            is_remove = atype >= TAPBACK_REMOVE_BASE
            kind = (atype - TAPBACK_REMOVE_BASE) if is_remove else atype - 2000
            sender_key = "me" if tb["is_from_me"] else f"handle:{tb['handle_id']}"
            key = (target, sender_key)
            if is_remove:
                current = reaction_state.get(key)
                if current is not None and current["kind"] == kind:
                    del reaction_state[key]
                    reaction_order[target].remove(key)
                continue
            if sender_key == "me":
                sender = "me"
            else:
                hrow = conn.execute(
                    "SELECT id FROM handle WHERE ROWID = ?",
                    (tb["handle_id"],)).fetchone()
                sender = hrow["id"] if hrow else "unknown"
            entry = {
                "kind": kind,
                "type": TAPBACK_TYPES.get(atype, str(atype)),
                "from": sender,
            }
            if atype == 2006:
                entry["emoji"] = tb["emoji_body"]
            if key not in reaction_state:
                reaction_order.setdefault(target, []).append(key)
            reaction_state[key] = entry
        reactions = {
            g: [reaction_state[k] for k in reaction_order.get(g, []) if k in reaction_state]
            for g in guids
        }

        attachments = {g: [] for g in guids}
        guid_by_rowid = {r["ROWID"]: r["guid"] for r in rows}
        placeholders = ",".join("?" * len(rows)) if rows else None
        if placeholders:
            for att in conn.execute(
                f"SELECT maj.message_id, a.ROWID, a.guid, a.filename, a.mime_type,"
                f" a.total_bytes, a.transfer_state, a.transfer_name, a.is_outgoing, a.uti"
                f" FROM message_attachment_join maj JOIN attachment a"
                f" ON a.ROWID = maj.attachment_id"
                f" WHERE maj.message_id IN ({placeholders})", list(guid_by_rowid)
            ).fetchall():
                msg_guid = guid_by_rowid[att["message_id"]]
                attachments[msg_guid].append(attachment_json(att))

        out_msgs = []
        for r in rows:
            sender = "me" if r["is_from_me"] else (
                r["handle_id_value"] or "unknown")
            entry = {
                "rowid": r["ROWID"],
                "guid": r["guid"],
                "text": r["text"],
                "sender": sender,
                "is_from_me": bool(r["is_from_me"]),
                "date": apple_ns_to_iso(r["date"]),
                "service": r["service"] or chat["service_name"],
                "date_delivered": apple_ns_to_iso(r["date_delivered"]),
                "date_read": apple_ns_to_iso(r["date_read"]),
                "reactions": reactions.get(r["guid"], []),
                "attachments": attachments.get(r["guid"], []),
            }
            if has_date_edited:
                entry["date_edited"] = apple_ns_to_iso(r["date_edited"])
            out_msgs.append(entry)
        reaction_note = (
            "[近似] tapback 按 associated_message_type 映射：2000-2005 = "
            "love/like/dislike/laugh/emphasize/question；2006 = custom_emoji"
            + ("（emoji 取自 " + emoji_col + " 列）" if emoji_col
               else "（emoji 列缺失，emoji 字段为 null）")
            + "；3000-3006 = 对应 tapback 的移除事件，按时间重放后只留当前存续。"
            "关联经 associated_message_guid 的 bp:/p:N/ 前缀。"
        )
        emit({"ok": True, "data": {
            "chat": {
                "rowid": chat["ROWID"], "guid": chat["guid"],
                "name": chat_label(chat),
                "service_name": chat["service_name"],
            },
            "messages": out_msgs,
            "count": len(out_msgs),
            "limit": args.limit, "offset": args.offset,
            "before": args.before, "after": args.after,
            "notes": {
                "reactions": reaction_note,
                "dates": "本地时区 ISO-8601（Apple 2001 epoch 纳秒换算）。",
                "date_edited": ("非空 = 该消息发送后被编辑过（原地覆盖 text，"
                                "历史版本不可直读）" if has_date_edited
                               else "message.date_edited 列缺失，字段省略"),
            },
        }})
    finally:
        conn.close()


def attachment_json(att):
    return {
        "rowid": att["ROWID"],
        "guid": att["guid"],
        "filename_raw": att["filename"],
        "path": resolve_attachment_path(att["filename"]),
        "transfer_name": att["transfer_name"],
        "mime_type": att["mime_type"],
        "uti": att["uti"],
        "total_bytes": att["total_bytes"],
        "transfer_state": att["transfer_state"],
        "transfer_state_label": transfer_state_label(att["transfer_state"]),
        "is_outgoing": bool(att["is_outgoing"]),
    }


def cmd_search(args):
    conn = open_ro()
    try:
        require_schema(introspect(conn))
        where = [REAL_MESSAGE_WHERE, "m.text IS NOT NULL"]
        params = []
        fts_table, _ = detect_fts(conn)
        engine = "like"
        if fts_table and not args.force_like:
            where.append(
                f"m.ROWID IN (SELECT rowid FROM \"{fts_table}\""
                f" WHERE \"{fts_table}\" MATCH ?)")
            params.append(args.text)
            engine = f"fts:{fts_table}"
        else:
            where.append("m.text LIKE ? ESCAPE '\\'")
            params.append(f"%{like_escape(args.text)}%")
        chat = None
        if args.chat:
            chat = fetch_chat_row(conn, args.chat)
            where.append(
                "EXISTS (SELECT 1 FROM chat_message_join cmj2"
                " WHERE cmj2.message_id = m.ROWID AND cmj2.chat_id = ?)")
            params.append(chat["ROWID"])
        msgs = conn.execute(
            "SELECT m.ROWID, m.guid, m.text, m.date, m.is_from_me, m.service,"
            " h.id AS handle_id_value"
            " FROM message m LEFT JOIN handle h ON h.ROWID = m.handle_id"
            f" WHERE {' AND '.join(where)}"
            " ORDER BY m.date DESC LIMIT ? OFFSET ?",
            params + [args.limit, args.offset],
        ).fetchall()
        results = []
        for m in msgs:
            chats = conn.execute(
                "SELECT c.ROWID, c.guid, c.display_name, c.chat_identifier"
                " FROM chat_message_join cmj JOIN chat c ON c.ROWID = cmj.chat_id"
                " WHERE cmj.message_id = ?", (m["ROWID"],)
            ).fetchall()
            results.append({
                "rowid": m["ROWID"],
                "guid": m["guid"],
                "date": apple_ns_to_iso(m["date"]),
                "is_from_me": bool(m["is_from_me"]),
                "sender": "me" if m["is_from_me"] else (m["handle_id_value"] or "unknown"),
                "service": m["service"],
                "chat_guids": [c["guid"] for c in chats],
                "chat_names": [chat_label(c) for c in chats],
                "snippet": snippet(m["text"], args.text),
            })
        emit({"ok": True, "data": {
            "engine": engine,
            "query": args.text,
            "results": results,
            "count": len(results),
            "limit": args.limit, "offset": args.offset,
        }})
    finally:
        conn.close()


def cmd_stats(args):
    conn = open_ro()
    try:
        require_schema(introspect(conn))
        # Calendar-aligned window: local midnight N-1 days back through today,
        # so by_day buckets and by_chat totals cover exactly the same span.
        today = datetime.now().date()
        window_start = datetime.combine(
            today - timedelta(days=max(args.days - 1, 0)), datetime.min.time())
        cutoff_ns = int((window_start.timestamp() - APPLE_EPOCH_OFFSET)
                        * NS_PER_SEC)
        where = [REAL_MESSAGE_WHERE, "m.date >= ?"]
        params = [cutoff_ns]
        chat = None
        if args.chat:
            chat = fetch_chat_row(conn, args.chat)
            where.append("EXISTS (SELECT 1 FROM chat_message_join cmj"
                         " WHERE cmj.message_id = m.ROWID AND cmj.chat_id = ?)")
            params.append(chat["ROWID"])
        rows = conn.execute(
            f"SELECT date(m.date/{NS_PER_SEC} + {APPLE_EPOCH_OFFSET}, 'unixepoch',"
            f" 'localtime') AS day,"
            f" SUM(CASE WHEN m.is_from_me THEN 1 ELSE 0 END) AS sent,"
            f" SUM(CASE WHEN m.is_from_me THEN 0 ELSE 1 END) AS received"
            f" FROM message m WHERE {' AND '.join(where)} GROUP BY day",
            params,
        ).fetchall()
        by_day_map = {r["day"]: {"sent": r["sent"], "received": r["received"]}
                      for r in rows}
        by_day = []
        for i in range(args.days - 1, -1, -1):
            day = (today - timedelta(days=i)).isoformat()
            entry = by_day_map.get(day, {"sent": 0, "received": 0})
            by_day.append({"date": day, **entry})

        chat_rows = conn.execute(
            f"SELECT c.ROWID, c.guid, c.display_name, c.chat_identifier,"
            f" SUM(CASE WHEN m.is_from_me THEN 1 ELSE 0 END) AS sent,"
            f" SUM(CASE WHEN m.is_from_me THEN 0 ELSE 1 END) AS received"
            f" FROM message m"
            f" JOIN chat_message_join cmj ON cmj.message_id = m.ROWID"
            f" JOIN chat c ON c.ROWID = cmj.chat_id"
            f" WHERE {' AND '.join(where)}"
            f" GROUP BY c.ROWID ORDER BY (sent + received) DESC LIMIT 20",
            params,
        ).fetchall()
        emit({"ok": True, "data": {
            "days": args.days,
            "chat": {"rowid": chat["ROWID"], "guid": chat["guid"],
                     "name": chat_label(chat)} if chat else None,
            "totals": {
                "sent": sum(d["sent"] for d in by_day),
                "received": sum(d["received"] for d in by_day),
            },
            "by_day": by_day,
            "by_chat": [
                {"guid": r["guid"], "name": chat_label(r),
                 "sent": r["sent"], "received": r["received"]}
                for r in chat_rows
            ],
            "by_chat_limit": 20,
        }})
    finally:
        conn.close()


def cmd_attachments(args):
    conn = open_ro()
    try:
        require_schema(introspect(conn))
        chat = fetch_chat_row(conn, args.chat)
        rows = conn.execute(
            "SELECT m.ROWID AS message_rowid, m.guid AS message_guid, m.date,"
            " a.ROWID, a.guid, a.filename, a.mime_type, a.total_bytes,"
            " a.transfer_state, a.transfer_name, a.is_outgoing, a.uti"
            " FROM message m"
            " JOIN chat_message_join cmj ON cmj.message_id = m.ROWID"
            " JOIN message_attachment_join maj ON maj.message_id = m.ROWID"
            " JOIN attachment a ON a.ROWID = maj.attachment_id"
            " WHERE cmj.chat_id = ?"
            " ORDER BY m.date DESC LIMIT ? OFFSET ?",
            (chat["ROWID"], args.limit, args.offset),
        ).fetchall()
        emit({"ok": True, "data": {
            "chat": {"rowid": chat["ROWID"], "guid": chat["guid"],
                     "name": chat_label(chat)},
            "attachments": [
                {**attachment_json(r),
                 "message_rowid": r["message_rowid"],
                 "message_guid": r["message_guid"],
                 "message_date": apple_ns_to_iso(r["date"])}
                for r in rows
            ],
            "count": len(rows),
            "notes": {
                "paths": "path 已将 attachment.filename 的 ~ 前缀展开为绝对路径；"
                         "transfer_state=0 视为已完整传输（近似）。",
                "read_image": "图片附件可直接用 Read 工具按 path 读取，无需 GUI。",
            },
        }})
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI plumbing
# ---------------------------------------------------------------------------

def emit(payload):
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def run_and_catch(fn, args):
    try:
        fn(args)
    except CliError as exc:
        err = {"ok": False, "error": {"code": exc.code, "message": exc.message}}
        if exc.hint:
            err["error"]["hint"] = exc.hint
        print(json.dumps(err, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    except sqlite3.DatabaseError as exc:
        msg = str(exc)
        code = ("query_timeout"
                if "interrupted" in msg.lower() or "timeout" in msg.lower()
                else "db_error")
        print(json.dumps({"ok": False, "error": {"code": code, "message": msg}},
                         ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="messages_db.py",
        description="只读访问 ~/Library/Messages/chat.db（stdlib-only，输出 JSON）。")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="探测 DB 可读性与 schema 要点")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("chats", help="列出会话（稳定 chat.guid、unread_count、send_allowed）")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--query", help="按名称/参与者过滤（包含匹配）")
    p.set_defaults(fn=cmd_chats)

    p = sub.add_parser("read", help="读取某会话消息（默认最新在前）")
    p.add_argument("--chat", required=True,
                   help="chat.guid / chat ROWID / 显示名（精确，重名报错列候选）")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--before", help="ISO 日期/时间 或 -7d 等相对偏移")
    p.add_argument("--after", help="ISO 日期/时间 或 -7d 等相对偏移")
    p.set_defaults(fn=cmd_read)

    p = sub.add_parser("search", help="全库文本搜索")
    p.add_argument("--text", required=True)
    p.add_argument("--chat", help="可选：限定会话（guid/ROWID/显示名）")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--force-like", action="store_true",
                   help="跳过 FTS 探测，强制 LIKE 降级路径")
    p.set_defaults(fn=cmd_search)

    p = sub.add_parser("stats", help="活动统计（按天/按会话，分发送/接收）")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--chat", help="可选：限定会话")
    p.set_defaults(fn=cmd_stats)

    p = sub.add_parser("attachments", help="列出会话附件元数据与绝对路径")
    p.add_argument("--chat", required=True)
    p.add_argument("--limit", type=int, default=DEFAULT_ATTACHMENTS_LIMIT)
    p.add_argument("--offset", type=int, default=0)
    p.set_defaults(fn=cmd_attachments)

    p = sub.add_parser(
        "allowlist",
        help="管理发送放行表（纯 JSON 文件操作，不碰 chat.db）")
    asub = p.add_subparsers(dest="allowlist_command", required=True)
    ap = asub.add_parser("list", help="列出放行条目")
    ap.set_defaults(fn=cmd_allowlist)
    ap = asub.add_parser(
        "add", help="记录会话放行（幂等；仅显式参数更新名称/授权范围）")
    ap.add_argument("--chat", required=True, help="chat.guid")
    ap.add_argument("--display-name", default=None,
                    help="可选显示名（便于人读）")
    ap.add_argument("--scope", default=None,
                    help="用户明确授予的持续发送范围；省略则不新增/扩大范围")
    ap.set_defaults(fn=cmd_allowlist)
    ap = asub.add_parser("remove", help="撤销一个会话的放行")
    ap.add_argument("--chat", required=True, help="chat.guid")
    ap.set_defaults(fn=cmd_allowlist)

    return parser


RELATIVE_TIME_RE = re.compile(r"-\d+[dhmw]$", re.IGNORECASE)
FLAGS_TAKING_RELATIVE_TIME = ("--before", "--after")


def normalize_argv(argv):
    """argparse eats `-2d` as an unknown option; glue it to its flag so both
    `--after -2d` and `--after=-2d` work."""
    out = []
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok in FLAGS_TAKING_RELATIVE_TIME and i + 1 < len(argv) \
                and RELATIVE_TIME_RE.fullmatch(argv[i + 1]):
            out.append(f"{tok}={argv[i + 1]}")
            i += 2
        else:
            out.append(tok)
            i += 1
    return out


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    args = build_parser().parse_args(normalize_argv(list(argv)))
    return run_and_catch(args.fn, args)


if __name__ == "__main__":
    sys.exit(main())
