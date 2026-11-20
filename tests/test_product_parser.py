from decimal import Decimal

from ecommerce_intelligence.models.product import Product


def test_product_validation():

    product = Product(
        product_name="Test Book",
        price=Decimal("25.50"),
        currency="GBP",
        availability="In stock",
        rating=4,
        product_url="https://example.com/book",
    )

    assert product.product_name == "Test Book"

    assert product.price == Decimal("25.50")

    assert product.rating == 4


def test_invalid_rating():

    from pydantic import ValidationError
    import pytest

    with pytest.raises(ValidationError):

        Product(
            product_name="Test Book",
            price=Decimal("25.50"),
            availability="In stock",
            rating=8,
            product_url="https://example.com/book",
        )