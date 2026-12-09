from dataclasses import dataclass , field
from datetime import datetime
from typing import Any

from ecommerce_intelligence.models.product import Product

@dataclass
class FailedPage:
  url: str
  error: str

@dataclass
class FailedProductCard:
  page_url: str
  card_index: int
  error: str

@dataclass
class ScrapeSummary:
  scraping_run_id: str
  started_at: datetime
  completed_at: datetime | None = None
  pages_attempted: int = 0
  pages_succeeded: int = 0
  pages_failed: int = 0
  products_extracted: int = 0
  product_cards_failed: int=0

  failed_pages: list[FailedPage] = field(default_factory=list)
  failed_products_cards: list[FailedProductCard] = field(default_factory=list)

  status: str = "running"
  termination_reason: str = "running"
  scan_complete: bool = False

@dataclass
class ScrapeResult:
  products: list[Product]
  summary: ScrapeSummary