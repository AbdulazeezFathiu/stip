import pytest

from stip.redact import describe, redact, restore

from .conftest import demo_sample


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
def test_demo_samples_lose_subject_and_loan_and_keep_comps(n):
    s = demo_sample(n)
    r = redact(s["request"], s["notes"])
    kinds = sorted(m["kind"] for m in r.mapping)
    assert kinds == ["loan", "subject"], (s["name"], r.mapping)
    joined = "\n".join(r.texts)
    for m in r.mapping:
        assert m["original"] not in joined
    assert "[subject]" in r.texts[0] and "[loan]" in r.texts[0]


def test_comparable_addresses_stay():
    r = redact(demo_sample(4)["request"])
    text = r.texts[0]
    for comp in ("5108 Cedar Glen Ct", "221 Marsh Wren Ln", "39 Harbor View Dr"):
        assert comp in text
    assert "66 Heron Point Dr" not in text


def test_borrowers_loans_and_restore():
    t = (
        "Borrower: John and Jane Smith   Loan #: 7734-22918\n"
        "Property Address: 1201 W 5th St, Austin, TX 78703\n"
        "FHA Case 541-2233445\n"
        "1. Mr. Smith says the sale at 44 Oak Hollow Ln (sold 3/2026) is better.\n"
    )
    r = redact(t, "Subject 1201 W 5th St has no pool. Ask Jane Smith for the survey.")
    req, notes = r.texts
    for secret in ("John", "Jane Smith", "Smith", "7734-22918", "541-2233445", "1201 W 5th St", "Austin, TX"):
        assert secret not in req + notes, secret
    assert "44 Oak Hollow Ln" in req  # a comparable sale
    assert describe(r.mapping) == "1 subject address, 2 loan or file numbers and 2 borrower names"
    back = restore("Reply to [borrower] about [subject], loan [loan]. Untouched: [comp].", r.mapping)
    assert back == "Reply to John Smith about 1201 W 5th St, Austin, TX 78703, loan 7734-22918. Untouched: [comp]."


def test_unlabelled_subject_address_is_redacted_but_listing_line_is_not():
    t = "Please revise the report for 812 Bluebonnet Dr.\nConsider the listing at 90 Sage Ct, pending."
    r = redact(t)
    assert "812 Bluebonnet Dr" not in r.texts[0]
    assert "90 Sage Ct" in r.texts[0]


def test_tokens_typed_by_the_appraiser_are_left_alone():
    t = "Loan: [loan]  Subject: [subject]\nBorrower: [borrower]\n1. Please explain comp 2."
    r = redact(t)
    assert r.mapping == []
    assert r.texts[0] == t


def test_words_after_loan_that_are_not_numbers_stay():
    r = redact("Please file the revision with the order form by Friday. Case closed.")
    assert r.mapping == []
