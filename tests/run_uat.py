"""Run the scripted UAT cases in docs/uat_test_plan.md against a running dashboard.

    pip install -r requirements-dev.txt
    python -m playwright install chromium
    streamlit run app.py                  (in a second terminal)
    python tests/run_uat.py
"""
import argparse
import io
import re
import sys

import pandas as pd
from playwright.sync_api import expect, sync_playwright

MISSING = "Not recorded"
INVENTORY_BUTTON = "Download filtered inventory (CSV)"
GAPS_BUTTON = "Download follow-up list (CSV)"


def check(actual, expected, what):
    if actual != expected:
        raise AssertionError(f"{what}: expected {expected!r}, got {actual!r}")


def settle(page):
    """Wait for Streamlit to finish redrawing."""
    page.wait_for_timeout(700)
    expect(page.get_by_test_id("stStatusWidget")).to_have_count(0, timeout=30000)
    page.wait_for_timeout(500)


def metric(page, label):
    tile = page.get_by_test_id("stMetric").filter(has_text=label)
    return tile.get_by_test_id("stMetricValue").inner_text().strip()


def expect_count(page, count):
    check(metric(page, "Applications"), f"{count} of 60", "Applications")
    return f"{count} of 60 shown"


def choose(page, label, *values):
    box = page.get_by_test_id("stMultiSelect").filter(
        has=page.get_by_text(label, exact=True))
    for value in values:
        box.locator("input").click()
        # Long lists only draw visible options, so type to bring it into view.
        box.locator("input").fill(value)
        page.get_by_role("option", name=value, exact=True).click()
        settle(page)
        page.keyboard.press("Escape")


def search(page, text):
    box = page.get_by_label("Search name or purpose")
    box.fill(text)
    box.press("Enter")
    settle(page)


def download(page, button):
    with page.expect_download() as info:
        page.get_by_role("button", name=button).click()
    content = open(info.value.path(), encoding="utf-8").read()
    return pd.read_csv(io.StringIO(content), dtype=str, keep_default_na=False)


def open_gaps(page):
    page.get_by_role("tab", name="Data gaps").click()
    settle(page)


def chart_table(page, position):
    expander = page.get_by_test_id("stExpander").nth(position)
    expander.get_by_text("View as table").click()
    settle(page)
    rows = expander.locator("table tbody tr")
    expect(rows.first).to_be_attached()
    result = {}
    for row in rows.all():
        cells = [c.strip() for c in row.locator("td").all_text_contents()]
        result[cells[-2]] = int(cells[-1])
    return result


def tc01(page):
    expect(page.get_by_role("heading", name="Application Portfolio Dashboard")).to_be_visible()
    expect(page.get_by_text("are synthetic")).to_be_visible()
    check(page.get_by_test_id("stException").count(), 0, "Error boxes")
    return "Title and notice shown, no errors"


def tc02(page):
    labels = ["Applications", "Average completeness", "Needing follow-up", "Missing an owner"]
    values = [metric(page, label) for label in labels]
    check(values, ["60 of 60", "95.2%", "49", "8"], "Headline figures")
    return ", ".join(values)


def tc03(page):
    names = download(page, INVENTORY_BUTTON)["name"]
    unique = names.str.lower().str.split().str.join(" ").nunique()
    check((len(names), unique), (60, 60), "Rows and unique names")
    return "60 rows, 60 unique names"


def chart_case(position, expected):
    def run(page):
        actual = chart_table(page, position)
        check(actual, expected, "Chart table")
        return ", ".join(f"{k} {v}" for k, v in actual.items())
    return run


def tc07(page):
    chart = page.get_by_test_id("stVegaLiteChart").first
    chart.scroll_into_view_if_needed()
    area = chart.bounding_box()
    # Production is the third of five bars. Hover near the start of that bar.
    page.mouse.move(area["x"] + area["width"] * 0.45, area["y"] + area["height"] * 0.5)
    tooltip = page.locator("#vg-tooltip-element")
    expect(tooltip).to_contain_text("Production", timeout=5000)
    expect(tooltip).to_contain_text("41")
    return "Tooltip shows Production, 41"


def tc08(page):
    choose(page, "Lifecycle status", "Production")
    result = expect_count(page, 41)
    check(set(download(page, INVENTORY_BUTTON)["lifecycle_status"]), {"Production"}, "Values")
    return result + ", all Production"


def tc09(page):
    choose(page, "Lifecycle status", "Production")
    choose(page, "Support status", "Unsupported")
    result = expect_count(page, 9)
    rows = download(page, INVENTORY_BUTTON)
    pairs = set(zip(rows["lifecycle_status"], rows["support_status"]))
    check(pairs, {("Production", "Unsupported")}, "Values")
    return result + ", all match both"


