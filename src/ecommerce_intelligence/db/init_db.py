from ecommerce_intelligence.db.base import Base
from ecommerce_intelligence.db.session import engine

# Import models so SQLAlchemy registers them.
from ecommerce_intelligence.db.models import (
    ProductRecord,
    ScrapingRun,
    PriceHistory,
)


def create_tables():

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully.")


if __name__ == "__main__":

    create_tables()