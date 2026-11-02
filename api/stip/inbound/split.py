"""Turn an email body into (request, notes, form, due, deliver_to), and tell requests apart from
replies to our own emails ("thanks", "cancel", "remove")."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .base import ParsedInbound

_FORWARD = re.compile(
    r"^(?:-{2,}\s*Forwarded message\s*-{2,}|Begin forwarded message:?|-{2,}\s*Original Message\s*-{2,}|"
    r"_{5,}\s*$|From:\s.+\n(?:Sent|Date):\s)",
    re.I | re.M,
)
_NOTES_LABEL = re.compile(r"^\s*(?:my\s+)?notes\s*:?\s*$|^\s*(?:my\s+)?notes\s*:", re.I | re.M)
_FORM_LINE = re.compile(r"^Form:\s*(UAD 3\.6|UAD 2\.6|Not sure)\s*$", re.I | re.M)
_DUE_LINE = re.compile(r"^Due back to client:\s*(.+)$", re.I | re.M)
_TO_LINE = re.compile(r"^Send the draft to:\s*(\S+@\S+)\s*$", re.I | re.M)
_SITE_REQ = re.compile(r"^REVISION REQUEST, AS RECEIVED\s*$", re.M)
_SITE_NOTES = re.compile(r"^MY NOTES\s*$", re.M)
_REF = re.compile(r"\bST-\d{4,}\b")


@dataclass
class SplitBody:
    request: str
    notes: str
    form: str = "Not sure"
    due: str = ""
    deliver_to: str = ""


def _form(value: str) -> str:
    v = value.strip().lower()
    return {"uad 3.6": "UAD 3.6", "uad 2.6": "UAD 2.6"}.get(v, "Not sure")


def split_body(text: str, subject: str = "") -> SplitBody:
    text = (text or "").replace("\r\n", "\n").strip()

    # 1. The site's composed email (web/lib/intake.ts compose()).
    if _SITE_REQ.search(text) and _SITE_NOTES.search(text):
        head, rest = _SITE_REQ.split(text, maxsplit=1)
        req, notes = _SITE_NOTES.split(rest, maxsplit=1)
        notes = notes.strip()
        fm, dm, tm = _FORM_LINE.search(head), _DUE_LINE.search(head), _TO_LINE.search(head)
        return SplitBody(
            request=req.strip(),
            notes="" if notes == "(none)" else notes,
            form=_form(fm.group(1)) if fm else "Not sure",
            due=dm.group(1).strip() if dm else "",
            deliver_to=tm.group(1).strip().lower() if tm else "",
        )

    subject_line = ""
    clean_subject = re.sub(r"^\s*((fwd?|fw|re)\s*:\s*)+", "", subject or "", flags=re.I).strip()
    if clean_subject:
        subject_line = f"Email subject: {clean_subject}\n\n"

    # 2. A forward: what the appraiser wrote above the forwarded message is the notes.
    m = _FORWARD.search(text)
    if m and m.start() > 0:
        notes = text[: m.start()].strip()
        request = text[m.start() :].strip()
        return SplitBody(request=subject_line + request, notes=_strip_notes_label(notes))
    if m:
        return SplitBody(request=subject_line + text, notes="")

    # 3. A "Notes:" section after the request.
    n = _NOTES_LABEL.search(text)
    if n and n.start() > 0:
        return SplitBody(request=subject_line + text[: n.start()].strip(), notes=text[n.end() :].strip())

    return SplitBody(request=subject_line + text, notes="")


def _strip_notes_label(notes: str) -> str:
    return re.sub(r"^\s*(?:my\s+)?notes\s*:?\s*", "", notes, flags=re.I).strip()


def classify(msg: ParsedInbound, our_message_ids: set[str]) -> str:
    """request | feedback | cancel | remove"""
    reply_text = (msg.stripped_reply or msg.text_body or "").strip()
    first = reply_text.splitlines()[0].strip().lower() if reply_text else ""
    short = len(reply_text) < 300
    if short and re.fullmatch(r"(please\s+)?cancel[.!]?(\s+(my\s+)?(membership|subscription))?[.!]?", first):
        return "cancel"
    if short and re.fullmatch(r"(please\s+)?(remove|unsubscribe|stop)( me)?[.!]?", first):
        return "remove"
    ids = {i.strip("<> ") for i in re.split(r"\s+", msg.in_reply_to) if i.strip()}
    if ids & {i.strip("<> ") for i in our_message_ids}:
        return "feedback"
    if re.match(r"^\s*(re|aw)\s*:", msg.subject or "", re.I) and (
        "your draft reply" in (msg.subject or "").lower() or _REF.search(msg.subject or "")
    ):
        return "feedback"
    return "request"


def first_name_from(name: str) -> str:
    name = (name or "").strip().strip('"')
    if "," in name:  # "Smith, Dana"
        parts = [p.strip() for p in name.split(",")]
        name = parts[1] if len(parts) > 1 and parts[1] else parts[0]
    word = name.split()[0] if name.split() else ""
    return word if word.isalpha() else ""


# ---------------------------------------------------------------- not a request (2 Nov 2026)
# Every email to drafts@ used to become a free-draft request. The first three "requests" after launch (ST-1006,
# ST-1007, ST-1008) were cold pitches (app development, search-engine "registration"): each created an account,
# got "Got it" and "delayed" emails, burned three model calls, then sat in `failed` while the stats counted them
# as free drafts nobody received. A real revision request always names its trade (appraisal, comparables, the
# lender's conditions, UAD, ...). Mail with none of that vocabulary is not drafted, gets no auto-reply (replying
# to a cold pitch confirms the address and spends the domain's reputation) and is logged for the agency.
_TRADE = re.compile(
    r"\b(?:apprais\w*|stips?|revision\w*|underwrit\w*|lenders?|amcs?|comparables?|comps?|uad|urar|gla|"
    r"adjust(?:ment|ed|ing)\w*|reconsideration|rov|uspap|1004\w*|1073|1025|2055|conditions?|subject property|"
    r"market value|sales? comparison|reviewer|free draft|draft reply)\b",
    re.I,
)
_HOSTNAME = re.compile(r"\b[\w.-]+\.(?:com|net|org|io|co|us|pro|info|biz)\b", re.I)


def looks_like_request(subject: str, body: str) -> bool:
    """True if the email mentions anything an appraiser's revision request would. Domain names are ignored, so
    "stiphq.com" in a pitch does not count as the word "stip"."""
    text = _HOSTNAME.sub(" ", f"{subject or ''}\n{body or ''}")
    return bool(_TRADE.search(text))
