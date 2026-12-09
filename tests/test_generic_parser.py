from ecommerce_intelligence.config.config_loader import (
    load_site_config
)
from ecommerce_intelligence.scrapers.generic_parser import (
    parse_catalog
)


def test_books_catalog_parser():

    config = load_site_config(
        "src/ecommerce_intelligence/config/sites/books_to_scrape.yaml"
    )

    html = """
    <article class="product_pod">

        <h3>
            <a title="Test Book" href="test-book_1/index.html">
            </a>
        </h3>

        <p class="price_color">£25.50</p>

        <p class="availability">
            In stock
        </p>

        <p class="star-rating Three"></p>

    </article>
    """

    result = parse_catalog(
        html,
        config,
        "https://books.toscrape.com/"
    )

    assert len(result.products) == 1

    assert result.products[0].product_name == "Test Book"

    assert str(result.products[0].price) == "25.50"

    assert result.products[0].rating == 3

    assert result.products[0].currency == "GBP"

def test_different_website_structure():

    config = load_site_config(
        "tests/fixtures/example_store.yaml"
    )

    html = """
    <div class="product-card">

        <h2 class="product-title">
            Example Product
        </h2>

        <span class="product-price">
            £49.99
        </span>

        <span class="stock-status">
            In stock
        </span>

        <span class="rating Four"></span>

        <a class="product-link" href="/product/1">
            View product
        </a>

    </div>
    """

    result = parse_catalog(
        html,
        config,
        "https://example.com/"
    )

    assert len(result.products) == 1

    assert result.products[0].product_name == "Example Product"

    assert str(result.products[0].price) == "49.99"

    assert result.products[0].rating == 4

    assert result.products[0].source == "example_store"

    assert str(result.products[0].product_url) == (
        "https://example.com/product/1"
    )