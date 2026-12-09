#!/usr/bin/env python3
"""Exercise the assembled materials page in actual Chromium and Firefox engines."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import argparse

from playwright.sync_api import sync_playwright, expect


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def check_page(browser, origin, width):
    context = browser.new_context(viewport={"width": width, "height": 900},
                                  color_scheme="light", reduced_motion="reduce")
    # Keep the smoke test deterministic and independent of third-party resources.
    context.route("**/*", lambda route: route.continue_()
                  if route.request.url.startswith(origin + "/") else route.abort())
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    response = page.goto(origin + "/files/", wait_until="load")
    assert response and response.ok, "Materials page did not load"
    root = page.locator("html")
    expect(root).to_have_attribute("data-materials-view", "pdf")
    grid = page.locator(".materials-grid")
    expect(grid).to_be_visible()
    links = page.locator(".materials-links-card")
    expect(links).to_be_visible()
    assert links.locator("a[href]").count() > 0, "Curated links are missing"
    visible_pdf = page.locator(".materials-list li:not([hidden]) a[data-original-url$='.pdf' i]").first
    expect(visible_pdf).to_be_visible()
    target = visible_pdf.get_attribute("href")
    assert target and not target.lower().endswith(".pdf"), "Short PDF link was not generated"
    response = context.request.get(origin + "/files/" + target)
    assert response.ok and "<iframe" in response.text(), "Short PDF viewer is invalid"

    # Exercise genuine browser DOM and input handling.
    button = page.locator("#materials-view-toggle")
    for _ in range(3):
        button.click()
    expect(root).to_have_attribute("data-materials-view", "all")
    expect(links).to_be_visible()
    for _ in range(3):
        button.click()
    expect(root).to_have_attribute("data-materials-view", "pdf")
    theme = page.locator("#theme-toggle")
    before = root.get_attribute("data-theme")
    theme.click()
    expect(root).to_have_attribute("data-theme", "dark" if before == "light" else "light")
    page.reload(wait_until="load")
    expect(root).to_have_attribute("data-theme", "dark" if before == "light" else "light")

    count = grid.evaluate("el => getComputedStyle(el).columnCount")
    assert count == ("1" if width < 620 else "5"), f"Unexpected CSS column count: {count}"
    flow = page.locator(".materials-group--flow").first
    expect(flow).to_be_visible()
    assert flow.evaluate("el => getComputedStyle(el).breakInside") == "auto"
    if width >= 1000:
        # Force a large card across columns; measure rendered rectangles, not
        # only declared CSS. The added rows exist solely in the test browser.
        columns = flow.evaluate("""el => {
            const list = el.querySelector('.materials-list');
            for (let i = 0; i < 300; i++) {
                const li = document.createElement('li');
                const a = document.createElement('a');
                a.textContent = 'Long test material ' + i;
                a.href = '#';
                li.append(a);
                list.append(li);
            }
            return [...new Set([...el.getClientRects()].filter(r => r.width > 0 && r.height > 0)
                .map(r => Math.round(r.x)))].length;
        }""")
        assert columns >= 2, "Long material card did not fragment into columns"
    assert not errors, "Browser JavaScript errors: " + "; ".join(errors)
    context.close()
    print(f"[PASS] {browser.browser_type.name} {width}px")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    args = parser.parse_args()
    handler = partial(QuietHandler, directory=str(args.site.resolve()))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        origin = f"http://127.0.0.1:{server.server_port}"
        with sync_playwright() as playwright:
            for engine in (playwright.chromium, playwright.firefox):
                with engine.launch(headless=True) as browser:
                    for width in (390, 1440):
                        check_page(browser, origin, width)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
