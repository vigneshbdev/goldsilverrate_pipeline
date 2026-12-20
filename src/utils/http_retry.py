import time

import requests


# Errors worth retrying: the other side was slow, busy or briefly broken.
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}


def request_with_retry(
    method: str,
    url: str,
    *,
    attempts: int = 3,
    backoff_seconds: float = 5,
    label: str = "request",
    **kwargs,
) -> requests.Response:
    """
    Send an HTTP request, retrying on timeouts, connection errors and
    5xx/429 responses. Waits backoff_seconds, then twice that, and so on.

    Returns the last response (which may still be an error response) so
    callers keep their own error handling. Re-raises the last network
    error if every attempt failed without a response.

    Only use this for requests that are safe to send more than once.
    """
    for attempt in range(1, attempts + 1):
        try:
            response = requests.request(method, url, **kwargs)
        except (requests.Timeout, requests.ConnectionError) as error:
            if attempt == attempts:
                raise
            reason = type(error).__name__
        else:
            if response.status_code not in RETRY_STATUS_CODES or attempt == attempts:
                return response
            reason = f"HTTP {response.status_code}"

        wait = backoff_seconds * (2 ** (attempt - 1))
        print(f"[RETRY       ] {label} failed ({reason}), attempt {attempt}/{attempts}. Retrying in {wait:g}s")
        time.sleep(wait)

    raise AssertionError("unreachable")
