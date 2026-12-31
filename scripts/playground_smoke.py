"""Headless browser regression test for docs/index.html, with no network backend."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    demo = Path(__file__).resolve().parents[1] / "docs" / "index.html"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, **(
            {"executable_path": os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {}))
        page = browser.new_page(viewport={"width": 1360, "height": 920})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(demo.as_uri())
        assert page.locator("#count").inner_text() == "42"
        assert page.locator("#page").inner_text() == "1 / 6"
        page.locator("#next").click()
        assert page.locator("#page").inner_text() == "2 / 6"
        page.locator("#filter").select_option("network")
        assert page.locator("#count").inner_text() == "12"
        page.locator("#filter").select_option("")
        page.locator("#query").fill("gateway timeout")
        assert page.locator("#count").inner_text() == "6"
        page.locator("#query").fill("zzzzzzunmatched")
        assert page.locator("#count").inner_text() == "0"
        assert "No matching records" in page.locator("#rows").inner_text()
        page.locator("#query").fill("")
        page.locator("#new").click()
        page.locator("#field-title").fill("Playground test")
        page.locator("#field-team").select_option("operations")
        page.locator("#field-hours").fill("7")
        page.get_by_role("button", name="Save").click()
        assert page.locator("#count").inner_text() == "43"
        page.locator("#filter").select_option("operations")
        assert page.locator("#count").inner_text() == "1"
        assert page.locator("#sum").inner_text() == "7 h"
        page.get_by_role("button", name="Edit", exact=True).click()
        page.locator("#field-hours").fill("9")
        page.get_by_role("button", name="Save").click()
        assert page.locator("#sum").inner_text() == "9 h"
        assert "r2" in page.locator("#rows").inner_text()
        page.get_by_role("button", name="Delete", exact=True).click()
        assert page.locator("#count").inner_text() == "0"
        page.locator("#showDeleted").click()
        assert page.locator("#count").inner_text() == "1"
        assert "r3" in page.locator("#rows").inner_text()
        page.get_by_role("button", name="Restore", exact=True).click()
        assert page.locator("#count").inner_text() == "0"
        page.locator("#showDeleted").click()
        assert page.locator("#count").inner_text() == "1"
        assert "r4" in page.locator("#rows").inner_text()
        assert "Restored" in page.locator("#audit").inner_text()
        page.locator("#collection").select_option("assets")
        assert page.locator("#count").inner_text() == "12"
        assert page.locator("#sumLabel").inner_text() == "Total cost"
        page.locator("#new").click()
        page.locator("#field-label").fill("Playground asset")
        page.locator("#field-cost").fill("123")
        page.get_by_role("button", name="Save").click()
        assert page.locator("#count").inner_text() == "13"
        page.locator("#reset").click()
        assert page.locator("#count").inner_text() == "12"
        page.locator("#collection").select_option("tickets")
        assert page.locator("#count").inner_text() == "42"
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not errors, errors
        browser.close()
    print("Browser playground passed: filters, pagination, no-match, create/edit, analytics, delete/restore, collection switch, reset and mobile layout.")


if __name__ == "__main__":
    main()
