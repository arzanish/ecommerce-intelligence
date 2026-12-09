from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ecommerce_intelligence.db.models import (
    ProductRecord,
    PriceHistory,
)

from ecommerce_intelligence.models.product import Product


def upsert_product(
    session: Session,
    product: Product,
    run_id: int
):

    product_data = {
        "product_name": product.product_name,
        "price": product.price,
        "currency": product.currency,
        "availability": product.availability,
        "rating": product.rating,
        "category": product.category,
        "product_url": str(product.product_url),
        "source": product.source,
    }

    statement = insert(ProductRecord).values(
        **product_data
    )

    statement = statement.on_conflict_do_update(
        index_elements=[
            "source",
            "product_url"
        ],
        set_={
            "product_name": statement.excluded.product_name,
            "price": statement.excluded.price,
            "currency": statement.excluded.currency,
            "availability": statement.excluded.availability,
            "rating": statement.excluded.rating,
            "category": statement.excluded.category,
            "last_seen_at": func.now(),
        }
    ).returning(ProductRecord.id)

    product_id = session.execute(
        statement
    ).scalar_one()

    history_statement = insert(PriceHistory).values(
        product_id=product_id,
        run_id=run_id,
        price=product.price,
    )

    history_statement = history_statement.on_conflict_do_nothing(
        index_elements=[
            "product_id",
            "run_id"
        ]
    )

    session.execute(history_statement)

    return product_id