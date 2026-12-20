# SPDX-License-Identifier: AGPL-3.0-or-later
"""A loopback HTTP server that answers the slice of OpenObserve's Prometheus API the SMART sync reads.

It listens on 127.0.0.1 only, so the sync tests exercise the real HTTP client without contacting any outside system."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlparse

if TYPE_CHECKING:
    from types import TracebackType
    from typing import Self


class _Server(ThreadingHTTPServer):
    results: dict[str, list[dict[str, Any]]]
    error: str | None
    requests: list[tuple[str, str | None]]


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        server = self.server
        assert isinstance(server, _Server)
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)["query"][0]
        server.requests.append((parsed.path, self.headers.get("Authorization")))
        if server.error is not None:
            body: dict[str, Any] = {"status": "error", "error": server.error}
        else:
            body = {"status": "success", "data": {"result": server.results.get(query, [])}}
        payload = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: Any) -> None:
        return None


class FakeOpenObserve:
    """Serve ``results`` (series name -> instant-query samples), or answer every query with ``error``."""

    def __init__(self, results: dict[str, list[dict[str, Any]]] | None = None, error: str | None = None) -> None:
        self._server = _Server(("127.0.0.1", 0), _Handler)
        self._server.results = results or {}
        self._server.error = error
        self._server.requests = []
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    @property
    def requests(self) -> list[tuple[str, str | None]]:
        """The (path, Authorization header) of each request received, in order."""
        return self._server.requests

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()
