"""Fill the kit's HTML email templates (web/emails/) for real messages.

draft-ready.html: repeats the ITEM ROW block per item, fills the opening/closing rows and the
copy-ready block, and drops the FREE DRAFT ONLY block for members. welcome.html: placeholders, plus
the member's own forwarding address in "How to send a request". notice.html: short notices.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from ..config import get_settings

FLAG_RE = re.compile(r"\[(?:APPRAISER|INDEPENDENCE CONCERN):[^\]]*\]")
FLAG_STYLE = "font-family:'Courier New',Courier,monospace;font-weight:bold;color:#1B3B8C;"


@lru_cache
def _load(name: str) -> str:
    text = (Path(get_settings().email_templates_dir) / name).read_text(encoding="utf-8")
    # Drop the documentation comment between the doctype and <html>.
    return re.sub(r"^(<!doctype html>)\s*<!--.*?-->\s*", r"\1\n", text, count=1, flags=re.S | re.I)


def _esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def _flags_html(escaped: str) -> str:
    return re.sub(
        r"\[(?:APPRAISER|INDEPENDENCE CONCERN):[^\]]*\]",
        lambda m: f'<strong class="t-entry" style="{FLAG_STYLE}">{m.group(0)}</strong>',
        escaped,
    )


def count_flags(draft: dict) -> int:
    n = len(FLAG_RE.findall(draft.get("opening") or "")) + len(FLAG_RE.findall(draft.get("closing") or ""))
    for it in draft.get("items") or []:
        n += len(FLAG_RE.findall(it.get("response") or ""))
    return n


def _paragraphs(text: str) -> list[list[str]]:
    """Paragraphs separated by blank lines; each paragraph is its list of lines."""
    paras = [p for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]
    return [p.splitlines() for p in paras]


QUOTE_TABLE = (
    '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;margin:0 0 12px 0;">\n'
    "<tr>\n"
    '<td class="t-ink b-rule2" style="padding:2px 0 2px 14px;border-left:3px solid #C6C6C0;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:23px;color:#111111;">{body}</td>\n'
    "</tr>\n"
    "</table>"
)


def item_html(title: str, response: str) -> str:
    out: list[str] = []
    paras = _paragraphs(response)
    for i, lines in enumerate(paras):
        if all(l.lstrip().startswith(">") for l in lines):
            body = "<br>".join(_flags_html(_esc(l.lstrip()[1:].strip())) for l in lines)
            out.append(QUOTE_TABLE.format(body=body))
            continue
        body = "<br>".join(_flags_html(_esc(l)) for l in lines)
        if i == 0 and title:
            body = f"<strong>{_esc(title.rstrip('.'))}.</strong> {body}"
        out.append(f'<p style="margin:0 0 12px 0;">{body}</p>')
    if out and out[-1].startswith("<p "):
        out[-1] = out[-1].replace('style="margin:0 0 12px 0;"', 'style="margin:0;"', 1)
    if not out and title:
        out.append(f'<p style="margin:0;"><strong>{_esc(title)}</strong></p>')
    return "\n".join(out)


def plain_text(draft: dict) -> str:
    parts = []
    if draft.get("opening"):
        parts.append(draft["opening"])
    for it in draft.get("items") or []:
        head = f"{it.get('no')}. {it.get('title', '').rstrip('.')}." if it.get("title") else f"{it.get('no')}."
        body = "\n".join(l.lstrip()[1:].strip() if l.lstrip().startswith(">") else l for l in it["response"].splitlines())
        parts.append(f"{head} {body}".strip())
    if draft.get("closing"):
        parts.append(draft["closing"])
    return "\n\n".join(parts)


def _copy_ready_html(draft: dict) -> str:
    text = plain_text(draft)
    escaped = _esc(text).replace("\n", "<br>")
    return re.sub(
        r"\[(?:APPRAISER|INDEPENDENCE CONCERN):[^\]]*\]",
        lambda m: f'<strong class="t-entry" style="font-weight:bold;color:#1B3B8C;">{m.group(0)}</strong>',
        escaped,
    )


def _block(t: str, name: str, until: str | None = None) -> tuple[int, int]:
    start = t.index(f"<!-- {name}")
    if until:  # blocks without a closing marker run to the next section
        return start, t.index(f"<!-- {until}", start)
    end = t.index(f"<!-- /{name} -->", start) + len(f"<!-- /{name} -->")
    return start, end


def _set_second_td(row: str, inner: str) -> str:
    """Replace the content of the second <td> in a row (the response cell)."""
    tds = [m.start() for m in re.finditer(r"<td\b", row)]
    second = tds[1]
    open_end = row.index(">", second) + 1
    close = row.rindex("</td>")
    return row[:open_end] + inner + row[close:]


def _set_first_td(row: str, inner: str) -> str:
    first = row.index("<td")
    open_end = row.index(">", first) + 1
    close = row.index("</td>", open_end)
    return row[:open_end] + inner + row[close:]


@dataclass
class Rendered:
    subject: str
    html: str
    text: str


def footer_line() -> str:
    """'Stip, <address>, <reply email>'; without an address (transactional mail needs none) just Stip and the email."""
    s = get_settings()
    return ", ".join(p for p in ("Stip", s.business_address.strip(), s.reply_email) if p)


def _common(t: str, extra: dict[str, str]) -> str:
    s = get_settings()
    if not s.business_address.strip():
        t = t.replace("{{BUSINESS_ADDRESS}} &middot; ", "")
    values = {
        "FOUNDER_NAME": s.founder_name,
        "BUSINESS_ADDRESS": s.business_address,
        "REPLY_EMAIL": s.reply_email,
        "SITE_URL": s.site_url.rstrip("/"),
        **extra,
    }
    for k, v in values.items():
        t = t.replace("{{" + k + "}}", v)
    return t


def render_draft_ready(
    *,
    draft: dict,
    first_name: str,
    ref: str,
    received_at: str,
    returned_at: str,
    delete_on: str,
    free: bool,
    checkout_link: str,
    portal_link: str,
    redaction_note: str,
    late_note: str = "",
) -> Rendered:
    t = _load("draft-ready.html")
    if late_note:  # one plain line under the greeting when the draft went out after its due time
        hi = '<p style="margin:0 0 12px 0;">Hi {{FIRST_NAME}},</p>'
        t = t.replace(hi, hi + f'\n<p style="margin:0 0 12px 0;">{_esc(late_note)}</p>', 1)
    items = draft.get("items") or []
    flags = count_flags(draft)
    item_noun = "item" if len(items) == 1 else "items"
    flag_noun = "flag" if flags == 1 else "flags"

    # Item rows: the first ITEM ROW block is the pattern; remove all, insert one per item.
    first_s, first_e = _block(t, "ITEM ROW")
    pattern = t[first_s:first_e]
    while "<!-- ITEM ROW" in t:
        s_, e_ = _block(t, "ITEM ROW")
        t = t[:s_] + "{{__ITEMS__}}" + t[e_:]
    t = t.replace("{{__ITEMS__}}", "", t.count("{{__ITEMS__}}") - 1)
    rows = []
    for it in items:
        row = _set_first_td(pattern, _esc(str(it.get("no", ""))))
        row = _set_second_td(row, "\n" + item_html(it.get("title", ""), it.get("response", "")) + "\n")
        rows.append(row)
    t = t.replace("{{__ITEMS__}}", "\n\n".join(rows))

    for name, value in (("OPENING ROW", draft.get("opening") or ""), ("CLOSING ROW", draft.get("closing") or "")):
        s_, e_ = _block(t, name)
        if value.strip():
            t = t[:s_] + _set_second_td(t[s_:e_], _flags_html(_esc(value))) + t[e_:]
        else:
            t = t[:s_] + t[e_:]

    # Copy-ready block: the Courier cell after "Copy-ready text".
    s_, e_ = _block(t, "COPY-READY PLAIN TEXT", until="BEFORE YOU SEND")
    block = t[s_:e_]
    cell = re.search(r"(<td class=\"t-ink\" style=\"padding:14px 12px;font-family:'Courier New'[^>]*>)(.*?)(</td>)", block, re.S)
    if cell:
        block = block[: cell.start(2)] + _copy_ready_html(draft) + block[cell.end(2) :]
        t = t[:s_] + block + t[e_:]

    if not free:
        s_, e_ = _block(t, "FREE DRAFT ONLY")
        t = t[:s_] + t[e_:]

    t = _common(
        t,
        {
            "ITEM_COUNT": str(len(items)),
            "ITEM_NOUN": item_noun,
            "FLAG_COUNT": str(flags),
            "FLAG_NOUN": flag_noun,
            "FIRST_NAME": _esc(first_name or "there"),
            "REQUEST_REF": _esc(ref),
            "RECEIVED_AT": _esc(received_at),
            "RETURNED_AT": _esc(returned_at),
            "DELETE_ON": _esc(delete_on),
            "STRIPE_PAYMENT_LINK": _esc(checkout_link),
            "BILLING_PORTAL_LINK": _esc(portal_link),
            "REDACTION_NOTE": f'<p style="margin:0 0 8px 0;">{_esc(redaction_note)}</p>' if redaction_note else "",
        },
    )
    subject = f"Your draft reply: {len(items)} {item_noun}, {flags} {flag_noun} for you"
    text_lines = [
        f"Hi {first_name or 'there'},",
        "",
        *([late_note, ""] if late_note else []),
        "Your drafted reply is below. Edit anything that doesn't sound like you. The [APPRAISER] flags mark where your call is needed.",
        "Nothing has been sent to your client. You sign it and send it.",
        "",
        f"Request {ref}. Received {received_at}. Returned {returned_at}.",
        "",
        plain_text(draft),
        "",
        "Opinion of value: APPRAISER ONLY. Not read, suggested or written by Stip.",
        "",
    ]
    if free:
        text_lines += [
            "If this saved you time, founding membership is $29 a month, cancel any time: " + checkout_link,
            "",
        ]
    if redaction_note:
        text_lines += [redaction_note, ""]
    s = get_settings()
    text_lines += [
        f"Drafted with Claude, an AI model from Anthropic, and checked line by line against your request and notes before sending.",
        f"This request and draft will be deleted on {delete_on}, unless you ask to keep the reply in your library.",
        "",
        footer_line(),
    ]
    return Rendered(subject=subject, html=t, text="\n".join(text_lines))


def render_welcome(*, first_name: str, personal_address: str, next_billing: str, portal_link: str, dashboard_url: str) -> Rendered:
    t = _load("welcome.html")
    # Members forward to their own address and paste in the dashboard.
    anchor = t.index("Forward the revision request to")
    head, tail = t[:anchor], t[anchor:]
    tail = tail.replace("{{REPLY_EMAIL}}", _esc(personal_address), 2)
    tail = tail.replace("{{SITE_URL}}#draft", _esc(dashboard_url), 2)
    t = head + tail
    t = _common(
        t,
        {
            "FIRST_NAME": _esc(first_name or "there"),
            "NEXT_BILLING_DATE": _esc(next_billing),
            "BILLING_PORTAL_LINK": _esc(portal_link),
        },
    )
    s = get_settings()
    text = "\n".join(
        [
            f"Hi {first_name or 'there'},",
            "",
            "Thank you for joining Stip as a founding member.",
            f"Forward revision requests to {personal_address}, or paste them at {dashboard_url}.",
            "Requests received by 2 pm US Central, Monday to Friday, come back as a drafted reply the same business day. Later requests come back by noon US Central the next business day.",
            f"Next charge: {next_billing}. Cancel any time: {portal_link}",
            "",
            s.founder_name,
        ]
    )
    return Rendered(subject="Welcome to Stip: how to send your first request", html=t, text=text)


def _facts(rows: list[tuple[str, str]]) -> str:
    out = []
    for i, (k, v) in enumerate(rows):
        border = "border-bottom:1px solid #C6C6C0;"
        out.append(
            "<tr>\n"
            f'<td class="t-ink2 b-rule2" width="112" valign="top" style="width:112px;padding:10px 12px;{border}border-right:1px solid #C6C6C0;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:16px;font-weight:bold;letter-spacing:1px;text-transform:uppercase;color:#4B4B47;">{_esc(k)}</td>\n'
            f'<td class="t-entry b-rule2" valign="top" style="padding:10px 12px;{border}font-family:\'Courier New\',Courier,monospace;font-size:16px;line-height:24px;color:#1B3B8C;word-wrap:break-word;overflow-wrap:anywhere;word-break:break-word;">{_esc(v)}</td>\n'
            "</tr>"
        )
    return "\n".join(out)


def _button(label: str, url: str) -> str:
    u = _esc(url)
    return (
        "<tr>\n"
        '<td class="px" style="padding:24px 24px 0 24px;">\n'
        '<table role="presentation" class="full" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 12px 0;">\n'
        "<tr>\n"
        '<td class="btn" bgcolor="#111111" align="center" height="48" style="height:48px;background-color:#111111;border:2px solid #111111;">\n'
        f'<a class="btn-a" href="{u}" style="display:block;padding:14px 24px;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:20px;font-weight:bold;letter-spacing:1px;text-transform:uppercase;color:#FFFFFF;text-decoration:none;">{_esc(label)}</a>\n'
        "</td>\n</tr>\n</table>\n"
        f'<p class="t-ink2" style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:21px;color:#4B4B47;word-wrap:break-word;overflow-wrap:anywhere;word-break:break-word;">Or paste this link: <a class="t-entry" href="{u}" style="color:#1B3B8C;text-decoration:underline;">{u}</a></p>\n'
        "</td>\n</tr>"
    )


def render_notice(
    *,
    subject: str,
    title: str,
    preheader: str,
    paragraphs: list[str],
    facts: list[tuple[str, str]] | None = None,
    button: tuple[str, str] | None = None,
    footer_reason: str,
) -> Rendered:
    t = _load("notice.html")
    body = "\n".join(
        f'<p style="margin:0{" 0 12px 0" if i < len(paragraphs) - 1 else ""};">{_esc(p)}</p>' for i, p in enumerate(paragraphs)
    )
    t = _common(
        t,
        {
            "TITLE": _esc(title),
            "PREHEADER": _esc(preheader),
            "BODY_HTML": body,
            "FACTS_BLOCK": _facts(facts or []),
            "BUTTON_BLOCK": _button(*button) if button else "",
            "FOOTER_REASON": _esc(footer_reason),
        },
    )
    text = "\n\n".join(
        [*paragraphs, *(f"{k}: {v}" for k, v in (facts or [])), *([f"{button[0]}: {button[1]}"] if button else [])]
    )
    text += "\n\n" + footer_line()
    return Rendered(subject=subject, html=t, text=text)
