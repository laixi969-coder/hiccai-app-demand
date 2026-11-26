"""Small shared helpers for public JSON requests and consistent result files."""

import http.client
import json
import os
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        with tmp:
            json.dump(value, tmp, ensure_ascii=False, indent=2)
            tmp.write("\n")
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


class Reader:
    def __init__(self):
        self.last_start = 0
        self.deferred = None

    def get(self, url):
        if self.deferred:
            raise OSError(self.deferred)
        for attempt in range(2):
            time.sleep(max(0, 3.2 - (time.monotonic() - self.last_start)))
            self.last_start = time.monotonic()
            request = Request(url, headers={"User-Agent": "AppDemandResearch/1.0", "Accept": "application/json"})
            try:
                with urlopen(request, timeout=18) as response:
                    return json.load(response)
            except HTTPError as exc:
                if exc.code != 429 and not 500 <= exc.code < 600:
                    raise
                wait = exc.headers.get("Retry-After")
                if (wait is not None and (not wait.isdigit() or int(wait) > 20)) or (attempt and exc.code == 429):
                    self.deferred = f"Source deferred after HTTP {exc.code} (Retry-After: {wait or 'unspecified'})"
                    raise OSError(self.deferred) from exc
                if attempt:
                    raise
                if wait is not None:
                    time.sleep(int(wait))
            except (URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
                if attempt:
                    raise OSError(str(exc)) from exc
