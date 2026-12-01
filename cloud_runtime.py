"""Cloud Run runtime policy. No credentials or operational data are persisted."""
import os
import re
from threading import Lock
from urllib.parse import urlsplit


def hosted():
    return bool(os.environ.get('K_SERVICE'))


def public_origin():
    value = os.environ.get('ASTRA_PUBLIC_ORIGIN', '').rstrip('/')
    try:
        url = urlsplit(value)
        if (url.scheme == 'https' and re.fullmatch(r'[a-z0-9][a-z0-9.-]*\.run\.app', url.netloc)
                and not url.path and not url.query and not url.fragment):
            return value
    except ValueError:
        pass
    return ''


def allowed_origins(port):
    if hosted():
        origin = public_origin()
        return (origin,) if origin else ()
    return (f'http://127.0.0.1:{port}', f'http://localhost:{port}')


def valid_host(host, port):
    return host in tuple(urlsplit(origin).netloc for origin in allowed_origins(port))


class CallBudget:
    """Counts attempted provider requests, including failed requests. Per process only."""
    def __init__(self):
        self.used = 0
        self.lock = Lock()

    def reserve(self):
        if not hosted():
            return
        try:
            limit = int(os.environ.get('ASTRA_MAX_GEMINI_CALLS', '24'))
        except ValueError:
            limit = 0
        if not 0 <= limit <= 100:
            limit = 0
        with self.lock:
            if self.used >= limit:
                raise ValueError('Hosted research allowance reached. Catalog-only planning remains available.')
            self.used += 1


BUDGET = CallBudget()
