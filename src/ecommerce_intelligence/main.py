import csv
import logging

from ecommerce_intelligence.scrapers.catalog_scraper import (
    CatalogScraper
)

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | %(message)s"
    )
)

def main():

    scraper = CatalogScraper(
        start_url="https://books.toscrape.com/",
        request_delay=1.0
    )

    products = scraper.scrape()

    if not products:
        logging.warning("No products extracted.")
        return

    output_file = "data/products.csv"

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=products[0].model_dump().keys(),
        )

        writer.writeheader()

        for product in products:

            writer.writerow(
                product.model_dump(mode="json")
            )

    logging.info(
        "Saved %d products to %s",
        len(products),
        output_file
    )

if __name__ == "__main__":
    main()