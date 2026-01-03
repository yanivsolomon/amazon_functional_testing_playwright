import time
import pytest
from playwright.sync_api import sync_playwright, expect

BASE_URL = "https://www.amazon.com"


@pytest.fixture(scope="session")
def browser_context():
    with sync_playwright() as p:
        # slow_mo slows down actions for visual debugging (milliseconds)
        browser = p.chromium.launch(headless=False, slow_mo=1000)
        context = browser.new_context()
        yield context
        browser.close()


@pytest.fixture()
def page(browser_context):
    page = browser_context.new_page()
    yield page
    page.close()


# 1. Search testing – go to homepage, search "laptop", and verify the first product contains the term
# (case-insensitive to ignore capitalization differences).
def test_search(page):
    page.goto(BASE_URL)
    page.locator("//input[@id='twotabsearchtextbox']").fill("laptop")
    page.locator("//input[@id='twotabsearchtextbox']").press("Enter")
    first_result = page.locator('[data-cy="title-recipe"]').first.inner_text()
    assert "laptop" in first_result.lower()


# 2. Sort testing – search for "laptop" and capture the first product's price after sorting Price: Low to High,
# then sort Price: High to Low, capture the first price again, and assert the second price is greater than the first.
def test_sort(page):
    page.goto(BASE_URL)
    # Search for "laptop"
    page.locator("#twotabsearchtextbox").fill("laptop")
    page.locator("#twotabsearchtextbox").press("Enter")
    dropdown_button = page.locator("span.a-dropdown-prompt")
    dropdown_button.scroll_into_view_if_needed()
    dropdown_button.click(force=True)
    option_low = page.locator("a.a-dropdown-link:has-text('Price: Low to High')")
    option_low.wait_for(state="visible")
    option_low.click()
    first_price_whole = page.locator("span.a-price-whole").first
    first_price_fraction = page.locator("span.a-price-fraction").first
    first_price_whole.wait_for(state="visible")
    price_low = f"${first_price_whole.inner_text()}.{first_price_fraction.inner_text()}"
    print("First product price (Low to High):", price_low)
    dropdown_button.click(force=True)
    option_high = page.locator("a.a-dropdown-link:has-text('Price: High to Low')").last
    option_high.wait_for(state="visible")
    option_high.click()
    first_price_whole.wait_for(state="visible")  # reuse locator, still first item
    price_high = f"${first_price_whole.inner_text()}.{first_price_fraction.inner_text()}"
    print("First product price (High to Low):", price_high)
    assert price_high > price_low


# 3. Adding and removal from cart testing
# This test adds the first laptop to the cart, goes to the cart, removes it, and verifies the removal message.
def test_add_to_cart(page):
    page.goto(BASE_URL)
    page.locator("#twotabsearchtextbox").fill("laptop")
    page.locator("#twotabsearchtextbox").press("Enter")
    time.sleep(1)
    page.get_by_role("button", name="Add to cart").first.wait_for(state="visible")
    page.get_by_role("button", name="Add to cart").first.click()
    page.locator("//a[normalize-space()='Go to Cart']").click()
    page.locator("//span[@class='a-icon a-icon-small-trash']").click()
    confirmation_text = page.locator('text=was removed')
    confirmation_text.wait_for(state="visible")
    assert confirmation_text.is_visible()


# 4. Pagination test
# Tests navigation: next button, previous button, and direct page number button click
def test_pagination(page):
    page.goto(BASE_URL)
    page.locator("#twotabsearchtextbox").fill("ferrari")
    page.locator("#twotabsearchtextbox").press("Enter")
    page.locator('div.s-main-slot div[data-component-type="s-search-result"]').first.wait_for(state="visible")
    next_btn = page.locator("//a[contains(@aria-label,'Go to next page')]")
    next_btn.wait_for(state="visible", timeout=10000)
    next_btn.scroll_into_view_if_needed()
    next_btn.click()
    time.sleep(1)
    current_page = page.locator(".s-pagination-item.s-pagination-selected")
    current_page.wait_for(state="visible")
    assert current_page.inner_text() == "2"
    prev_btn = page.locator("//a[contains(@aria-label,'Go to previous page')]")
    prev_btn.wait_for(state="visible", timeout=10000)
    prev_btn.scroll_into_view_if_needed()
    prev_btn.click()
    time.sleep(1)
    current_page.wait_for(state="visible")
    assert current_page.inner_text() == "1"
    page3button = page.locator("//a[@aria-label='Go to page 3']")
    page3button.wait_for(state="visible", timeout=10000)
    page3button.scroll_into_view_if_needed()
    page3button.click()
    time.sleep(1)
    assert current_page.inner_text() == "3"
