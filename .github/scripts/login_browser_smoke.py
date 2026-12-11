"""Smoke-test the actual guest login, not the Studio sample form."""

import os

from playwright.sync_api import expect, sync_playwright

BASE_URL = os.environ.get("LOGIN_SMOKE_URL", "http://127.0.0.1:8000")

with sync_playwright() as playwright:
	browser = playwright.chromium.launch()
	for width in (320, 768, 1440):
		page = browser.new_page(viewport={"width": width, "height": 900})
		try:
			response = page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded")
			assert response and response.ok, f"Login request failed at {width}px"
			expect(page.locator(".ls-root.ls-portal")).to_be_visible()
			expect(page.locator("#login_email")).to_be_visible()
			expect(page.locator("#login_password")).to_be_visible()
			assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
			page.locator(".for-login a[href='#forgot']").click()
			expect(page.locator("#forgot_email")).to_be_visible()
			expect(page.locator("#login_password")).to_be_hidden()
		finally:
			page.close()
	browser.close()
