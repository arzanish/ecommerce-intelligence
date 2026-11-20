import time
import logging

from urllib.parse import urljoin

from ecommerce_intelligence.scrapers.http_client import HTTPClient
from ecommerce_intelligence.scrapers.product_parser import parse_catalog

logger = logging.getLogger(__name__)

class CatalogScraper:

    def __init__(
        self,
        start_url: str,
        request_delay: float = 1.0
    ):

        self.start_url = start_url
        self.request_delay = request_delay
        self.client = HTTPClient()

    def scrape(self):

        current_url = self.start_url

        all_products = []
        visited_urls = set()

        try:

            while current_url:

                if current_url in visited_urls:
                    logger.warning(
                        "Already visited URL: %s",
                        current_url
                    )
                    break

                visited_urls.add(current_url)

                logger.info(
                    "Scraping page: %s",
                    current_url
                )

                response = self.client.get(current_url)

                products = parse_catalog(
                    response.text,
                    current_url
                )

                all_products.extend(products)

                from bs4 import BeautifulSoup

                soup = BeautifulSoup(
                    response.text,
                    "html.parser"
                )

                next_page = soup.select_one(
                    "li.next a"
                )

                if next_page:

                    next_href = next_page["href"]

                    current_url = urljoin(
                        current_url,
                        next_href
                    )

                else:

                    current_url = None

                if current_url:
                    time.sleep(self.request_delay)

        finally:
            self.client.close()

        logger.info(
            "Total products extracted: %d",
            len(all_products)
        )

        return all_products