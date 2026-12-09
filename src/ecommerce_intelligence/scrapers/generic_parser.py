import re
import logging

from decimal import Decimal
from urllib.parse import urljoin

from pydantic import ValidationError
from dataclasses import dataclass, field

from ecommerce_intelligence.models.product import Product
from ecommerce_intelligence.models.scrape_result import FailedProductCard

from ecommerce_intelligence.models.product import Product
from ecommerce_intelligence.models.site_config import SiteConfig

@dataclass
class CatalogParseResult:
    products: list[Product] = field(default_factory=list)
    failed_cards: list[FailedProductCard] = field(default_factory=list)

logger = logging.getLogger(__name__)


RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}


def transform_value(value, transform: str):

    if value is None:
        raise ValueError("Extracted value is missing")

    if transform == "text":

        if isinstance(value, list):
            return " ".join(value).strip()

        return str(value).strip()

    if transform == "price":

        cleaned = re.sub(
            r"[^0-9.]",
            "",
            str(value)
        )

        if not cleaned:
            raise ValueError(f"Invalid price: {value}")

        return Decimal(cleaned)

    if transform == "star_rating":

        classes = value if isinstance(value, list) else str(value).split()

        rating_class = next(
            (
                item for item in classes
                if item in RATING_MAP
            ),
            None
        )

        if rating_class is None:
            raise ValueError(
                f"Unknown rating class: {value}"
            )

        return RATING_MAP[rating_class]

    raise ValueError(f"Unsupported transform: {transform}")


def parse_product(card, config: SiteConfig, page_url: str):

    extracted_data = {}

    for field_name, field_config in config.fields.items():

        element = card.select_one(field_config.selector)

        if element is None:
            raise ValueError(
                f"Missing element for field: {field_name}"
            )

        if field_config.attribute == "text":

            raw_value = element.get_text(
                " ",
                strip=True
            )

        else:

            raw_value = element.get(
                field_config.attribute
            )

        extracted_data[field_name] = transform_value(
            raw_value,
            field_config.transform
        )

    extracted_data["product_url"] = urljoin(
        page_url,
        extracted_data["product_url"]
    )

    extracted_data["currency"] = config.currency

    extracted_data["source"] = config.site_name

    return Product.model_validate(extracted_data)



def parse_catalog(
    html: str,
    config: SiteConfig,
    page_url: str
) -> CatalogParseResult:

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")

    cards = soup.select(
        config.product_card_selector
    )

    result = CatalogParseResult()

    for index, card in enumerate(cards, start=1):

        try:

            product = parse_product(
                card,
                config,
                page_url
            )

            result.products.append(product)

        except Exception as exc:

            logger.warning(
                "Failed to parse product card %d on %s: %s",
                index,
                page_url,
                exc
            )

            result.failed_cards.append(
                FailedProductCard(
                    page_url=page_url,
                    card_index=index,
                    error=str(exc)
                )
            )

    logger.info(
        "Page parsing completed | "
        "Successful: %d | Failed: %d | Total: %d",
        len(result.products),
        len(result.failed_cards),
        len(cards)
    )

    return result
