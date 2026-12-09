
from decimal import Decimal
from types import SimpleNamespace

from sqlalchemy import select, func

from ecommerce_intelligence.db.models import (
    ProductRecord,
    ProductChange,
    PriceHistory,
    ScrapingRun,
)

from ecommerce_intelligence.services.change_detector import (
    record_product_observation,
    normalize_availability,
)


def create_run(session, source="books_to_scrape"):
    run = ScrapingRun(
        source=source,
        status="RUNNING",
    )
    session.add(run)
    session.flush()
    return run


def make_product(
    price="29.99",
    availability="In stock (22 available)",
    url="https://example.com/product-1",
):
    return SimpleNamespace(
        product_name="Test Product",
        product_url=url,
        price=Decimal(price),
        currency="GBP",
        availability=availability,
        rating=4,
        category="Fiction",
    )


def get_changes(session, product_id):
    return list(
        session.scalars(
            select(ProductChange).where(
                ProductChange.product_id == product_id
            )
        )
    )


def test_new_product(db_session):
    run = create_run(db_session)

    result = record_product_observation(
        db_session,
        make_product(),
        run.id,
        "books_to_scrape",
    )

    db_session.flush()

    product = db_session.scalar(
        select(ProductRecord).where(
            ProductRecord.product_url
            == "https://example.com/product-1"
        )
    )

    assert result == "NEW_PRODUCT"
    assert product is not None
    assert product.price == Decimal("29.99")

    changes = get_changes(db_session, product.id)

    assert len(changes) == 1
    assert changes[0].change_type == "NEW_PRODUCT"


def test_price_increase(db_session):
    run1 = create_run(db_session)
    run2 = create_run(db_session)

    record_product_observation(
        db_session,
        make_product(price="29.99"),
        run1.id,
        "books_to_scrape",
    )

    result = record_product_observation(
        db_session,
        make_product(price="34.99"),
        run2.id,
        "books_to_scrape",
    )

    db_session.flush()

    product = db_session.scalar(
        select(ProductRecord).where(
            ProductRecord.product_url
            == "https://example.com/product-1"
        )
    )

    changes = get_changes(db_session, product.id)

    assert result == "UPDATED_PRODUCT"
    assert product.price == Decimal("34.99")
    assert any(
        change.change_type == "PRICE_INCREASE"
        for change in changes
    )


def test_price_decrease(db_session):
    run1 = create_run(db_session)
    run2 = create_run(db_session)

    record_product_observation(
        db_session,
        make_product(price="34.99"),
        run1.id,
        "books_to_scrape",
    )

    record_product_observation(
        db_session,
        make_product(price="24.99"),
        run2.id,
        "books_to_scrape",
    )

    db_session.flush()

    product = db_session.scalar(
        select(ProductRecord).where(
            ProductRecord.product_url
            == "https://example.com/product-1"
        )
    )

    changes = get_changes(db_session, product.id)

    assert product.price == Decimal("24.99")
    assert any(
        change.change_type == "PRICE_DECREASE"
        for change in changes
    )


def test_out_of_stock_transition(db_session):
    run1 = create_run(db_session)
    run2 = create_run(db_session)

    record_product_observation(
        db_session,
        make_product(availability="In stock (22 available)"),
        run1.id,
        "books_to_scrape",
    )

    record_product_observation(
        db_session,
        make_product(availability="Out of stock"),
        run2.id,
        "books_to_scrape",
    )

    db_session.flush()

    product = db_session.scalar(
        select(ProductRecord).where(
            ProductRecord.product_url
            == "https://example.com/product-1"
        )
    )

    changes = get_changes(db_session, product.id)

    assert any(
        change.change_type == "OUT_OF_STOCK"
        for change in changes
    )


def test_back_in_stock_transition(db_session):
    run1 = create_run(db_session)
    run2 = create_run(db_session)
    run3 = create_run(db_session)

    record_product_observation(
        db_session,
        make_product(availability="In stock"),
        run1.id,
        "books_to_scrape",
    )

    record_product_observation(
        db_session,
        make_product(availability="Out of stock"),
        run2.id,
        "books_to_scrape",
    )

    record_product_observation(
        db_session,
        make_product(availability="In stock"),
        run3.id,
        "books_to_scrape",
    )

    db_session.flush()

    product = db_session.scalar(
        select(ProductRecord).where(
            ProductRecord.product_url
            == "https://example.com/product-1"
        )
    )

    changes = get_changes(db_session, product.id)

    assert any(
        change.change_type == "BACK_IN_STOCK"
        for change in changes
    )


def test_same_product_same_run_is_not_duplicated(db_session):
    run = create_run(db_session)

    first_result = record_product_observation(
        db_session,
        make_product(),
        run.id,
        "books_to_scrape",
    )

    second_result = record_product_observation(
        db_session,
        make_product(price="39.99"),
        run.id,
        "books_to_scrape",
    )

    db_session.flush()

    history_count = db_session.scalar(
        select(func.count())
        .select_from(PriceHistory)
        .where(PriceHistory.run_id == run.id)
    )

    change_count = db_session.scalar(
        select(func.count())
        .select_from(ProductChange)
        .where(ProductChange.run_id == run.id)
    )

    assert first_result == "NEW_PRODUCT"
    assert second_result == "UNCHANGED"
    assert history_count == 1
    assert change_count == 1


def test_same_price_does_not_create_price_change(db_session):
    run1 = create_run(db_session)
    run2 = create_run(db_session)

    record_product_observation(
        db_session,
        make_product(price="29.99"),
        run1.id,
        "books_to_scrape",
    )

    record_product_observation(
        db_session,
        make_product(price="29.99"),
        run2.id,
        "books_to_scrape",
    )

    db_session.flush()

    product = db_session.scalar(
        select(ProductRecord).where(
            ProductRecord.product_url
            == "https://example.com/product-1"
        )
    )

    changes = get_changes(db_session, product.id)

    assert not any(
        change.change_type in (
            "PRICE_INCREASE",
            "PRICE_DECREASE",
        )
        for change in changes
    )


def test_normalize_availability():
    assert normalize_availability(
        "In stock (22 available)"
    ) == "IN_STOCK"

    assert normalize_availability(
        "Out of stock"
    ) == "OUT_OF_STOCK"

    assert normalize_availability(
        "Sold out"
    ) == "OUT_OF_STOCK"

    assert normalize_availability(
        "Check with seller"
    ) == "UNKNOWN"

# import pytest

# from ecommerce_intelligence.services.change_detector import (
#     normalize_availability,
# )


# @pytest.mark.parametrize(
#     "value, expected",
#     [
#         ("In stock (22 available)", "IN_STOCK"),
#         ("In Stock", "IN_STOCK"),
#         ("Out of stock", "OUT_OF_STOCK"),
#         ("Sold out", "OUT_OF_STOCK"),
#         ("Unavailable", "OUT_OF_STOCK"),
#         ("", "UNKNOWN"),
#         (None, "UNKNOWN"),
#         ("Check with seller", "UNKNOWN"),
#     ],
# )
# def test_normalize_availability(value, expected):
#     assert normalize_availability(value) == expected
