from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ecommerce_intelligence.models.site_config import SiteConfig


def get_next_page_url(
    html: str,
    current_url: str,
    config: SiteConfig
) -> str | None:

    selector = config.pagination.next_selector

    if not selector:
        return None

    soup = BeautifulSoup(html, "html.parser")

    next_element = soup.select_one(selector)

    if next_element is None:
        return None

    next_url = next_element.get(
        config.pagination.next_attribute
    )

    if not next_url:
        return None

    return urljoin(current_url, next_url)