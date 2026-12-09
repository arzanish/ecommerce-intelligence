import logging

from datetime import datetime, timezone

from ecommerce_intelligence.config.config_loader import (
    load_site_config
)

from ecommerce_intelligence.scrapers.catalog_scraper import (
    CatalogScraper
)

from ecommerce_intelligence.db.session import SessionLocal

from ecommerce_intelligence.db.models import ScrapingRun

from ecommerce_intelligence.repositories.product_repository import (
    upsert_product
)
from ecommerce_intelligence.services.change_detector import (
    record_product_observation
)

from ecommerce_intelligence.services.product_lifecycle import (
    detect_missing_products,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def main():

    config_path = (
        "src/ecommerce_intelligence/config/sites/"
        "books_to_scrape.yaml"
    )

    config = load_site_config(config_path)

    scraper = CatalogScraper(config)

    # Create an audit record before scraping.

    with SessionLocal() as session:

        run = ScrapingRun(
            source=config.site_name,
            status="RUNNING"
        )

        session.add(run)

        session.commit()

        session.refresh(run)

        run_id = run.id

    try:

        # Run the scraper.
        scrape_result = scraper.scrape()

        # Extract products from the ScrapeResult object.
        products = scrape_result.products

        # Save all products in a single transaction.

        with SessionLocal() as session:

            with session.begin():

                saved_count = 0

                for product in products:

                    # upsert_product(
                    #     session=session,
                    #     product=product,
                    #     run_id=run_id
                    # )
                    result = record_product_observation(
                                            session=session,
                                            product=product,
                                            run_id=run_id,
                                            source=config.site_name
                                        )


                    if result != "UNCHANGED":
                        saved_count += 1

                    logging.debug(
                        "Product %s: %s",
                        product.product_name,
                        result
                    )
                run = session.get(
                    ScrapingRun,
                    run_id
                )

                # run.status = "SUCCESS"
                run.scan_complete = scrape_result.summary.scan_complete


                if scrape_result.summary.scan_complete:
                    run.status = "SUCCESS"
                elif scrape_result.summary.status == "failed":
                    run.status = "FAILED"
                else:
                    run.status = "PARTIAL"

                run.finished_at = datetime.now(
                    timezone.utc
                )
                run.pages_scraped = scrape_result.summary.pages_succeeded
                run.products_found = scrape_result.summary.products_extracted
                run.products_saved = saved_count

                discontinued_count = 0

                if run.scan_complete and run.status == "SUCCESS":
                    discontinued_count = detect_missing_products(
                        session=session,
                        run_id=run_id,
                    )

                logging.info(
                    "Products newly discontinued: %d",
                    discontinued_count,
                )
        logging.info(
            "Run %s completed. Products saved: %s",
            run_id,
            saved_count
        )

    except Exception as exc:

        logging.exception(
            "Scraping run %s failed",
            run_id
        )

        with SessionLocal() as session:

            with session.begin():

                run = session.get(
                    ScrapingRun,
                    run_id
                )

                run.status = "FAILED"

                run.finished_at = datetime.now(
                    timezone.utc
                )

                run.error_message = str(exc)

        raise


if __name__ == "__main__":

    main()

# import csv
# import logging

# from pathlib import Path

# from ecommerce_intelligence.config.config_loader import (
#     load_site_config
# )

# from ecommerce_intelligence.scrapers.catalog_scraper import (
#     CatalogScraper
# )


# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s | %(levelname)s | %(message)s"
# )


# def main():

#     # project_root = Path(__file__).resolve().parents[3]
#     project_root = Path(__file__).resolve().parents[2]

#     config_path = (
#         Path(__file__).parent
#         / "config"
#         / "sites"
#         / "books_to_scrape.yaml"
#     )

#     config = load_site_config(str(config_path))

#     scraper = CatalogScraper(config)

#     result = scraper.scrape()

#     products = result.products
#     summary = result.summary


#     logging.info("========== SCRAPING SUMMARY ==========")

#     logging.info("Run ID: %s", summary.scraping_run_id)
#     logging.info("Status: %s", summary.status)

#     logging.info("Started: %s", summary.started_at)
#     logging.info("Completed: %s", summary.completed_at)

#     logging.info("Pages attempted: %d", summary.pages_attempted)
#     logging.info("Pages succeeded: %d", summary.pages_succeeded)
#     logging.info("Pages failed: %d", summary.pages_failed)

#     logging.info("Products extracted: %d", summary.products_extracted)
#     logging.info("Failed product cards: %d", summary.product_cards_failed)

#     if summary.failed_pages:

#         logging.warning("========== FAILED PAGES ==========")

#         for failure in summary.failed_pages:

#             logging.warning(
#                 "URL: %s | Error: %s",
#                 failure.url,
#                 failure.error
#             )

#     if summary.failed_product_cards:

#         logging.warning("========== FAILED PRODUCT CARDS ==========")

#         for failure in summary.failed_product_cards:

#             logging.warning(
#                 "Page: %s | Card: %d | Error: %s",
#                 failure.page_url,
#                 failure.card_index,
#                 failure.error
#             )

#     if not products:

#         logging.warning("No products extracted.")

#         return



# if __name__ == "__main__":

#     main()