"""Smoke-test furniture fixtures through the unchanged RoomCraft UI."""

from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    output = ROOT / "docs/screenshots/local-furniture"
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
            headless=True,
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors: list[str] = []
        requests: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "request",
            lambda request: (
                requests.append(request.url)
                if urlparse(request.url).path.startswith("/api/")
                else None
            ),
        )
        page.route("https://**", lambda route: route.abort())
        page.goto("http://127.0.0.1:5173")
        page.get_by_role("button", name="Create my room", exact=True).click()
        for name in ["Continue to photos", "Continue to ideas"]:
            page.get_by_role("button", name=name, exact=True).click()
        page.locator("input[type=number]").fill("1200")
        page.get_by_role("button", name="See furniture picks", exact=True).click()
        page.wait_for_load_state("networkidle")
        assert page.locator(".pick-card").count() == 2
        assert page.locator(".pick-card img").evaluate_all(
            "(images) => images.every(image => image.complete && image.naturalWidth > 0)"
        )
        page.get_by_role("button", name="Like · POÄNG - Lounge chair", exact=True).click()
        page.screenshot(path=str(output / "picks.png"), full_page=True)
        page.get_by_role("button", name="Start furnishing", exact=True).click()
        page.wait_for_load_state("networkidle")
        assert page.locator(".studio-product").count() == 16
        page.wait_for_function(
            'Array.from(document.querySelectorAll(".studio-product img"))'
            ".every(image => image.complete && image.naturalWidth > 0)"
        )
        page.get_by_role("article", name="POÄNG - Lounge chair", exact=True).get_by_role(
            "button", name="Add to plan", exact=True
        ).click()
        assert page.locator(".studio-plan-item").count() == 1
        page.locator(".surface canvas").focus()
        for _ in range(10):
            page.locator(".surface canvas").press("ArrowRight")
            page.locator(".surface canvas").press("ArrowDown")
        page.get_by_role("button", name="Rotate POÄNG - Lounge chair right", exact=True).click()
        assert page.locator(".studio-rotation output").inner_text() == "90°"
        page.get_by_role("button", name="Add to plan", exact=True).click()
        page.get_by_role("article", name="NEIDEN - Bed frame", exact=True).get_by_role(
            "button", name="Add to plan", exact=True
        ).click()
        assert page.locator(".studio-plan-item").count() == 2
        page.screenshot(path=str(output / "furniture.png"), full_page=True)
        page.get_by_role("button", name="Review my room", exact=True).click()
        page.get_by_role("button", name="Back", exact=True).click()
        page.get_by_role("button", name="In plan 2", exact=True).click()
        assert page.locator(".studio-plan-item").count() == 2
        page.set_viewport_size({"width": 390, "height": 844})
        assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
        page.screenshot(path=str(output / "mobile.png"), full_page=True)
        assert not requests, requests
        assert not errors, errors
        browser.close()
        print(
            "PASS: unchanged journey; 16 offline photos; Like; add chair and b"
            "ed; rotate; Review and back preserve selection; mobile fits; no A"
            "PI calls or page errors."
        )


if __name__ == "__main__":
    main()
