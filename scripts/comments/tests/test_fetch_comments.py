import json
from pathlib import Path
from typing import ClassVar

import pytest

import fetch_comments
from fetch_comments import Rejected, collect, parse_comment

FIXTURE = (Path(__file__).parent / "fixtures" / "comment.eml").read_bytes()
POSTS = {"der-zauber-unerwarteten-feedbacks", "anderer-beitrag"}


def variant(**changes: bytes) -> bytes:
    raw = FIXTURE
    for old, new in changes.values():
        assert old in raw, old
        raw = raw.replace(old, new)
    return raw


def test_parses_formdall_notification():
    c = parse_comment(FIXTURE, POSTS)
    assert c.post == "der-zauber-unerwarteten-feedbacks"
    assert c.name == "Testperson"
    assert c.message == "Testkommentar zur Einrichtung. Bitte ignorieren."
    assert c.date == "2026-12-17T22:55:00+01:00"
    assert len(c.id) == 12


def test_keeps_paragraphs_and_footer_lookalike_in_message():
    raw = variant(
        m=(
            b"Testkommentar zur Einrichtung. Bitte ignorieren.",
            "Erster Absatz.\n\n\n\nZweiter Absatz.\nname\nGesendet über Formdall am 1.1.2026".encode(),
        )
    )
    assert parse_comment(raw, POSTS).message == (
        "Erster Absatz.\n\nZweiter Absatz.\nname\nGesendet über Formdall am 1.1.2026"
    )


def test_accepts_formdall_subdomain_sender():
    raw = variant(f=(b"noreply@formdall.de", b"noreply@mail.formdall.de"))
    assert parse_comment(raw, POSTS).name == "Testperson"


def test_html_in_message_stays_plain_text():
    raw = variant(m=(b"Bitte ignorieren.", b"<script>alert(1)</script>"))
    assert "<script>alert(1)</script>" in parse_comment(raw, POSTS).message


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ((b"noreply@formdall.de", b"noreply@formdall.de.evil.example"), "sender"),
        ((b"noreply@formdall.de", b"noreply@notformdall.de"), "sender"),
        ((b"Subject: [Blog-Kommentar]", b"Subject: Gewinnspiel"), "subject"),
        ((b"\nder-zauber-unerwarteten-feedbacks\n", b"\nunbekannt\n"), "unknown_post"),
        ((b"\npost\n", b"\nbeitrag\n"), "missing_post"),
        ((b"\nmessage\n", b"\nnachricht\n"), "missing_message"),
        ((b"\nTestperson\n", b"\n" + b"x" * 81 + b"\n"), "name_length"),
        ((b"Testkommentar zur Einrichtung. Bitte ignorieren.", b"x" * 3001), "message_length"),
    ],
)
def test_rejects_invalid_emails(change, reason):
    with pytest.raises(Rejected, match=reason):
        parse_comment(variant(c=change), POSTS)


def test_collect_groups_sorts_and_counts():
    later = variant(
        id=(b"test-1@", b"test-2@"),
        d=(b"am 17.12.2026 22:55", b"am 18.12.2026 08:00"),
        n=(b"\nTestperson\n", b"\nZweite Person\n"),
    )
    spam = b"From: someone@example.com\nSubject: Hallo\n\nKaufen!"
    data, stats = collect([later, FIXTURE, FIXTURE, spam, b"\xff\xfe"], POSTS)
    names = [c["name"] for c in data["der-zauber-unerwarteten-feedbacks"]]
    assert names == ["Testperson", "Zweite Person"]
    assert stats == {"published": 2, "duplicate": 1, "sender": 2}


def test_collect_empty_mailbox():
    assert collect([], POSTS) == ({}, {})


# ---------------------------------------------------------------------------
# main(): mailbox access, mocked
# ---------------------------------------------------------------------------


class FakeImap:
    folders: ClassVar[dict[str, list[bytes]]] = {
        "Freigegeben": [FIXTURE],
        "INBOX": [b"From: spam@example.com\n\nKaufen!"],
    }
    fail_login = False

    def __init__(self, *args, **kwargs):
        self.current = None

    def login(self, user, password):
        if self.fail_login:
            raise fetch_comments.imaplib.IMAP4.error("login failed")

    def select(self, folder, readonly=True):
        self.current = folder.strip('"')
        return ("OK" if self.current in self.folders else "NO"), None

    def uid(self, command, *args):
        items = self.folders[self.current]
        if command == "search":
            return "OK", [" ".join(str(i + 1) for i in range(len(items))).encode()]
        return "OK", [(b"1 (BODY[] {1}", items[int(args[0]) - 1]), b")"]

    def logout(self):
        pass


@pytest.fixture
def mailbox(monkeypatch, tmp_path):
    out = tmp_path / "comments.json"
    monkeypatch.setattr(fetch_comments, "OUTPUT", out)
    monkeypatch.setattr(fetch_comments.imaplib, "IMAP4_SSL", FakeImap)
    monkeypatch.setattr(fetch_comments, "known_posts", lambda: POSTS)
    monkeypatch.setenv("IMAP_USER", "user")
    monkeypatch.setenv("IMAP_PASSWORD", "secret")
    monkeypatch.delenv("COMMENTS_REQUIRE_APPROVAL", raising=False)
    FakeImap.fail_login = False
    return out


@pytest.mark.parametrize(
    ("approval", "folders"), [("", 1), ("false", 2), ("FALSE", 2), ("nein", 1)]
)
def test_main_reads_approval_folder_and_inbox_only_when_switched_off(
    mailbox, monkeypatch, capsys, approval, folders
):
    monkeypatch.setenv("COMMENTS_REQUIRE_APPROVAL", approval)
    assert fetch_comments.main() == 0
    data = json.loads(mailbox.read_text(encoding="utf-8"))
    assert [c["name"] for c in data["der-zauber-unerwarteten-feedbacks"]] == ["Testperson"]
    out = capsys.readouterr().out
    assert f"Emails read: {folders}" in out
    assert "Testperson" not in out and "secret" not in out


def test_main_fails_without_touching_output_when_mailbox_fails(mailbox, capsys):
    FakeImap.fail_login = True
    assert fetch_comments.main() == 1
    assert not mailbox.exists()
    err = capsys.readouterr().err
    assert "during login" in err
    assert "login failed" in err
    assert "secret" not in err


def test_main_fails_without_credentials(mailbox, monkeypatch):
    monkeypatch.delenv("IMAP_PASSWORD")
    assert fetch_comments.main() == 1
    assert not mailbox.exists()
