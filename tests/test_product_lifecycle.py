
from decimal import Decimal
from types import SimpleNamespace

import pytest

from sqlalchemy import select, func

from ecommerce_intelligence.db.models import (
    ProductRecord,
    ProductChange,
    PriceHistory,
    ScrapingRun,
)

from ecommerce_intelligence.services.change_detector import (
    record_product_observation,
)

from ecommerce_intelligence.services.product_lifecycle import (
    detect_missing_products,
)


SOURCE = "books_to_scrape"
PRODUCT_URL = "https://example.com/product-1"


def create_run(session, complete=True):

    run = ScrapingRun(
        source=SOURCE,
        status="SUCCESS" if complete else "PARTIAL",
        scan_complete=complete,
    )

    session.add(run)
    session.flush()

    return run


def make_product():

    return SimpleNamespace(
        product_name="Test Product",
        product_url=PRODUCT_URL,
        price=Decimal("29.99"),
        currency="GBP",
        availability="In stock",
        rating=4,
        category="Fiction",
    )


def create_existing_product(session):

    run = create_run(session)

    record_product_observation(
        session=session,
        product=make_product(),
        run_id=run.id,
        source=SOURCE,
    )

    session.flush()

    product = session.scalar(
        select(ProductRecord).where(
            ProductRecord.source == SOURCE,
            ProductRecord.product_url == PRODUCT_URL,
        )
    )

    return product


def get_product(session):

    return session.scalar(
        select(ProductRecord).where(
            ProductRecord.source == SOURCE,
            ProductRecord.product_url == PRODUCT_URL,
        )
    )


def get_discontinued_events(session, product_id):

    return list(
        session.scalars(
            select(ProductChange).where(
                ProductChange.product_id == product_id,
                ProductChange.change_type == "DISCONTINUED",
            )
        )
    )


def test_first_missing_scan_increments_counter(db_session):

    product = create_existing_product(db_session)

    run = create_run(db_session)

    result = detect_missing_products(
        db_session,
        run.id,
    )

    db_session.flush()

    assert result == 0
    assert product.missing_runs == 1
    assert product.is_active is True


def test_second_missing_scan_keeps_product_active(db_session):

    product = create_existing_product(db_session)

    run1 = create_run(db_session)
    run2 = create_run(db_session)

    detect_missing_products(db_session, run1.id)
    detect_missing_products(db_session, run2.id)

    db_session.flush()

    assert product.missing_runs == 2
    assert product.is_active is True


def test_third_missing_scan_discontinues_product(db_session):

    product = create_existing_product(db_session)

    for _ in range(3):

        run = create_run(db_session)

        detect_missing_products(
            db_session,
            run.id,
        )

    db_session.flush()

    assert product.missing_runs == 3
    assert product.is_active is False

    events = get_discontinued_events(
        db_session,
        product.id,
    )

    assert len(events) == 1
    assert events[0].old_value == "ACTIVE"
    assert events[0].new_value == "INACTIVE"


def test_same_run_does_not_increment_missing_counter_twice(db_session):

    product = create_existing_product(db_session)

    run = create_run(db_session)

    first_result = detect_missing_products(
        db_session,
        run.id,
    )

    second_result = detect_missing_products(
        db_session,
        run.id,
    )

    db_session.flush()

    assert first_result == 0
    assert second_result == 0
    assert product.missing_runs == 1


def test_incomplete_scan_is_rejected(db_session):

    product = create_existing_product(db_session)

    run = create_run(
        db_session,
        complete=False,
    )

    with pytest.raises(ValueError):

        detect_missing_products(
            db_session,
            run.id,
        )

    db_session.flush()

    assert product.missing_runs == 0
    assert product.is_active is True


def test_reappearing_product_is_reactivated(db_session):

    product = create_existing_product(db_session)

    # Three complete scans mark the product inactive.
    for _ in range(3):

        run = create_run(db_session)

        detect_missing_products(
            db_session,
            run.id,
        )

    assert product.is_active is False

    # Product appears again in a new run.
    relisting_run = create_run(db_session)

    result = record_product_observation(
        session=db_session,
        product=make_product(),
        run_id=relisting_run.id,
        source=SOURCE,
    )

    db_session.flush()

    assert result == "UPDATED_PRODUCT"
    assert product.is_active is True
    assert product.missing_runs == 0
    assert product.last_missing_run_id is None

    relisted_events = list(
        db_session.scalars(
            select(ProductChange).where(
                ProductChange.product_id == product.id,
                ProductChange.change_type == "RELISTED",
            )
        )
    )

    assert len(relisted_events) == 1


def test_only_products_from_same_source_are_checked(db_session):

    product = create_existing_product(db_session)

    other_source_run = ScrapingRun(
        source="another_website",
        status="SUCCESS",
        scan_complete=True,
    )

    db_session.add(other_source_run)
    db_session.flush()

    detect_missing_products(
        db_session,
        other_source_run.id,
    )

    db_session.flush()

    assert product.missing_runs == 0
    assert product.is_active is True


def test_discontinued_event_is_not_duplicated(db_session):

    product = create_existing_product(db_session)

    # Reach the discontinuation threshold.
    for _ in range(3):

        run = create_run(db_session)

        detect_missing_products(
            db_session,
            run.id,
        )

    # Further scans should not generate more events.
    for _ in range(2):

        run = create_run(db_session)

        detect_missing_products(
            db_session,
            run.id,
        )

    db_session.flush()

    events = get_discontinued_events(
        db_session,
        product.id,
    )

    assert len(events) == 1
    assert product.is_active is False
