from datetime import datetime
from sqlalchemy import Boolean
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    String,
    Integer,
    Numeric,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from ecommerce_intelligence.db.base import Base


class ProductRecord(Base):

    __tablename__ = "products"

    __table_args__ = (
        UniqueConstraint(
            "source",
            "product_url",
            name="uq_product_source_url"
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True
    )

    product_name: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False
    )

    availability: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    rating: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    category: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    product_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    price_history = relationship(
        "PriceHistory",
        back_populates="product"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true"
    )

    last_seen_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("scraping_runs.id"),
        nullable=True
    )

    missing_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False,
    )

    last_missing_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("scraping_runs.id"),
        nullable=True,
    )

class ScrapingRun(Base):

    __tablename__ = "scraping_runs"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    pages_scraped: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    products_found: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    products_saved: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    scan_complete: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
    )

class PriceHistory(Base):

    __tablename__ = "price_history"

    __table_args__ = (
        UniqueConstraint(
            "product_id",
            "run_id",
            name="uq_product_run"
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False
    )

    run_id: Mapped[int] = mapped_column(
        ForeignKey("scraping_runs.id"),
        nullable=False
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    product = relationship(
        "ProductRecord",
        back_populates="price_history"
    )

class ProductChange(Base):

    __tablename__ = "product_changes"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True
    )

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False
    )

    run_id: Mapped[int] = mapped_column(
        ForeignKey("scraping_runs.id"),
        nullable=False
    )

    change_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    old_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    new_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )