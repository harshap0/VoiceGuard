"""Tests for verifier.py.

Place this file at tests/test_verifier.py and run `pytest` from the project root.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import verifier  # noqa: E402


@pytest.fixture
def fake_sources(monkeypatch):
    """Replace the real official-source list so tests do not depend on sources.py."""
    sources = {
        "UPSC": {"name": "Union Public Service Commission", "domain": "upsc.gov.in"}
    }
    monkeypatch.setattr(verifier, "OFFICIAL_SOURCES", sources)
    return sources


# ---------------- detect_boards ----------------

def test_detect_boards_finds_known_board():
    assert "UPSC" in verifier.detect_boards("UPSC has released a notification")


def test_detect_boards_respects_word_boundaries():
    # "ssc" appears inside a longer word and must not count as the SSC board
    assert "SSC" not in verifier.detect_boards("classcode")


def test_detect_boards_works_with_gujarati_text():
    assert "GPSC" in verifier.detect_boards("GPSC ભરતી 2026")


# ---------------- dates ----------------

def test_extract_dates_finds_numeric_and_named_month_dates():
    result = verifier.extract_dates("Last date is 15/03/2026 and 20 April 2026")
    assert "15/03/2026" in result
    assert "20 April 2026" in result


def test_extract_dates_removes_duplicates():
    result = verifier.extract_dates("01/01/2026 and again 01/01/2026")
    assert result == ["01/01/2026"]


@pytest.mark.parametrize(
    "value",
    ["15/03/2026", "15-03-2026", "15 March 2026", "15 Mar, 2026"],
)
def test_parse_date_accepts_supported_formats(value):
    assert verifier.parse_date(value) == date(2026, 3, 15)


@pytest.mark.parametrize("value", ["not a date", "31/02/2026", ""])
def test_parse_date_rejects_invalid_values(value):
    assert verifier.parse_date(value) is None


def test_application_dates_from_english_labels():
    text = "Application start date: 01/03/2026. Last date to apply: 31/03/2026."
    result = verifier.extract_application_dates(text)
    assert result["application_start_date"] == "2026-03-01"
    assert result["application_last_date"] == "2026-03-31"


def test_application_last_date_from_hindi_label():
    result = verifier.extract_application_dates("आवेदन की अंतिम तिथि: 30/04/2026")
    assert result["application_last_date"] == "2026-04-30"
    assert result["application_start_date"] is None


def test_between_date_range_parses_start_and_end():
    """Regression test: a 'between date ... to date ...' range used to crash."""
    text = "Applications between date: 01/03/2026 to date: 31/03/2026"
    result = verifier.extract_application_dates(text)
    assert result["application_start_date"] == "2026-03-01"
    assert result["application_last_date"] == "2026-03-31"


# ---------------- application status ----------------

def test_status_open():
    today = date.today()
    details = {
        "application_start_date": (today - timedelta(days=5)).isoformat(),
        "application_last_date": (today + timedelta(days=5)).isoformat(),
    }
    assert verifier.get_application_status(details) == "Open"


def test_status_upcoming():
    start = (date.today() + timedelta(days=3)).isoformat()
    assert verifier.get_application_status({"application_start_date": start}) == "Upcoming"


def test_status_closed():
    end = (date.today() - timedelta(days=1)).isoformat()
    assert verifier.get_application_status({"application_last_date": end}) == "Closed"


def test_status_unknown_without_dates():
    assert verifier.get_application_status({}) == "Unknown"


# ---------------- extracted details ----------------

def test_vacancy_count_is_extracted():
    details = verifier.extract_recruitment_details(
        "UPSC recruitment notification for 10 vacancies"
    )
    assert "10 vacancies" in details["vacancy_numbers"]


def test_single_vacancy_uses_singular_label():
    details = verifier.extract_recruitment_details("Recruitment for 1 vacancy")
    assert "1 vacancy" in details["vacancy_numbers"]


def test_advertisement_number_is_extracted():
    details = verifier.extract_recruitment_details(
        "Recruitment Advertisement No. 12/2026 for clerks"
    )
    assert "12/2026" in details["advertisement_numbers"]


def test_government_level_has_no_duplicates():
    details = verifier.extract_recruitment_details("ગુજરાત સરકાર GPSC recruitment")
    assert details["government_level"].count("State Government") == 1


# ---------------- official domain check ----------------

def test_official_domain_exact_match(fake_sources):
    result = verifier.check_official_domain("https://upsc.gov.in/recruitment")
    assert result["is_official_domain"] is True
    assert result["source_name"] == "Union Public Service Commission"


def test_official_domain_subdomain_match(fake_sources):
    assert verifier.check_official_domain("https://www.upsc.gov.in/x")["is_official_domain"]


@pytest.mark.parametrize(
    "url",
    [
        "https://upsc.gov.in.evil.com/jobs",
        "https://fakeupsc.gov.in/jobs",
        "https://example.com",
    ],
)
def test_lookalike_domains_are_rejected(fake_sources, url):
    assert verifier.check_official_domain(url)["is_official_domain"] is False


def test_missing_url_is_not_official(fake_sources):
    result = verifier.check_official_domain(None)
    assert result["is_official_domain"] is False
    assert result["domain"] is None


# ---------------- verify_notice ----------------

def test_payment_language_is_flagged():
    result = verifier.verify_notice(
        "Pay for selection and get a guaranteed job in railway recruitment"
    )
    assert result["verdict"] == "Potential risk detected"
    assert any("pay for selection" in w for w in result["warnings"])


def test_unrelated_text_gives_insufficient_evidence():
    result = verifier.verify_notice("Hello, how is the weather today?")
    assert result["verdict"] == "Insufficient evidence to verify"


def test_recruitment_text_requires_verification():
    result = verifier.verify_notice("UPSC recruitment notification for 10 vacancies")
    assert result["verdict"] == "Recruitment claim detected - verification required"
    assert result["official_notification_confirmed"] is False


# ---------------- official search links ----------------

def test_search_links_are_restricted_to_official_domain(fake_sources):
    details = {
        "recruitment_board": ["UPSC"],
        "vacancy_numbers": [],
        "advertisement_numbers": [],
    }
    links = verifier.generate_official_search_links(details)
    assert len(links) == 1
    assert links[0]["url"].startswith("https://www.google.com/search?q=")
    assert "site%3Aupsc.gov.in" in links[0]["url"]


# ---------------- claim vs official notice ----------------

CLAIM = "UPSC recruitment Advertisement No. 12/2026 for 10 vacancies"


def test_comparison_needs_an_official_domain(fake_sources):
    result = verifier.compare_claim_with_official_notice(
        CLAIM, CLAIM, "https://example.com/notice"
    )
    assert result["status"] == "Official source not established"
    assert result["official_notification_confirmed"] is False


def test_comparison_confirms_full_match(fake_sources):
    result = verifier.compare_claim_with_official_notice(
        CLAIM, CLAIM, "https://upsc.gov.in/notice"
    )
    assert result["status"] == "All checked fields matched"
    assert result["official_notification_confirmed"] is True


def test_comparison_detects_vacancy_mismatch(fake_sources):
    notice = "UPSC recruitment Advertisement No. 12/2026 for 20 vacancies"
    result = verifier.compare_claim_with_official_notice(
        CLAIM, notice, "https://upsc.gov.in/notice"
    )
    assert "Vacancy information" in result["mismatched_fields"]
    assert result["status"] == "Mismatch found - manual review required"
    assert result["official_notification_confirmed"] is False