"""Read approved comments from the comment mailbox and write them as JSON.

Runs in the deploy workflow before `astro build`. The mailbox is the only store:
an email in the approval folder is a published comment, moving it out unpublishes it.
Logs contain counts only, because workflow logs of a public repository are public.
"""

from __future__ import annotations

import email
import email.policy
import hashlib
import imaplib
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from email.message import EmailMessage
from email.utils import parseaddr, parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
POSTS_DIR = ROOT / "src" / "content" / "blog"
OUTPUT = ROOT / "src" / "data" / "comments.json"

SUBJECT_TAG = "[Blog-Kommentar]"
SENDER_DOMAIN = "formdall.de"
MAX_NAME = 80
MAX_MESSAGE = 3000
BERLIN = ZoneInfo("Europe/Berlin")

FOOTER = re.compile(
    r"^Gesendet über Formdall am (\d{2})\.(\d{2})\.(\d{4}) (\d{2}):(\d{2}) Uhr\.?\s*$", re.MULTILINE
)


@dataclass(frozen=True)
class Comment:
    id: str
    post: str
    name: str
    message: str
    date: str


class Rejected(Exception):
    """An email that is not a valid comment. The reason is a short code, safe to log."""


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def known_posts(posts_dir: Path = POSTS_DIR) -> set[str]:
    return {p.stem for p in posts_dir.glob("*.md*") if p.suffix in {".md", ".mdx"}}


def _value_after(lines: list[str], start: int, label: str) -> tuple[str, int]:
    """Return the first non-empty line after the line `label`, searching from `start`."""
    for i in range(start, len(lines)):
        if lines[i].strip().lower() == label:
            for j in range(i + 1, len(lines)):
                if lines[j].strip():
                    return lines[j].strip(), j + 1
            break
    raise Rejected(f"missing_{label}")


def _clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(ch for ch in text if ch in "\n\t" or ch.isprintable())
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _sent_at(body: str, msg: EmailMessage) -> str:
    footers = list(FOOTER.finditer(body))
    if footers:
        d, m, y, hh, mm = map(int, footers[-1].groups())
        return datetime(y, m, d, hh, mm, tzinfo=BERLIN).isoformat()
    if msg["Date"]:
        return parsedate_to_datetime(msg["Date"]).astimezone(BERLIN).isoformat(timespec="minutes")
    raise Rejected("missing_date")


def parse_comment(raw: bytes, posts: set[str]) -> Comment:
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    assert isinstance(msg, EmailMessage)

    domain = parseaddr(str(msg.get("From", "")))[1].lower().rpartition("@")[2]
    if domain != SENDER_DOMAIN and not domain.endswith("." + SENDER_DOMAIN):
        raise Rejected("sender")
    if SUBJECT_TAG not in str(msg.get("Subject", "")):
        raise Rejected("subject")

    part = msg.get_body(preferencelist=("plain",))
    if part is None:
        raise Rejected("no_text")
    body = _clean(part.get_content())

    # The message runs until the last Formdall footer, so it may contain any text
    footers = list(FOOTER.finditer(body))
    content = body[: footers[-1].start()] if footers else body
    lines = content.split("\n")

    post, pos = _value_after(lines, 0, "post")
    name, pos = _value_after(lines, pos, "name")
    for i in range(pos, len(lines)):
        if lines[i].strip().lower() == "message":
            message = _clean("\n".join(lines[i + 1 :]))
            break
    else:
        raise Rejected("missing_message")

    if post not in posts:
        raise Rejected("unknown_post")
    if not name or len(name) > MAX_NAME:
        raise Rejected("name_length")
    if not message or len(message) > MAX_MESSAGE:
        raise Rejected("message_length")

    key = str(msg.get("Message-ID", "")) or hashlib.sha256(raw).hexdigest()
    return Comment(
        id=hashlib.sha256(key.encode()).hexdigest()[:12],
        post=post,
        name=name,
        message=message,
        date=_sent_at(body, msg),
    )


def collect(raw_messages: list[bytes], posts: set[str]) -> tuple[dict[str, list[dict]], dict]:
    """Group valid comments by post, oldest first. Returns the data and counts per reason."""
    stats: dict[str, int] = {}
    seen: set[str] = set()
    grouped: dict[str, list[dict]] = {}
    for raw in raw_messages:
        try:
            comment = parse_comment(raw, posts)
        except Rejected as err:
            stats[str(err)] = stats.get(str(err), 0) + 1
            continue
        except Exception:  # noqa: BLE001 - one broken email must not stop the others
            stats["unreadable"] = stats.get("unreadable", 0) + 1
            continue
        if comment.id in seen:
            stats["duplicate"] = stats.get("duplicate", 0) + 1
            continue
        seen.add(comment.id)
        grouped.setdefault(comment.post, []).append(asdict(comment))
        stats["published"] = stats.get("published", 0) + 1
    for items in grouped.values():
        items.sort(key=lambda c: c["date"])
    return dict(sorted(grouped.items())), stats


# ---------------------------------------------------------------------------
# Mailbox
# ---------------------------------------------------------------------------


def fetch_folder(box: imaplib.IMAP4, folder: str) -> list[bytes]:
    status, _ = box.select(f'"{folder}"', readonly=True)
    if status != "OK":
        raise RuntimeError(f"folder not found: {folder}")
    status, data = box.uid("search", None, "ALL")
    if status != "OK":
        raise RuntimeError("search failed")
    messages = []
    for uid in data[0].split():
        status, parts = box.uid("fetch", uid, "(BODY.PEEK[])")
        if status != "OK":
            raise RuntimeError("fetch failed")
        messages += [p[1] for p in parts if isinstance(p, tuple)]
    return messages


def main() -> int:
    env = os.environ
    user, password = env.get("IMAP_USER", ""), env.get("IMAP_PASSWORD", "")
    if not user or not password:
        print("Mailbox credentials missing", file=sys.stderr)
        return 1
    folders = [env.get("COMMENTS_FOLDER") or "Freigegeben"]
    # Approval is on unless explicitly switched off
    if env.get("COMMENTS_REQUIRE_APPROVAL", "").strip().lower() == "false":
        folders.append("INBOX")

    step = "connect"
    try:
        box = imaplib.IMAP4_SSL(env.get("IMAP_HOST") or "imap.gmx.net", 993, timeout=60)
        step = "login"
        box.login(user, password)
        raw = []
        for folder in folders:
            step = f"read {folder}"
            raw += fetch_folder(box, folder)
        step = "logout"
        box.logout()
    except (OSError, imaplib.IMAP4.error, RuntimeError) as err:
        # Fail the build: publishing without comments would look like a deletion.
        # The server reply names the cause and holds no comment content.
        print(
            f"Mailbox error during {step}: {type(err).__name__}: {str(err)[:200]}", file=sys.stderr
        )
        return 1

    data, stats = collect(raw, known_posts())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Approval:", "off" if "INBOX" in folders else "on")
    print("Emails read:", len(raw), "|", ", ".join(f"{k}: {v}" for k, v in sorted(stats.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
