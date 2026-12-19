"""Runs the crawler in a background thread so admins can start/pause/stop it (FR-15)."""
from __future__ import annotations

import threading

from app.crawler.crawler import Crawler
from app.db import utcnow


class CrawlController:
    def __init__(self):
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._pause = threading.Event()
        self.state = {"running": False, "paused": False, "pages_crawled": 0, "started_at": None, "finished_at": None, "error": None}

    def start(self, max_pages: int | None = None) -> bool:
        if self._thread and self._thread.is_alive():
            return False
        self._stop.clear()
        self._pause.clear()
        self.state.update(running=True, paused=False, pages_crawled=0, started_at=utcnow(), finished_at=None, error=None)

        def target():
            try:
                Crawler(max_pages=max_pages, on_progress=lambda n: self.state.update(pages_crawled=n)).run(self._stop, self._pause)
            except Exception as exc:  # noqa: BLE001
                self.state["error"] = str(exc)
            finally:
                self.state.update(running=False, paused=False, finished_at=utcnow())

        self._thread = threading.Thread(target=target, name="atlas-crawler", daemon=True)
        self._thread.start()
        return True

    def pause(self):
        self._pause.set()
        self.state["paused"] = True

    def resume(self):
        self._pause.clear()
        self.state["paused"] = False

    def stop(self):
        self._stop.set()

    def status(self) -> dict:
        return dict(self.state)


controller = CrawlController()
