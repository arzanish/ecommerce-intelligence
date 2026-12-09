
from sqlalchemy import select
from sqlalchemy.orm import Session

from ecommerce_intelligence.db.models import (
    ProductRecord,
    ScrapingRun,
    ProductChange,
)


MISSING_RUN_THRESHOLD = 3


def detect_missing_products(
    session: Session,
    run_id: int,
) -> int:
    """
    Identify products missing from a complete catalogue scan.

    A product is marked inactive after being absent from
    three consecutive complete scans.

    Returns:
        Number of products newly marked as discontinued.
    """

    run = session.get(ScrapingRun, run_id)

    if run is None:
        raise ValueError(f"Scraping run {run_id} does not exist")

    # Never perform missing-product detection on incomplete runs.
    if run.status != "SUCCESS" or not run.scan_complete:
        raise ValueError(
            "Missing-product detection requires a successful, "
            "complete scraping run."
        )

    # Find active products belonging to this source that were
    # not observed in the current run.
    missing_products = session.scalars(
        select(ProductRecord).where(
            ProductRecord.source == run.source,
            ProductRecord.is_active.is_(True),
            ProductRecord.last_seen_run_id != run.id,
        )
    ).all()

    discontinued_count = 0

    for product in missing_products:

        # Ensure a product is counted only once per scraping run.
        if product.last_missing_run_id == run.id:
            continue

        product.missing_runs += 1
        product.last_missing_run_id = run.id

        if product.missing_runs >= MISSING_RUN_THRESHOLD:

            product.is_active = False

            session.add(
                ProductChange(
                    product_id=product.id,
                    run_id=run.id,
                    change_type="DISCONTINUED",
                    old_value="ACTIVE",
                    new_value="INACTIVE",
                )
            )

            discontinued_count += 1

    session.flush()

    return discontinued_count
