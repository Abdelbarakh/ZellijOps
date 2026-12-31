"""Optional actual Chromium UI smoke and screenshots; pip install playwright first."""
from pathlib import Path
import os
import threading
import urllib.request
from playwright.sync_api import sync_playwright
from app.server import Server

server = Server(("127.0.0.1", 0))
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    if os.environ.get("CAPTURE_SCREENSHOTS") == "1":
        for _ in range(12):
            urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/api/probe", timeout=3).close()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"), args=["--no-sandbox"])
        for name, viewport, scheme in [
            ("desktop", {"width": 1440, "height": 1000}, "light"),
            ("dark", {"width": 1440, "height": 1000}, "dark"),
            ("mobile", {"width": 390, "height": 844}, "light"),
        ]:
            page = browser.new_page(viewport=viewport, color_scheme=scheme)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.get_by_text("Service online", exact=True).wait_for()
            before = server.telemetry.snapshot()["requests"]
            page.get_by_role("button", name="Run service probe").click()
            page.locator(".bar").nth(before).wait_for()
            assert server.telemetry.snapshot()["requests"] > before
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors, errors
            if os.environ.get("CAPTURE_SCREENSHOTS") == "1":
                page.screenshot(path=str(Path("assets")/f"dashboard-{name}.png"), full_page=True)
            page.close()
            print(f"{name}: actual probe, responsive width and JS errors checked")
        browser.close()
finally:
    server.shutdown()
    server.server_close()
