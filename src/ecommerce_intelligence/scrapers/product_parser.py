from decimal import Decimal
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from ecommerce_intelligence.models.product import Product

def parse_product(card, base_url: str) -> Product:

    name = card.h3.a["title"].strip()

    price_text = card.select_one(
        ".price_color"
    ).get_text(strip=True)

    price_text = (
        price_text
        .replace("£", "")
        .replace("Â", "")
        .strip()
    )

    price = Decimal(price_text)

    availability = card.select_one(
        ".availability"
    ).get_text(" ", strip=True)

    rating_element = card.select_one(
        "p.star-rating"
    )

    rating_map = {
        "One": 1,
        "Two": 2,
        "Three": 3,
        "Four": 4,
        "Five": 5,
    }

    rating_class = [
        cls for cls in rating_element["class"]
        if cls != "star-rating"
    ][0]

    rating = rating_map[rating_class]

    relative_url = card.h3.a["href"]

    # product_url = (
    #     "https://books.toscrape.com/catalogue/"
    #     + relative_url.replace("../", "")
    # )
    product_url = urljoin(base_url, relative_url)
    return Product(
        product_name=name,
        price=price,
        currency="GBP",
        availability=availability,
        rating=rating,
        product_url=product_url,
    )

def parse_catalog(html: str, base_url: str):

    soup = BeautifulSoup(html, "html.parser")

    product_cards = soup.select(
        "article.product_pod"
    )

    products = []

    for card in product_cards:

        product = parse_product(card, base_url)

        products.append(product)

    return products