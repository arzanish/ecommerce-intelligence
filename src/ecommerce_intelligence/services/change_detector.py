
# from decimal import Decimal
# from typing import Any
# from datetime import datetime, timezone
# from sqlalchemy import select
# from sqlalchemy.orm import Session

# from ecommerce_intelligence.db.models import (
#     ProductRecord,
#     PriceHistory,
#     ProductChange,
# )


# def normalize_availability(value: str | None) -> str:
#     """Convert common availability descriptions into consistent states."""

#     if not value:
#         return "UNKNOWN"

#     normalized = value.strip().lower()

#     if any(term in normalized for term in (
#         "out of stock",
#         "sold out",
#         "unavailable",
#     )):
#         return "OUT_OF_STOCK"

#     if any(term in normalized for term in (
#         "in stock",
#         "available",
#     )):
#         return "IN_STOCK"

#     return "UNKNOWN"


# def add_change(
#     session: Session,
#     product_id: int,
#     run_id: int,
#     change_type: str,
#     old_value: Any = None,
#     new_value: Any = None,
# ) -> None:
#     """Persist one product change event."""

#     session.add(
#         ProductChange(
#             product_id=product_id,
#             run_id=run_id,
#             change_type=change_type,
#             old_value=str(old_value) if old_value is not None else None,
#             new_value=str(new_value) if new_value is not None else None,
#         )
#     )


# def record_product_observation(
#     session: Session,
#     product: Any,
#     run_id: int,
#     source: str,
# ) -> str:
#     """
#     Compare a scraped product with its stored state.

#     Returns:
#         NEW_PRODUCT, UPDATED_PRODUCT, or UNCHANGED.
#     """

#     # Support common field names from Pydantic product models.
#     data = (
#         product.model_dump()
#         if hasattr(product, "model_dump")
#         else vars(product)
#     )

#     product_name = (
#         data.get("product_name")
#         or data.get("name")
#         or data.get("title")
#     )

#     product_url = data["product_url"]
#     new_price = (
#         Decimal(str(data["price"]))
#         if data.get("price") is not None
#         else None
#     )
#     new_availability = data.get("availability")
#     currency = data.get("currency", "GBP")

#     if not product_name or not product_url:
#         raise ValueError("Product name and product URL are required")

#     existing = session.scalar(
#         select(ProductRecord).where(
#             ProductRecord.source == source,
#             ProductRecord.product_url == product_url,
#         )
#     )

#     # Idempotency: don't create duplicate observations/events for
#     # the same product in the same scraping run.
#     if existing is not None:
#         prior_observation = session.scalar(
#             select(PriceHistory.id).where(
#                 PriceHistory.product_id == existing.id,
#                 PriceHistory.run_id == run_id,
#             )
#         )
#         if prior_observation is not None:
#             return "UNCHANGED"

#     if existing is None:
#         record = ProductRecord(
#             product_name=product_name,
#             price=new_price,
#             currency=currency,
#             availability=new_availability,
#             rating=data.get("rating"),
#             category=data.get("category"),
#             product_url=product_url,
#             source=source,
#             is_active=True,
#             last_seen_run_id=run_id,
#         )
#         session.add(record)
#         session.flush()

#         add_change(
#             session,
#             record.id,
#             run_id,
#             "NEW_PRODUCT",
#             new_value=product_name,
#         )

#         existing = record
#         result = "NEW_PRODUCT"

#     else:
#         result = "UNCHANGED"

#         # A previously inactive product has reappeared.
#         if not existing.is_active:
#             add_change(
#                 session,
#                 existing.id,
#                 run_id,
#                 "RELISTED",
#                 old_value="INACTIVE",
#                 new_value="ACTIVE",
#             )
#             existing.is_active = True
#             result = "UPDATED_PRODUCT"

#         # Price comparison.
#         old_price = (
#             Decimal(str(existing.price))
#             if existing.price is not None
#             else None
#         )

#         if old_price is not None and new_price is not None:
#             if new_price < old_price:
#                 add_change(
#                     session,
#                     existing.id,
#                     run_id,
#                     "PRICE_DECREASE",
#                     old_value=old_price,
#                     new_value=new_price,
#                 )
#                 result = "UPDATED_PRODUCT"

#             elif new_price > old_price:
#                 add_change(
#                     session,
#                     existing.id,
#                     run_id,
#                     "PRICE_INCREASE",
#                     old_value=old_price,
#                     new_value=new_price,
#                 )
#                 result = "UPDATED_PRODUCT"

#         # Stock comparison.
#         old_stock = normalize_availability(existing.availability)
#         new_stock = normalize_availability(new_availability)

#         if old_stock != new_stock:
#             if old_stock == "IN_STOCK" and new_stock == "OUT_OF_STOCK":
#                 add_change(
#                     session,
#                     existing.id,
#                     run_id,
#                     "OUT_OF_STOCK",
#                     old_value=old_stock,
#                     new_value=new_stock,
#                 )
#                 result = "UPDATED_PRODUCT"

#             elif old_stock == "OUT_OF_STOCK" and new_stock == "IN_STOCK":
#                 add_change(
#                     session,
#                     existing.id,
#                     run_id,
#                     "BACK_IN_STOCK",
#                     old_value=old_stock,
#                     new_value=new_stock,
#                 )
#                 result = "UPDATED_PRODUCT"

#         # Refresh the current product state.
#         existing.product_name = product_name
#         existing.price = new_price
#         existing.currency = currency
#         existing.availability = new_availability
#         existing.rating = data.get("rating")
#         existing.category = data.get("category")
#         existing.last_seen_run_id = run_id

#         # Update the last observation timestamp.
#         existing.last_seen_at = datetime.now(timezone.utc)

