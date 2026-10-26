"""Redaction before anything reaches the AI, and restoration after the reviewer approves.

What the site promises (web/app/page.tsx, Privacy): "Pasted text and uploaded files will be redacted
for common identifiers before drafting, and you'll see what was removed." The form and steps name the
three identifiers: borrower name -> [borrower], subject address -> [subject], loan or order number ->
[loan]. "Comparable addresses can stay. They're public sales."

So this module replaces exactly those three kinds:

* subject addresses: a street address on a line labelled as the subject or property (Subject:,
  Property:, Property address, Re:, ...), any repeat of an address already found that way, and,
  when nothing is labelled, the first street address that is not in a comparable-sale context.
  Addresses in comparable context (comp, sale, sold, closed, pending, listing, MLS, ...) are left in.
* loan or file numbers: the number after Loan / Order / File / Case / Reference / Appraisal ID
  (must contain a digit), and FHA-style case numbers (123-4567890).
* borrower names: the name after a Borrower / Co-borrower / Applicant / Homeowner / Owner label,
  then every other occurrence of that full name and of each surname (also after Mr., Mrs., Ms.).

Distinct values get distinct tokens: [subject], [subject-2], [loan], [borrower], [borrower-2].
The mapping (token -> original) is stored with the request and deleted with it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

STREET_TYPES = (
    "St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Blvd|Boulevard|Way|Trl|Trail|Pl|Place|"
    "Cir|Circle|Pkwy|Parkway|Hwy|Highway|Ter|Terrace|Loop|Run|Pass|Path|Pt|Point|Sq|Square|Xing|Crossing|"
    "Cv|Cove|Bnd|Bend|Holw|Hollow|Row|Walk|Pike"
)
# 123 Main St / 66 Heron Point Dr / 1201 W 5th St / 9 Stonebridge Ln, Unit 4, Sampleton, TX 78000
_ADDR = re.compile(
    r"\b\d{1,6}[A-Z]?\s+"
    r"(?:[NSEW]\.?\s+|North\s+|South\s+|East\s+|West\s+)?"
    r"(?:(?:\d{1,4}(?:st|nd|rd|th)|[A-Z][A-Za-z'\-]*)\s+){1,4}"
    r"(?:" + STREET_TYPES + r")\b\.?"
    r"(?:\s+(?:[NSEW]{1,2})\b\.?)?"
    r"(?:,?\s+(?:Unit|Apt|Suite|Ste|#)\s*[A-Za-z0-9\-]+)?"
    r"(?:,\s*[A-Z][A-Za-z .'\-]{1,40}?,\s*[A-Z]{2}(?:\s+\d{5}(?:-\d{4})?)?)?"
)

_SUBJECT_CTX = re.compile(
    r"(subject\b|property\s*address|\bproperty\s*:|\bre\s*:|regarding|\baddress\s*:|located\s+at|"
    r"subject\s+property|borrower|premises)",
    re.I,
)
_COMP_CTX = re.compile(
    r"(\bcomps?\b|comparable|\bsales?\b|\bsold\b|\bclosed\b|\bpending\b|\blisting|\blisted\b|\bmls\b|"
    r"consider|excluded|not\s+used|\bagent\b|\bactive\b|\bcontract\b)",
    re.I,
)

_LOAN = re.compile(
    r"\b(?:loan|order|file|case|reference|ref|appraisal\s+id|amc\s+order|fha\s+case|va\s+case)"
    r"\s*(?:#|no\.?|number|num\.?|id)?\s*[:#.]?\s*"
    r"(?P<num>[A-Z0-9][A-Z0-9\-]{3,})",
    re.I,
)
_FHA = re.compile(r"\b\d{3}-\d{7}(?:-\d{3})?\b")

_NAME_WORD = r"[A-Z][a-zA-Z'\-]+"
_PERSON = rf"{_NAME_WORD}(?:\s+(?:[A-Z]\.|{_NAME_WORD})){{0,3}}"
_BORROWER = re.compile(
    r"\b(?i:co-?borrowers?|borrowers?(?:\s*\(s\))?|applicants?|homeowners?|owners?\s+of\s+record|owners?)"
    r"\s*(?i:names?\s*)?(?:[:\-]|\bis\b)[ \t]*"
    rf"(?P<names>{_PERSON}(?:\s*(?:,|and|&)\s*{_PERSON})*)",
)
_NOT_NAMES = {
    "N/A", "NA", "None", "Unknown", "The", "Not", "See", "Same", "Borrower", "Owner", "Applicant", "Tbd", "TBD",
    "Please", "Comparable", "Subject", "Loan", "Order", "File", "Case", "Property", "Address", "Form",
    "AMC", "Lender", "Client", "Date", "Due", "Ref", "Reference", "Appraiser", "Phone", "Email",
}

_TOKEN_RE = re.compile(r"\[(subject|loan|borrower)(?:-(\d+))?\]", re.I)


@dataclass
class Redaction:
    token: str
    kind: str  # subject | loan | borrower
    original: str

    def as_dict(self) -> dict:
        return {"token": self.token, "kind": self.kind, "original": self.original}


@dataclass
class RedactionResult:
    texts: list[str]
    redactions: list[Redaction] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in self.redactions:
            out[r.kind] = out.get(r.kind, 0) + 1
        return out

    @property
    def mapping(self) -> list[dict]:
        return [r.as_dict() for r in self.redactions]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().rstrip(".,")).casefold()


def _line_bounds(text: str, pos: int) -> tuple[int, int]:
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    return start, (len(text) if end == -1 else end)


def _find_subject_addresses(text: str) -> list[str]:
    labelled: list[str] = []
    unlabelled: list[str] = []
    for m in _ADDR.finditer(text):
        addr = m.group(0).rstrip(".,")
        ls, le = _line_bounds(text, m.start())
        before = text[ls : m.start()]
        line = text[ls:le]
        if _SUBJECT_CTX.search(before):
            labelled.append(addr)
        elif not _COMP_CTX.search(line):
            unlabelled.append(addr)
    if labelled:
        return labelled
    return unlabelled[:1]


def _find_loans(text: str) -> list[str]:
    out = []
    for m in _LOAN.finditer(text):
        num = m.group("num").rstrip(".-")
        if any(c.isdigit() for c in num):
            out.append(num)
    out.extend(m.group(0) for m in _FHA.finditer(text))
    return out


def _split_people(names: str) -> list[str]:
    people = []
    for part in re.split(r"\s*(?:,|\band\b|&)\s*", names):
        part = part.strip()
        if not part:
            continue
        words = part.split()
        while words and words[-1] in _NOT_NAMES:
            words.pop()
        if not words or words[0] in _NOT_NAMES:
            continue
        people.append(" ".join(words))
    # "John and Jane Smith": give John the shared surname.
    if len(people) >= 2 and len(people[0].split()) == 1 and len(people[-1].split()) >= 2:
        people[0] = f"{people[0]} {people[-1].split()[-1]}"
    return people


def _find_borrowers(text: str) -> list[str]:
    found: list[str] = []
    for m in _BORROWER.finditer(text):
        # Stop the name at the end of the line.
        names = m.group("names").split("\n")[0]
        found.extend(_split_people(names))
    return found


def _key(kind: str, value: str) -> str:
    # "1201 W 5th St" and "1201 W 5th St, Austin, TX 78703" are the same subject.
    return _norm(value.split(",")[0]) if kind == "subject" else _norm(value)


def _tokens_for(kind: str, originals: list[str], into: list[Redaction]) -> None:
    seen: dict[str, Redaction] = {_key(kind, r.original): r for r in into if r.kind == kind}
    n = sum(1 for r in into if r.kind == kind)
    for o in originals:
        key = _key(kind, o)
        if not key:
            continue
        if key in seen:
            # Keep the fullest form ("66 Heron Point Dr, Sampleton, FL 34000" over "66 Heron Point Dr"),
            # so both are replaced and restore gives the complete address.
            clean = o.strip().rstrip(".,")
            if len(clean) > len(seen[key].original):
                seen[key].original = clean
            continue
        n += 1
        token = f"[{kind}]" if n == 1 else f"[{kind}-{n}]"
        red = Redaction(token=token, kind=kind, original=o.strip().rstrip(".,"))
        seen[key] = red
        into.append(red)


def _label_lines(text: str, redactions: list[Redaction]) -> str:
    """Replace the whole name list after a borrower label ("John and Jane Smith"), first names included."""
    by_name = {_norm(r.original): r.token for r in redactions if r.kind == "borrower"}

    def sub(m: re.Match) -> str:
        names = m.group("names").split("\n")[0]
        tokens = [by_name.get(_norm(p)) for p in _split_people(names)]
        tokens = [t for t in tokens if t]
        if not tokens:
            return m.group(0)
        start = m.start("names") - m.start()
        rest = m.group("names")[len(names) :]
        return m.group(0)[:start] + " and ".join(dict.fromkeys(tokens)) + _tail(names) + rest

    return _BORROWER.sub(sub, text)


def _tail(names: str) -> str:
    """Words popped off the end of a name list (e.g. 'Loan' in 'John Smith Loan'), kept in the text."""
    words = names.rstrip().split()
    kept = []
    while words and words[-1] in _NOT_NAMES:
        kept.insert(0, words.pop())
    trailing_ws = names[len(names.rstrip()) :]
    return (" " + " ".join(kept) if kept else "") + trailing_ws


def _apply(text: str, redactions: list[Redaction]) -> str:
    text = _label_lines(text, redactions)
    # Longest originals first so "66 Heron Point Dr, Sampleton, FL" wins over "66 Heron Point Dr".
    subs: list[tuple[str, str, str]] = []
    for r in redactions:
        subs.append((r.original, r.token, r.kind))
        if r.kind == "borrower":
            words = r.original.split()
            if len(words) >= 2:
                surname = words[-1]
                subs.append((f"Mr. {surname}", r.token, "borrower"))
                subs.append((f"Mrs. {surname}", r.token, "borrower"))
                subs.append((f"Ms. {surname}", r.token, "borrower"))
                subs.append((surname, r.token, "surname"))
        if r.kind == "subject":
            # Also the bare street part of a full "street, city, ST zip" address.
            street = r.original.split(",")[0]
            if street != r.original:
                subs.append((street, r.token, "subject"))
    subs.sort(key=lambda t: len(t[0]), reverse=True)
    for original, token, kind in subs:
        if not original.strip():
            continue
        flags = 0 if kind == "surname" else re.I
        pattern = r"(?<![\w\[])" + re.escape(original) + r"(?![\w\]])"
        text = re.sub(pattern, token, text, flags=flags)
    return text


def redact(*texts: str, known: list[dict] | None = None) -> RedactionResult:
    """Redact several texts with one shared mapping (request, notes, ...).

    `known` lets later text reuse an existing mapping (so a note added later keeps [subject]).
    """
    redactions = [Redaction(**k) for k in (known or [])]
    joined = "\n\n".join(t or "" for t in texts)
    _tokens_for("subject", _find_subject_addresses(joined), redactions)
    _tokens_for("loan", _find_loans(joined), redactions)
    _tokens_for("borrower", _find_borrowers(joined), redactions)
    return RedactionResult(texts=[_apply(t or "", redactions) for t in texts], redactions=redactions)


def restore(text: str, mapping: list[dict] | None) -> str:
    """Put the originals back in place of the tokens this module created. Unknown tokens stay."""
    if not text or not mapping:
        return text
    by_token = {m["token"].lower(): m["original"] for m in mapping}

    def sub(m: re.Match) -> str:
        return by_token.get(m.group(0).lower(), m.group(0))

    return _TOKEN_RE.sub(sub, text)


def describe(mapping: list[dict] | None) -> str:
    """'1 subject address, 1 loan or file number and 2 borrower names' (no originals)."""
    if not mapping:
        return ""
    counts: dict[str, int] = {}
    for m in mapping:
        counts[m["kind"]] = counts.get(m["kind"], 0) + 1
    names = {
        "subject": ("subject address", "subject addresses"),
        "loan": ("loan or file number", "loan or file numbers"),
        "borrower": ("borrower name", "borrower names"),
    }
    parts = [f"{n} {names[k][0] if n == 1 else names[k][1]}" for k, n in counts.items() if k in names]
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " and " + parts[-1]
