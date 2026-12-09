from typing import Literal
from pydantic import BaseModel, Field, HttpUrl

# FieldConfig: Describes how to extract an individual field.
class FieldConfig(BaseModel):
    selector: str
    attribute: str = "text"
    transform: Literal[
        "text",
        "price",
        "star_rating",
    ] = "text"

# PaginationConfig: Describes how to navigate pages.
class PaginationConfig(BaseModel):
    next_selector: str | None = None
    next_attribute: str = "href"
    max_pages: int = Field(default=100, ge=1)

# SiteConfig: Combines all website-specific settings
class SiteConfig(BaseModel):
    site_name: str
    start_url: HttpUrl
    product_card_selector: str
    fields: dict[str, FieldConfig]
    pagination: PaginationConfig
    request_delay: float = Field(default=1.0, ge=0)
    currency: str = "GBP"