def tc10(page):
    choose(page, "Hosting", "Cloud", "Hybrid")
    return expect_count(page, 18)


def tc11(page):
    choose(page, "Data classification", MISSING)
    return expect_count(page, 7)


def tc12(page):
    search(page, "PAYCALC")
    return expect_count(page, 1)


def tc13(page):
    search(page, "(")
    expect(page.get_by_text("No applications match these filters")).to_be_visible()
    check(page.get_by_test_id("stException").count(), 0, "Error boxes")
    return "No-match message shown, no errors"


def tc14(page):
    search(page, "payroll")
    expect_count(page, 1)
    search(page, "")
    expect_count(page, 60)
    return "1 of 60, then 60 of 60"


def tc15(page):
    page.get_by_text("Only apps needing follow-up").click()
    settle(page)
    return expect_count(page, 49)


def tc16(page):
    upper = page.get_by_role("slider").nth(1)
    upper.focus()
    for _ in range(2):
        upper.press("ArrowLeft")
        page.wait_for_timeout(200)
    settle(page)
    check(upper.input_value(), "80", "Slider maximum")
    return expect_count(page, 3)


def tc17(page):
    choose(page, "Owner", MISSING)
    result = expect_count(page, 8)
    check(metric(page, "Missing an owner"), "8", "Missing an owner")
    return result + ", missing an owner 8"


def tc18(page):
    rows = download(page, INVENTORY_BUTTON)
    fields = [c for c in rows.columns if c != "completeness_score"]
    check(len(fields), 10, "Inventory fields")
    recalculated = ((~rows[fields].isin(["", MISSING])).sum(axis=1) * 10)
    wrong = rows[recalculated != rows["completeness_score"].astype(int)]["name"]
    check(list(wrong), [], "Apps with a wrong score")
    first = (rows.iloc[0]["name"], rows.iloc[0]["completeness_score"])
    check(first, ("VisitorLog", "70"), "First row")
    return "All 60 scores correct, VisitorLog first at 70%"


def tc19(page):
    open_gaps(page)
    rows = download(page, GAPS_BUTTON)
    check(len(rows), 49, "Follow-up rows")
    check(int((rows["follow_up_reasons"].str.strip() == "").sum()), 0, "Rows without reason")
    ranks = rows["priority"].map({"High": 0, "Medium": 1, "Low": 2})
    check(bool(ranks.is_monotonic_increasing), True, "Sorted by priority")
    return "49 rows, all with reasons, High first"


def tc20(page):
    choose(page, "Lifecycle status", "Production")
    open_gaps(page)
    rows = download(page, GAPS_BUTTON)
    check(set(rows["lifecycle_status"]), {"Production"}, "Lifecycle values")
    return f"{len(rows)} rows, all Production"


CASES = {
    "TC-01": tc01, "TC-02": tc02, "TC-03": tc03,
    "TC-04": chart_case(0, {"Planned": 7, "In Development": 3, "Production": 41,
                            "Phasing Out": 4, "Retired": 5}),
    "TC-05": chart_case(1, {"On-Premises": 18, "Cloud": 14, "SaaS": 22,
                            "Hybrid": 4, MISSING: 2}),
    "TC-06": chart_case(2, {"Public": 5, "Internal": 22, "Confidential": 22,
                            "Strictly Confidential": 4, MISSING: 7}),
    "TC-07": tc07, "TC-08": tc08, "TC-09": tc09, "TC-10": tc10, "TC-11": tc11,
    "TC-12": tc12, "TC-13": tc13, "TC-14": tc14, "TC-15": tc15, "TC-16": tc16,
    "TC-17": tc17, "TC-18": tc18, "TC-19": tc19, "TC-20": tc20,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://localhost:8501")
    args = parser.parse_args()

    failures = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        print(f"Chromium {browser.version}")
        for case_id, run in CASES.items():
            context = browser.new_context(viewport={"width": 1500, "height": 1150})
            page = context.new_page()
            page.set_default_timeout(15000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.goto(args.url)
                expect(page.get_by_test_id("stVegaLiteChart").first).to_be_visible(timeout=60000)
                settle(page)
                actual = run(page)
                check(errors, [], "Browser errors")
                print(f"{case_id}  PASS  {actual}")
            except Exception as error:
                failures += 1
                message = re.sub(r"\s+", " ", str(error))[:400]
                print(f"{case_id}  FAIL  {message}")
            context.close()
        browser.close()

    print(f"\n{len(CASES) - failures} passed, {failures} failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
