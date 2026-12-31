"""Integration smoke test of *this local app* and reproducible documentation screenshot.
Requires playwright and a local Chromium browser. Uses synthetic records, temporary DB/key.
"""
from pathlib import Path
import os,sys,tempfile,threading,time,socket
from urllib.request import urlopen
import uvicorn
from playwright.sync_api import sync_playwright
from schemaharbor.store import Store
from schemaharbor.access import Access
from schemaharbor.demo import seed
from schemaharbor.api import build_app
def main():
    with tempfile.TemporaryDirectory() as temp:
        store=Store(Path(temp)/"preview.db")
        seed(store,1000)
        import secrets
        key=secrets.token_urlsafe(32)
        access=Access([dict(key=key,tenant="demo",subject="screenshot-fixture",role="reader")])
        app=build_app(store,access,Path("build/rank").resolve())
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        config=uvicorn.Config(app,host="127.0.0.1",port=port,log_level="error")
        server=uvicorn.Server(config)
        thread=threading.Thread(target=server.run,daemon=True);thread.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            if not server.started:raise RuntimeError("server failed")
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True, **({"executable_path":os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {}))
                page=browser.new_page(viewport={"width":1440,"height":1040},device_scale_factor=1)
                page.goto(f"http://127.0.0.1:{port}/")
                page.locator("#token").fill(key)
                page.locator("#connect").click()
                page.wait_for_function("document.getElementById('total').textContent === '1,000'")
                page.locator("#collection").select_option("assets")
                page.wait_for_function("document.getElementById('total').textContent === '200'")
                page.locator("#collection").select_option("tickets")
                page.wait_for_function("document.getElementById('total').textContent === '1,000'")
                page.locator("#query").fill("gateway timeout")
                page.locator("#search").click()
                page.wait_for_function("document.getElementById('hits').textContent.includes('CPP')")
                assert "Gateway" in page.locator("#hits").inner_text()
                assert page.locator("#body tr").count()==20
                assert "private@example" not in page.locator("body").inner_text()
                page.screenshot(path="docs/images/dashboard.png",full_page=False)
                old=page.locator("#body tr:first-child td:first-child").inner_text()
                page.locator("#next").click()
                page.wait_for_function("old => document.querySelector('#body tr:first-child td:first-child')?.textContent !== old",arg=old)
                assert page.locator("#body tr").count()==20
                browser.close()
                print("Browser smoke test passed: connected, aggregate, native search, model switch, pagination.")
        finally:
            server.should_exit=True;thread.join(timeout=5)
if __name__=="__main__":main()
