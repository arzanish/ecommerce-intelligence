import requests

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

class HTTPClient:

    def __init__(self, timeout: int = 15):

        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": (
                "EcommerceIntelligencePortfolio/1.0 "
                "(educational scraping project)"
            )
        })

        self.timeout = timeout

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(
            (requests.Timeout, requests.ConnectionError)
        ),
        reraise=True,
    )
    def get(self, url: str):

        response = self.session.get(
            url,
            timeout=self.timeout
        )

        response.raise_for_status()

        return response

    def close(self):

        self.session.close()