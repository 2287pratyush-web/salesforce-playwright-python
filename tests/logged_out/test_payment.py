# =============================================================================
# tests/logged_out/test_payment.py: pays on a page whose card form belongs to another
# company and is shown in a box (an iframe).
#
# PROBLEM IT SOLVES: the Card number field is visible on screen, but
# page.get_by_label("Card number") never finds it: an iframe is a separate web
# page, and normal locators search our page only. frame_locator says which box
# to look inside; the usual locators then work.
#
# STEPS, in run order, for each test:
#   1. page.goto opens demo/payment.html, which loads demo/card-form.html in a box
#   2. page.frame_locator names the box (it clicks nothing and finds nothing yet)
#   3. fill and click run INSIDE the box, through card_form
#   4. an accepted card makes the form send "paid" to our page
#   5. expect(...) checks each message on the page it belongs to
#
# WHICH PAGE IS IT ON?
#   Card number, Pay, "Card declined"  -> in the box  -> card_form.
#   "Order confirmed"                  -> on our page -> page.
#
# HOW IT'S LINKED
#   Run by:  the logged-out-tests job in .gitlab-ci.yml, and pytest
#            (`pytest tests/logged_out/test_payment.py -v`)
#   Uses:    the `page` fixture (pytest-playwright's own: a plain browser tab, no
#            Salesforce login; the login lives in tests/logged_in/conftest.py)
#   Opens:   demo/payment.html and, inside it, demo/card-form.html
#            (stand-in pages: not Salesforce, not a real payment provider)
# History: the first version used page.get_by_label("Card number") and stopped
# after 30 seconds: "Timeout 30000ms exceeded, waiting for get_by_label".
# =============================================================================

# Path: builds the full address of our demo page on this machine.
from pathlib import Path

# Page: the type of the `page` parameter; expect: Playwright's retrying check.
from playwright.sync_api import Page, expect

# file:///Users/.../demo/payment.html (a page on disk, not on the internet)
PAYMENT_PAGE = Path("demo/payment.html").resolve().as_uri()


# The card is accepted: our page confirms the order.
def test_customer_pays_by_card(page: Page):
    # Open our payment page; the card form loads in its box
    page.goto(PAYMENT_PAGE)
    # The box: the iframe whose title is Payment. Use card_form where you would
    # normally write page. (TS: page.frameLocator)
    card_form = page.frame_locator("iframe[title='Payment']")
    # 1. Fill "Card number" inside the box (any number but the declined one works)
    card_form.get_by_label("Card number").fill("4111 1111 1111 1111")

    # 2. Click "Pay" inside the box; the form then sends "paid" to our page
    card_form.get_by_role("button", name="Pay").click()

    # 3. Check our own page (page, not card_form) confirms the order
    expect(page.get_by_text("Order confirmed")).to_be_visible()


# The card is declined: the customer must not get a confirmed order.
def test_declined_card_does_not_confirm_order(page: Page):
    # 1. Open our payment page
    page.goto(PAYMENT_PAGE)

    # 2. The box: the iframe whose title is Payment
    card_form = page.frame_locator("iframe[title='Payment']")

    # 3. Fill the test number that this demo form always declines
    card_form.get_by_label("Card number").fill("4000 0000 0000 0002")

    # 4. Click "Pay" inside the box
    card_form.get_by_role("button", name="Pay").click()

    # 5. Check the form has answered. This comes first: before the answer,
    #    "Order confirmed" is missing anyway, so check 6 would prove nothing.
    expect(card_form.get_by_text("Card declined")).to_be_visible()

    # 6. Check our page did NOT confirm the order
    expect(page.get_by_text("Order confirmed")).not_to_be_visible()
