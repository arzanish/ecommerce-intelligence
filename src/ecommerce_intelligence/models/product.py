from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class Product(BaseModel):

    product_name: str = Field(min_length=1)

    price: Decimal = Field(ge=0)

    currency: str = "GBP"

    availability: str

    rating: int = Field(ge=1, le=5)

    category: str | None = None

    product_url: HttpUrl

    source: str = "books.toscrape.com"