#     # Preserve every successful observation, even when the price
#     # and availability haven't changed.
#     session.add(
#         PriceHistory(
#             product_id=existing.id,
#             run_id=run_id,
#             price=new_price,
#         )
#     )

#     session.flush()
#     return result


from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ecommerce_intelligence.db.models import (
    ProductRecord,
    PriceHistory,
    ProductChange,
)

import logging

logger = logging.getLogger(__name__)
def normalize_availability(value: str | None) -> str:
    if not value:
        return "UNKNOWN"

    normalized = value.strip().lower()

    if any(term in normalized for term in (
        "out of stock",
        "sold out",
        "unavailable",
    )):
        return "OUT_OF_STOCK"

    if any(term in normalized for term in (
        "in stock",
        "available",
    )):
        return "IN_STOCK"

    return "UNKNOWN"


def add_change(
    session: Session,
    product_id: int,
    run_id: int,
    change_type: str,
    old_value: Any = None,
    new_value: Any = None,
) -> None:

    session.add(
        ProductChange(
            product_id=product_id,
            run_id=run_id,
            change_type=change_type,
            old_value=(
                str(old_value)
                if old_value is not None
                else None
            ),
            new_value=(
                str(new_value)
                if new_value is not None
                else None
            ),
        )
    )


def record_product_observation(
    session: Session,
    product: Any,
    run_id: int,
    source: str,
) -> str:

    data = (
        product.model_dump(mode="json")
        if hasattr(product, "model_dump")
        else vars(product)
    )

    product_name = data["product_name"]
    product_url = str(data["product_url"])

    if data.get("price") is None:
        raise ValueError(
            f"Product price is missing: {product_url}"
        )

    if data.get("availability") is None:
        raise ValueError(
            f"Product availability is missing: {product_url}"
        )

    if data.get("rating") is None:
        raise ValueError(
            f"Product rating is missing: {product_url}"
        )

    new_price = Decimal(str(data["price"]))
    new_availability = data["availability"]
    currency = data["currency"]

    logger.info(
        "Product URL type before DB query: %s",
        type(product_url).__name__
    )

    existing = session.scalar(
        select(ProductRecord).where(
            ProductRecord.source == source,
            ProductRecord.product_url == product_url,
        )
    )

    # Prevent duplicate observations if this product
    # has already been processed in this scraping run.
    if existing is not None:

        prior_observation = session.scalar(
            select(PriceHistory.id).where(
                PriceHistory.product_id == existing.id,
                PriceHistory.run_id == run_id,
            )
        )

        if prior_observation is not None:
            return "UNCHANGED"

    result = "UNCHANGED"

    # ----------------------------------------
    # NEW PRODUCT
    # ----------------------------------------

    if existing is None:

        existing = ProductRecord(
            product_name=product_name,
            price=new_price,
            currency=currency,
            availability=new_availability,
            rating=data["rating"],
            category=data.get("category"),
            product_url=product_url,
            source=source,
            is_active=True,
            last_seen_run_id=run_id,
        )

        session.add(existing)
        session.flush()

        add_change(
            session,
            existing.id,
            run_id,
            "NEW_PRODUCT",
            new_value=product_name,
        )

        result = "NEW_PRODUCT"

    # ----------------------------------------
    # EXISTING PRODUCT
    # ----------------------------------------

    else:

        # Product has returned after being inactive.
        if not existing.is_active:

            add_change(
                session,
                existing.id,
                run_id,
                "RELISTED",
                old_value="INACTIVE",
                new_value="ACTIVE",
            )

            existing.is_active = True
            result = "UPDATED_PRODUCT"

        # PRICE CHANGE DETECTION
        old_price = (
            Decimal(str(existing.price))
            if existing.price is not None
            else None
        )

        if old_price is not None:

            if new_price < old_price:

                add_change(
                    session,
                    existing.id,
                    run_id,
                    "PRICE_DECREASE",
                    old_value=old_price,
                    new_value=new_price,
                )

                result = "UPDATED_PRODUCT"

            elif new_price > old_price:

                add_change(
                    session,
                    existing.id,
                    run_id,
                    "PRICE_INCREASE",
                    old_value=old_price,
                    new_value=new_price,
                )

                result = "UPDATED_PRODUCT"

        # STOCK CHANGE DETECTION
        old_stock = normalize_availability(
            existing.availability
        )

        new_stock = normalize_availability(
            new_availability
        )

        if old_stock != new_stock:

            if (
                old_stock == "IN_STOCK"
                and new_stock == "OUT_OF_STOCK"
            ):

                add_change(
                    session,
                    existing.id,
                    run_id,
                    "OUT_OF_STOCK",
                    old_value=old_stock,
                    new_value=new_stock,
                )

                result = "UPDATED_PRODUCT"

            elif (
                old_stock == "OUT_OF_STOCK"
                and new_stock == "IN_STOCK"
            ):

                add_change(
                    session,
                    existing.id,
                    run_id,
                    "BACK_IN_STOCK",
                    old_value=old_stock,
                    new_value=new_stock,
                )

                result = "UPDATED_PRODUCT"

        # UPDATE CURRENT PRODUCT STATE
        existing.product_name = product_name
        existing.price = new_price
        existing.currency = currency
        existing.availability = new_availability
        existing.rating = data["rating"]
        existing.category = data.get("category")

        # Reset missing counter when product is observed again.
        existing.missing_runs = 0
        existing.last_missing_run_id = None

        existing.last_seen_at = datetime.now(timezone.utc)
        existing.last_seen_run_id = run_id

    # ----------------------------------------
    # PRICE HISTORY
    # ----------------------------------------

    session.add(
        PriceHistory(
            product_id=existing.id,
            run_id=run_id,
            price=new_price,
        )
    )

    session.flush()

    return result
