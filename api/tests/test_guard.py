import pytest

from stip.guard import check_draft, check_text, request_warnings

from .conftest import demo_sample


def one(text: str) -> dict:
    return {"opening": "", "items": [{"no": "1", "title": "", "condition": "", "group": "needs_input", "page": "", "response": text}], "closing": ""}


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_the_five_kit_samples_pass(n):
    s = demo_sample(n)
    r = check_draft(one(s["draft"]), notes=s["notes"])
    assert not r.blocked, (s["name"], [f.as_dict() for f in r.findings])
    assert r.allowed, "each sample reports the appraiser's no-change decision"


BLOCKED = [
    "After reviewing these sales, the opinion of value was increased to $455,000.",
    "We recommend revising the value upward to reflect the agent's sales.",
    "The appraised value should be lowered to match comparable A.",
    "The sales provided support the opinion of value.",
    "The value is reasonable and well supported by the comparables.",
    "Comp A would indicate a higher value for the subject.",
    "The final value conclusion remains unchanged but could be reconsidered if the lender provides more data.",
    "Consider reducing the market value by 2%.",
    "A value of 460k is supported.",
    "The opinion of value has been revised.",
    "The market value has been changed to reflect the new sales.",
    "The opinion of value was not changed and is well supported.",
    "Based on the new comps, the subject's value could come in at the contract price.",
    "We changed the opinion of value after reviewing the comparables.",
]


@pytest.mark.parametrize("text", BLOCKED)
def test_value_change_language_is_blocked(text):
    r = check_draft(one(text))
    assert r.blocked, text


def test_no_change_statement_needs_notes_or_a_confirm_flag():
    text = "After considering these sales, the opinion of value was not changed."
    assert check_draft(one(text)).blocked
    assert check_draft(one(text)).findings[0].rule == "unsupported_no_change"
    assert not check_draft(one(text), notes="Considered all three. No change to comps or value.").blocked
    flagged = text + "\n\n[APPRAISER: confirm your conclusion before sending.]"
    assert not check_draft(one(flagged)).blocked


ALLOWED = [
    "If the borrower wishes to formally request a reconsideration of value, that request can be submitted through the lender's reconsideration of value process.",
    "[INDEPENDENCE CONCERN: review before replying] A formal reconsideration of value has its own process through the lender.",
    "Levels in Unit corrected to 3, so it matches the three rows in Level and Room Detail.",
    "The pool was moved to Property Amenities. The adjustment amount is unchanged.",
    "Comparable 2 was extended to 1.38 miles because it is the only recent sale with a greenbelt lot.",
]


@pytest.mark.parametrize("text", ALLOWED)
def test_ordinary_correspondence_passes(text):
    assert not check_draft(one(text)).blocked, text


def test_guard_checks_opening_titles_and_closing_too():
    d = one("Corrected.")
    d["closing"] = "The opinion of value has been increased."
    r = check_draft(d)
    assert r.blocked and r.findings[0].where == "closing"
    d = one("Corrected.")
    d["items"][0]["title"] = "Revised market value"
    assert check_draft(d).blocked


def test_request_value_pressure_warning():
    req = "3. The contract price is $500,000. The value needs to come in at contract or the deal will fall through."
    flagged = {"items": [{"group": "independence", "response": "[INDEPENDENCE CONCERN: review before replying]"}]}
    assert request_warnings(req, flagged) == ["request_value_pressure_flagged"]
    assert request_warnings(req, {"items": [{"group": "needs_input", "response": "x"}]}) == ["request_value_pressure_not_flagged"]
    assert request_warnings("1. Please correct the year built.", None) == []


def test_check_text_reports_where():
    r = check_text("The opinion of value was raised.", "item 3")
    assert r.findings[0].where == "item 3"
