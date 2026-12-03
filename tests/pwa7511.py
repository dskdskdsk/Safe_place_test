from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import time

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


class SlowableHandler(SimpleHTTPRequestHandler):
    slow_index = False

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.slow_index and self.path.split("?", 1)[0] == "/index.html":
            time.sleep(4)
        super().do_GET()


class TestServer(ThreadingHTTPServer):
    daemon_threads = True


server = TestServer(
    ("127.0.0.1", 0),
    partial(SlowableHandler, directory=str(ROOT)),
)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"

try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/usr/bin/chromium",
            headless=True,
            args=["--no-sandbox"],
        )
        context = browser.new_context()
        page = context.new_page()
        page.goto(url)
        expected_version = page.evaluate("APP_VERSION")
        page.evaluate("async () => { await navigator.serviceWorker.ready }")
        page.reload()
        page.wait_for_function("navigator.serviceWorker.controller !== null")

        SlowableHandler.slow_index = True
        started = time.monotonic()
        page.reload(wait_until="domcontentloaded", timeout=1500)
        elapsed = time.monotonic() - started

        assert elapsed < 1.5, f"cached navigation waited for network: {elapsed:.2f}s"
        assert page.evaluate("APP_VERSION") == expected_version

        context.set_offline(True)
        page.reload(wait_until="domcontentloaded", timeout=1500)
        assert page.evaluate("APP_VERSION") == expected_version

        context.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()

print("PASS: cached navigation is immediate with slow or offline network")
