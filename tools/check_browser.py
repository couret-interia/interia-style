"""Exercise the published demos with Chromium against the assembled artifact."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import expect, sync_playwright


def check_browser(root):
    handler = partial(SimpleHTTPRequestHandler, directory=root)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            base_url = f"http://127.0.0.1:{server.server_port}"
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE"))
                for width in (320, 390, 1024):
                    context = browser.new_context(
                        base_url=base_url, viewport={"width": width, "height": 850},
                        reduced_motion="reduce",
                    )
                    page = context.new_page()
                    for route in ("/", "/ui/html/demo.html", "/ui/html/design_system_demo.html",
                                  "/ui/html/layout_base.html"):
                        response = page.goto(route)
                        assert response and response.ok, route
                        assert page.evaluate(
                            "document.documentElement.scrollWidth <= window.innerWidth"
                        ), (route, width)
                        if route.endswith(("design_system_demo.html", "layout_base.html")):
                            page.keyboard.press("Tab")
                            skip = page.get_by_role("link", name="Skip to content")
                            expect(skip).to_be_focused()
                            assert skip.bounding_box()["y"] >= 0
                            page.keyboard.press("Enter")
                            expect(page.locator("#main")).to_be_focused()
                            expect(page.locator(".ia-btn").first).to_have_css(
                                "transition-duration", "0s",
                            )
                    context.close()
                    print(f"Verified the four demo routes at {width}px")
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    check_browser(Path(sys.argv[1]).resolve())
