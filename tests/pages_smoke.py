"""Browser smoke test for static Pages edition; requires Playwright."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import os
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=srv.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
        for width, scheme in [(1440, 'light'), (1440, 'dark'), (390, 'light')]:
            page = browser.new_page(viewport={'width': width, 'height': 1000}, color_scheme=scheme)
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{srv.server_port}/demo/')
            page.locator('#probe').click()
            page.wait_for_function("document.querySelector('#requests').textContent==='1'")
            assert page.locator('#status').inner_text() == '200'
            page.locator('#deploy').click()
            assert 'ImagePullBackOff' in page.locator('#release').inner_text()
            page.locator('#rollback').click()
            assert 'healthy' in page.locator('#release').inner_text()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            if width == 1440 and scheme == 'dark' and os.environ.get('CAPTURE_SCREENSHOTS') == '1':
                page.screenshot(path=root/'demo/preview.png')
            page.route('**/health.json', lambda r: r.fulfill(status=503, content_type='application/json', body='{}'))
            page.locator('#probe').click()
            page.wait_for_function("document.querySelector('#requests').textContent==='2'")
            assert page.locator('#errors').inner_text() == '1'
            page.locator('#reset').click()
            assert page.locator('#requests').inner_text() == '0'
            assert not errors, errors
            page.close()
            print(width, scheme, 'PASS: HTTP probe, simulated failure/rollback, 503 handling, reset, layout')
        browser.close()
finally:
    srv.shutdown()
    srv.server_close()
