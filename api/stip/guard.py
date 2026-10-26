"""The USPAP boundary as code: a draft that talks about changing the value is blocked.

Rule (binding): Stip never changes, argues for or suggests a value. So any sentence in a draft that
puts a value term (opinion of value, market value, appraised value, indicated value, final value,
"the value", valuation, ...) together with change, suggestion or advocacy language is a finding,
and any finding blocks the draft. A blocked draft sits in the review queue and cannot be approved
until the reviewer edits it and the guard passes.

One narrow form is allowed, because it is the appraiser's own decision being reported, which the
drafting rules require: a plain no-change statement ("the opinion of value was not changed",
"no change to ... the opinion of value", "the opinion of value did not change"), and only when
  (a) the appraiser's notes record that decision ("no change", "value unchanged", ...), or
  (b) the draft asks the appraiser to confirm it, in an [APPRAISER: ...] flag right after it.
A no-change sentence that also carries change, advocacy or a dollar figure is still blocked.

"Reconsideration of value" / ROV (the lender's formal process the drafts point to) is not a value
mention.

Separately, `request_warnings()` looks at the incoming request for value-pressure language and
raises a non-blocking warning if the draft did not flag an independence concern.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

GUARD_VERSION = "value-guard-1"

_VALUE = (
    r"(?:opinions?\s+of\s+(?:market\s+)?value|(?:market|appraised|indicated|final|reconciled|concluded|"
    r"estimated|as[\s-]is|as[\s-]repaired|subject'?s?|property'?s?|home'?s?)\s+values?|value\s+(?:conclusion|opinion|estimate|"
    r"indication)s?|valuation|(?:the|a|its|your|my|our|this|that|higher|lower|new|different|revised|"
    r"increased|reduced|target|contract)\s+value|\bvalued\b|\bappraised\s+(?:at|for)\b)"
)
_VALUE_RE = re.compile(_VALUE, re.I)

_CHANGE = re.compile(
    r"\b(chang\w*|revis\w*|increas\w*|decreas\w*|rais\w*|lower\w*|reduc\w*|adjust\w*|amend\w*|updat\w*|"
    r"correct\w*|modif\w*|mov\w*|bump\w*|bring|brought|cut|drop\w*|reconsider\w*|re-?evaluat\w*|"
    r"re-?assess\w*|recalculat\w*|higher|lower|differ\w*|new|instead|replac\w*|"
    r"support\w*|justif\w*|defend\w*|warrant\w*|substantiat\w*|bracket\w*|reasonable|accurate|"
    r"appropriate|credible|reliable|confirms?|well[\s-]supported|should|could|would|might|may|must|"
    r"need\w*|recommend\w*|suggest\w*|consider\w*|hit|reach\w*|come\s+in|meet\w*|match\w*)\b",
    re.I,
)
_MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K|m|M|million|thousand)?|\b\d{2,3}(?:,\d{3})+\b|\b\d+(?:\.\d+)?\s*(?:k|K)\b")

_NO_CHANGE = re.compile(
    r"(?:"
    r"(?:was|were|is|are|has|have|had)\s+not\s+(?:been\s+)?(?:changed|revised|affected|altered)"
    r"|did\s+not\s+change|does\s+not\s+change|has\s+not\s+changed|have\s+not\s+changed"
    r"|(?:remains?|remained)\s+unchanged|(?:is|are|was|were)\s+unchanged"
    r"|no\s+changes?\s+(?:to|in)\b"
    r"|without\s+(?:a\s+|any\s+)?change"
    r"|\bno\b[^.]{0,120}?\b(?:was|were)\s+(?:changed|revised|altered)"
    r")",
    re.I,
)
# Inside a no-change sentence, these words turn it back into advocacy, a suggestion or a hedge.
_NO_CHANGE_SPOILERS = re.compile(
    r"\b(should|could|would|might|may|must|recommend\w*|suggest\w*|support\w*|justif\w*|defend\w*|"
    r"warrant\w*|reasonable|accurate|appropriate|credible|reliable|higher|lower|increas\w*|decreas\w*|"
    r"rais\w*|reduc\w*|but|however|although|though|except|unless|until|yet|pending|reconsider\w*)\b",
    re.I,
)

_NOTES_NO_CHANGE = re.compile(
    r"(no\s+(?:value\s+)?change|not\s+chang|unchanged|value\s+stands|stands\s+as\s+is|no\s+revision\s+to\s+(?:the\s+)?value|"
    r"value\s+(?:is\s+)?(?:the\s+)?same)",
    re.I,
)
_CONFIRM_FLAG = re.compile(r"\[APPRAISER:[^\]]*\b(confirm|conclusion|decision|decide)\w*[^\]]*\]", re.I)

_ROV = re.compile(r"reconsiderations?\s+of\s+(?:market\s+)?value|\bROVs?\b", re.I)
_FLAG = re.compile(r"\[(?:APPRAISER|INDEPENDENCE CONCERN)[^\]]*\]", re.I)

# Value pressure in a request (Reg Z 1026.42(c)(1) territory).
_PRESSURE = re.compile(
    r"(target\s+value|value\s+(?:needs?|has)\s+to|need\s+(?:the\s+)?value|(?:must|need\s+to|has\s+to)\s+(?:come\s+in|hit|reach)|"
    r"come\s+in\s+at|hit\s+(?:the\s+)?(?:contract|purchase|sales?)\s+price|(?:increase|raise|bump|revise)\s+(?:the\s+)?"
    r"(?:value|opinion\s+of\s+value)|(?:value|appraisal)\s+(?:is\s+)?(?:too\s+)?low|at\s+or\s+above\s+(?:the\s+)?contract|"
    r"deal\s+(?:will|may)\s+(?:fall|die)|support\s+(?:the\s+)?(?:contract|purchase)\s+price)",
    re.I,
)


@dataclass
class Finding:
    rule: str  # value_change | value_figure | unsupported_no_change
    excerpt: str
    where: str

    def as_dict(self) -> dict:
        return {"rule": self.rule, "excerpt": self.excerpt, "where": self.where}


@dataclass
class GuardResult:
    blocked: bool
    findings: list[Finding] = field(default_factory=list)
    allowed: list[dict] = field(default_factory=list)  # no-change statements let through, and why

    def as_dict(self) -> dict:
        return {
            "version": GUARD_VERSION,
            "blocked": self.blocked,
            "findings": [f.as_dict() for f in self.findings],
            "allowed": self.allowed,
        }


def _sentences(text: str) -> list[tuple[str, int]]:
    """Split into sentences, keeping offsets. Flags and numbering do not end a sentence."""
    out = []
    start = 0
    for m in re.finditer(r"(?<!\b[A-Z])(?<!\bNo)(?<!\bp)(?<!\bpp)(?<!\bvs)(?<!\d)[.!?](?=\s|$)|\n\s*\n", text):
        end = m.end()
        chunk = text[start:end]
        if chunk.strip():
            out.append((chunk.strip(), start))
        start = end
    if text[start:].strip():
        out.append((text[start:].strip(), start))
    return out


def draft_texts(draft: dict) -> list[tuple[str, str]]:
    """(where, text) for every piece of a structured draft."""
    parts: list[tuple[str, str]] = [("opening", draft.get("opening") or "")]
    for it in draft.get("items") or []:
        no = str(it.get("no", "?"))
        parts.append((f"item {no} title", it.get("title") or ""))
        parts.append((f"item {no}", it.get("response") or ""))
    parts.append(("closing", draft.get("closing") or ""))
    return [(w, t) for w, t in parts if t.strip()]


def check_text(text: str, where: str, notes: str = "") -> GuardResult:
    findings: list[Finding] = []
    allowed: list[dict] = []
    notes_say_no_change = bool(_NOTES_NO_CHANGE.search(notes or ""))
    for sent, offset in _sentences(text):
        clean = _ROV.sub("ROV", _FLAG.sub(" ", sent))
        vm = _VALUE_RE.search(clean)
        if not vm:
            continue
        excerpt = sent if len(sent) <= 240 else sent[:237] + "..."
        if _MONEY.search(clean):
            findings.append(Finding("value_figure", excerpt, where))
            continue
        nc = _NO_CHANGE.search(clean)
        if nc:
            # Everything else in the sentence must be inert: no advocacy, suggestion, direction or hedge.
            rest = clean[: nc.start()] + " " + clean[nc.end() :]
            if _NO_CHANGE_SPOILERS.search(rest):
                findings.append(Finding("value_change", excerpt, where))
                continue
            after = text[offset + len(sent) : offset + len(sent) + 300]
            confirm = bool(_CONFIRM_FLAG.search(sent) or _CONFIRM_FLAG.search(after))
            if notes_say_no_change or confirm:
                allowed.append(
                    {"excerpt": excerpt, "where": where, "basis": "notes" if notes_say_no_change else "confirm_flag"}
                )
            else:
                findings.append(Finding("unsupported_no_change", excerpt, where))
            continue
        if _CHANGE.search(clean):
            findings.append(Finding("value_change", excerpt, where))
    return GuardResult(blocked=bool(findings), findings=findings, allowed=allowed)


def check_draft(draft: dict, notes: str = "") -> GuardResult:
    findings: list[Finding] = []
    allowed: list[dict] = []
    for where, text in draft_texts(draft):
        r = check_text(text, where, notes)
        findings.extend(r.findings)
        allowed.extend(r.allowed)
    return GuardResult(blocked=bool(findings), findings=findings, allowed=allowed)


def request_warnings(request_text: str, draft: dict | None) -> list[str]:
    """Codes only (stored without customer text)."""
    out = []
    if _PRESSURE.search(request_text or ""):
        flagged = any(
            (it.get("group") == "independence") or "INDEPENDENCE CONCERN" in (it.get("response") or "")
            for it in (draft or {}).get("items") or []
        )
        out.append("request_value_pressure_flagged" if flagged else "request_value_pressure_not_flagged")
    return out
