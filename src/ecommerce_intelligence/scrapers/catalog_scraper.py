
import time
import logging

from uuid import uuid4
from datetime import datetime, timezone

from ecommerce_intelligence.scrapers.http_client import HTTPClient
from ecommerce_intelligence.scrapers.generic_parser import parse_catalog
from ecommerce_intelligence.scrapers.pagination import get_next_page_url

from ecommerce_intelligence.models.site_config import SiteConfig
from ecommerce_intelligence.models.scrape_result import (
    ScrapeSummary,
    ScrapeResult,
    FailedPage
)


logger = logging.getLogger(__name__)


class CatalogScraper:

    def __init__(
        self,
        config: SiteConfig,
    ):

        self.config = config
        self.client = HTTPClient()
        self.pages_scraped = 0

    def scrape(self):

        # Generate unique execution ID
        run_id = str(uuid4())
        self.pages_scraped = 0

        # Initialize execution summary
        summary = ScrapeSummary(
            scraping_run_id=run_id,
            started_at=datetime.now(timezone.utc)
        )

        current_url = str(self.config.start_url)

        all_products = []
        visited_urls = set()

        page_number = 0
        pagination_finished = False

        try:

            while current_url:

                # Prevent duplicate page requests
                if current_url in visited_urls:

                    logger.warning(
                        "Duplicate page detected: %s",
                        current_url
                    )
                    summary.termination_reason = "duplicate_page"

                    break

                # Respect maximum page limit
                if page_number >= self.config.pagination.max_pages:

                    logger.warning(
                        "Maximum page limit reached"
                    )
                    summary.termination_reason = "max_pages_reached"

                    break

                visited_urls.add(current_url)

                page_number += 1

                summary.pages_attempted += 1

                logger.info(
                    "Run %s | Scraping page %s: %s",
                    run_id,
                    page_number,
                    current_url
                )

                # Fetch page
                try:

                    response = self.client.get(current_url)
                    # Increment successfully retrieved pages
                    self.pages_scraped += 1

                except Exception as exc:

                    summary.pages_failed += 1

                    summary.failed_pages.append(
                        FailedPage(
                            url=current_url,
                            error=str(exc)
                        )
                    )

                    logger.exception(
                        "Page request failed: %s",
                        current_url
                    )
                    summary.termination_reason = "page_request_failed"

                    # Cannot discover next page without HTML
                    break

                # Parse products
                try:

                    parse_result = parse_catalog(
                        html=response.text,
                        config=self.config,
                        page_url=current_url
                    )

                    all_products.extend(
                        parse_result.products
                    )

                    summary.product_cards_failed += len(
                        parse_result.failed_cards
                    )

                    summary.failed_products_cards.extend(
                        parse_result.failed_cards
                    )

                    summary.pages_succeeded += 1


                except Exception as exc:

                    summary.pages_failed += 1

                    summary.failed_pages.append(
                        FailedPage(
                            url=current_url,
                            error=f"Page parsing failed: {exc}"
                        )
                    )

                    logger.exception(
                        "Page parsing failed: %s",
                        current_url
                    )

                # Discover next page

                page_url = current_url

                try:

                    next_url = get_next_page_url(
                        html=response.text,
                        current_url=page_url,
                        config=self.config
                    )

                except Exception as exc:

                    summary.pages_failed += 1

                    summary.failed_pages.append(
                        FailedPage(
                            url=page_url,
                            error=f"Pagination failure: {exc}"
                        )
                    )

                    logger.exception(
                        "Pagination failed: %s",
                        page_url
                    )
                    summary.termination_reason = "pagination_failed"

                    break

                if not next_url:

                    pagination_finished = True
                    current_url = None

                else:

                    current_url = next_url

                    time.sleep(
                        self.config.request_delay
                    )
            if summary.termination_reason == "running":
                summary.termination_reason = "completed"
        finally:

            self.client.close()

            summary.completed_at = datetime.now(timezone.utc)

            summary.products_extracted = len(all_products)

            summary.scan_complete = (
                pagination_finished
                and summary.pages_failed == 0
                and summary.product_cards_failed == 0
                and summary.pages_attempted == summary.pages_succeeded
            )

            if summary.pages_failed > 0:

                summary.status = (
                    "partial"
                    if summary.pages_succeeded > 0
                    else "failed"
                )

            elif summary.product_cards_failed > 0:

                summary.status = "completed_with_errors"

            elif summary.scan_complete:

                summary.status = "completed"

            else:

                summary.status = "incomplete"

        logger.info(
            "Scraping execution summary | "
            "Run ID: %s | "
            "Pages attempted: %d | "
            "Pages succeeded: %d | "
            "Pages failed: %d | "
            "Products extracted: %d | "
            "Failed cards: %d | "
            "Status: %s |"
            "Termination reason: %s ",

            run_id,
            summary.pages_attempted,
            summary.pages_succeeded,
            summary.pages_failed,
            summary.products_extracted,
            summary.product_cards_failed,
            summary.status,
            summary.termination_reason
        )

        return ScrapeResult(
            products=all_products,
            summary=summary
        )
