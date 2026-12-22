"""Run with the local server running and Playwright Chromium installed."""

from playwright.sync_api import sync_playwright
from shutil import which

base = "http://127.0.0.1:8000"
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which("chromium"))
    tab = browser.new_page()
    tab.set_default_timeout(8000)
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))

    def submit(selector, text):
        tab.fill(selector, text)
        tab.locator(selector).locator("..").locator("button").first.click()

    links = set()
    for width in [1440, 768, 375]:
        tab.set_viewport_size({"width": width, "height": 820})
        tab.goto(base)
        tab.click("main .btn")
        submit("textarea", "it did not work")
        tab.wait_for_url("**/clarify")
        submit("textarea", "I lost my card")
        tab.wait_for_url("**/solution?result=*")
        assert "Lost or stolen card" in tab.inner_text("main")
        tab.click("main .btn")
        submit("textarea", "PIN is 1234")
        tab.wait_for_selector("output:not(:empty)")
        for path in ["/", "/help", "/services", "/about", "/clarify"] + [
            "/services/" + k
            for k in "atm transfers cards security digital payments".split()
        ]:
            assert tab.goto(base + path).ok
            assert tab.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width,
                path,
            )
            links.update(tab.locator("a").evaluate_all("nodes=>nodes.map(a=>a.href)"))
            tab.click("#launch")
            tab.click("#closeChat")
        tab.click("#launch")
        tab.click("#reset")
        for q, expected in [
            ("انت مين", "عن الموقع"),
            ("الكارت", "اختار قسم"),
            ("ضاع", "شوف الخطوات"),
            ("My transfer is pending", "Your solution"),
        ]:
            submit("#conversation input", q)
            tab.locator("#messages a").filter(has_text=expected).last.wait_for()
        tab.locator("#messages a").last.click()
        tab.wait_for_url("**/solution?result=*")
        assert "My transfer is pending" in tab.inner_text("main")
        print(width, "passed", flush=True)
    for href in links:
        assert tab.request.get(href).ok, href
    assert not errors, errors
    print(len(links), "links passed")
