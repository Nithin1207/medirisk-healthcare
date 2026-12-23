import itertools
import time
import httpx
from app.config import API_URL, API_KEY


PAGE_SIZE = 10
MAX_ATTEMPTS = 3
REQUEST_TIMEOUT_SECONDS = 30.0
DELAY_BETWEEN_PAGES_SECONDS = 1
RETRYABLE_STATUS_CODES = {429, 500, 503}


def get_patients():
    all_patients = []

    for page in itertools.count(start=1):
        result = _fetch_page(page)
        patients = result.get("data", [])
        all_patients.extend(patients)

        print(f"Successfully retrieved page {page}: {len(patients)} patients")

        has_next_page = result.get("pagination", {}).get("hasNext", False)
        if not has_next_page:
            return all_patients

        time.sleep(DELAY_BETWEEN_PAGES_SECONDS)


def _fetch_page(page):
    url = f"{API_URL.rstrip('/')}/patients"
    headers = {"x-api-key": API_KEY}
    params = {"page": page, "limit": PAGE_SIZE}

    try:
        response = _get_with_retries(url, headers, params)
    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code
        print(f"API returned HTTP error on page {page}: {status_code}")
        raise
    except httpx.RequestError as error:
        print(f"Unable to communicate with API on page {page}: {error}")
        raise

    return response.json()


def _get_with_retries(url, headers, params):
   
    for attempt in range(1, MAX_ATTEMPTS + 1):
        is_last_attempt = attempt == MAX_ATTEMPTS

        try:
            response = httpx.get(
                url,
                headers=headers,
                params=params,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            return response

        except httpx.HTTPStatusError as error:
            is_retryable = error.response.status_code in RETRYABLE_STATUS_CODES
            if not is_retryable or is_last_attempt:
                raise
            delay = _delay_from_response(error.response, attempt)

        except httpx.RequestError:
            if is_last_attempt:
                raise
            delay = _backoff_delay(attempt)

        print(
            f"Request failed on attempt {attempt}. "
            f"Retrying in {delay} seconds..."
        )
        time.sleep(delay)


def _delay_from_response(response, attempt):
    retry_after = response.headers.get("Retry-After")

    if retry_after:
        try:
            return max(0, float(retry_after))
        except ValueError:
            pass

    return _backoff_delay(attempt)


def _backoff_delay(attempt):
    return 2 ** (attempt - 1)