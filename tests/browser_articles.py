"""Check that the public dashboard is a plain link, never a data source."""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    site = parser.parse_args().site.resolve()
    # Do not publish even a direct link to former JSON or push source.
    for path in ("a/status.json", "a/push.js", "a/sw.js", "docs/assets/js/article-decisions.js"):
        assert not (site / path).exists(), path
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            for browser_type in (pw.chromium, pw.firefox):
                browser = browser_type.launch()
                try:
                    page = browser.new_page(viewport={"width": 375, "height": 800})
                    requests = []
                    page.on("request", lambda request: requests.append(request.url))
                    page.goto(f"http://127.0.0.1:{server.server_port}/a/")
                    assert page.locator("h1").inner_text() == "Panel prywatny"
                    assert not page.locator("#open-dashboard").is_visible()
                    page.locator("#endpoint").fill("https://example.invalid:8444/a/")
                    page.locator("#private-address button").click()
                    assert not page.locator("#open-dashboard").is_visible()
                    page.locator("#endpoint").fill("https://fixture.example.ts.net:8444/a/")
                    page.locator("#private-address button").click()
                    assert page.locator("#open-dashboard").get_attribute("href") == (
                        "https://fixture.example.ts.net:8444/a/"
                    )
                    page.reload()
                    assert page.locator("#open-dashboard").is_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    assert not any("status.json" in url or "api.github.com" in url for url in requests)
                    print(f"{browser_type.name}: private dashboard landing PASS")
                finally:
                    browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
