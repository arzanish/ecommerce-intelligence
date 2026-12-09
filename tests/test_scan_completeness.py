
from ecommerce_intelligence.models.scrape_result import ScrapeSummary
from datetime import datetime, timezone


def make_summary():
    return ScrapeSummary(
        scraping_run_id="test-run",
        started_at=datetime.now(timezone.utc),
    )


def test_complete_scan():
    summary = make_summary()

    summary.pages_attempted = 50
    summary.pages_succeeded = 50
    summary.scan_complete = True

    assert summary.scan_complete is True


def test_scan_with_failed_page_is_incomplete():
    summary = make_summary()

    summary.pages_attempted = 50
    summary.pages_succeeded = 49
    summary.pages_failed = 1
    summary.scan_complete = False

    assert summary.scan_complete is False


def test_scan_with_failed_product_cards_is_incomplete():
    summary = make_summary()

    summary.pages_attempted = 50
    summary.pages_succeeded = 50
    summary.product_cards_failed = 2
    summary.scan_complete = False

    assert summary.scan_complete is False


def test_max_page_limit_is_incomplete():
    summary = make_summary()

    summary.pages_attempted = 50
    summary.pages_succeeded = 50
    summary.termination_reason = "max_pages_reached"
    summary.scan_complete = False

    assert summary.scan_complete is False
