"""Render /a in real browsers with read-only, simulated GitHub responses."""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def check_browser(browser_type, url, decisions, articles):
    browser = browser_type.launch()
    try:
        page = browser.new_page(viewport={"width": 1280, "height": 850})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("https://api.github.com/**", lambda route: route.fulfill(status=200, json=[]))
        page.goto(url)
        page.wait_for_function(
            "count => document.querySelector('#kpi-decisions').textContent === String(count)",
            arg=len(decisions),
        )
        cards = page.locator("#owner-decisions-list .decision-card")
        assert cards.count() == len(decisions)
        assert page.locator("#articles-body .decision-cell").count() == len(decisions)
        page.locator("#f-decision").select_option("decision")
        assert page.locator("#articles-body tr").count() == len({d["articleId"] for d in decisions})
        href = cards.first.locator(".decision-actions a").first.get_attribute("href")
        expected = decisions[0]
        query = parse_qs(urlparse(href).query)
        assert expected["key"] in query["title"][0]
        assert expected["articleId"] in query["body"][0]
        assert "DECISION-RECORD:" in query["body"][0]
        assert expected["context"] in query["body"][0]

        # A newer app-created issue must not supersede the genuine account record.
        receipts = page.evaluate("""decision => decision.choices.slice(0, 2).map((choice, index) => ({
            number: index + 10,
            title: ArticleDecisions.issueTitle(decision, choice),
            body: ArticleDecisions.issueBody(decision, choice),
            user: { login: 'MatPomGit', id: 33669232 },
            author_association: 'OWNER',
            created_at: '2026-12-27T00:00:00Z',
            performed_via_github_app: index ? {slug: 'chatgpt-codex-connector'} : null
        }))""", expected)
        page.unroute("https://api.github.com/**")
        page.route("https://api.github.com/**", lambda route: route.fulfill(status=200, json=receipts))
        page.locator("#refresh-decisions").click()
        page.wait_for_function(
            "count => document.querySelector('#kpi-decisions').textContent === String(count)",
            arg=len(decisions) - 1,
        )
        recorded = page.locator("#owner-decisions-list .decision-state.recorded")
        assert recorded.count() == 1
        assert "Issue #10" in recorded.inner_text()
        assert "Issue #11" not in recorded.inner_text()

        page.unroute("https://api.github.com/**")
        page.route("https://api.github.com/**", lambda route: route.fulfill(status=403, json={}))
        page.locator("#refresh-decisions").click()
        page.wait_for_function("document.querySelector('#decision-readback').textContent.includes('Nie udało')")
        assert page.locator("#kpi-decisions").inner_text() == "—"

        page.set_viewport_size({"width": 375, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert cards.first.locator(".decision-actions a").first.is_visible()

        # Independent catalog changes must not suppress all other decision cards.
        stale_article = expected["articleId"]
        remaining = [a for a in articles if a["id"] != stale_article]
        valid = [d for d in decisions if d["articleId"] != stale_article]
        page.unroute("https://api.github.com/**")
        page.route("https://api.github.com/**", lambda route: route.fulfill(status=200, json=[]))
        page.route("**/docs/data/in-progress.json", lambda route: route.fulfill(status=200, json=remaining))
        page.reload()
        page.wait_for_function(
            "count => document.querySelector('#kpi-decisions').textContent === String(count)",
            arg=len(valid),
        )
        assert page.locator("#decision-data-warning").is_visible()
        assert "Pominięto" in page.locator("#decision-data-warning").inner_text()
        assert cards.count() == len(valid)
        assert page.locator("#refresh-decisions").is_enabled()
        assert not errors, errors
    finally:
        browser.close()


def check_pairing(browser_type, url):
    browser = browser_type.launch()
    try:
        page = browser.new_page(viewport={"width": 375, "height": 800})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("https://api.github.com/**", lambda route: route.fulfill(status=200, json=[]))
        # Simulate the browser push service, never create a live subscription.
        # WebCrypto still generates the real-format ephemeral VAPID key pair.
        page.add_init_script("""
          let subscription = null;
          let copied = '';
          const registration = {
            scope: location.origin + '/a/',
            pushManager: {
              getSubscription: async () => subscription,
              subscribe: async options => {
                if (!options.userVisibleOnly || options.applicationServerKey.byteLength !== 65)
                  throw Error('bad key');
                subscription = {
                  toJSON: () => ({endpoint: 'https://fcm.googleapis.com/fcm/send/fixture',
                    keys: {auth: 'fixture', p256dh: 'fixture'}}),
                  unsubscribe: async () => { subscription = null; return true; }
                };
                return subscription;
              }
            }
          };
          const notification = { permission: 'default',
            requestPermission: async () => { notification.permission='granted'; return 'granted'; }};
          Object.defineProperty(window, 'Notification', {value: notification});
          Object.defineProperty(window, 'PushManager', {value: class {}});
          Object.defineProperty(navigator, 'serviceWorker', {value: {
            register: async () => registration, ready: Promise.resolve(registration)
          }});
          Object.defineProperty(navigator, 'clipboard', {value: {
            writeText: async text => { copied = text; }
          }});
          window.verifyCopiedConfig = () => {
            const config = JSON.parse(copied);
            return config.privateKey.length === 43 && config.publicKey.length === 87 &&
              config.subscription.endpoint.endsWith('/fixture');
          };
        """)
        page.goto(url)
        page.locator("#push-panel summary").click()
        page.locator("#push-pair").click()
        page.locator("#push-setup").wait_for(state="visible")
        page.locator("#push-copy").click()
        page.wait_for_function("document.querySelector('#push-state').textContent.includes('Skopiowano')")
        assert page.evaluate("window.verifyCopiedConfig()")
        assert page.locator("#push-disable").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator("#push-disable").click()
        page.locator("#push-setup").wait_for(state="hidden")
        page.wait_for_function("document.querySelector('#push-state').textContent.includes('Subskrypcja usunięta')")
        assert not errors, errors
    finally:
        browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    site = parser.parse_args().site.resolve()
    decisions = json.loads((site / "a/status.json").read_text(encoding="utf-8"))["ownerDecisions"]
    articles = json.loads((site / "docs/data/in-progress.json").read_text(encoding="utf-8"))
    handler = partial(QuietHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/a/"
        with sync_playwright() as pw:
            for browser_type in (pw.chromium, pw.firefox):
                check_browser(browser_type, url, decisions, articles)
                print(f"{browser_type.name}: dashboard decisions PASS")
                check_pairing(browser_type, url)
                print(f"{browser_type.name}: simulated phone pairing PASS")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
