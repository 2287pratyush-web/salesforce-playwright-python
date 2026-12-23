# =============================================================================
# tests/logged_out/test_contract.py: opens a customer's contract in a new browser tab and
# uploads the signed copy.
#
# PROBLEM IT SOLVES: (1) a link that opens a new tab leaves `page` on the old
# tab, so checks on `page` look in the wrong place; expect_popup catches the new
# tab. (2) "Choose File" opens the computer's own file window, which is not part
# of the web page; set_input_files puts the file in the field without it.
#
# STEPS, in run order, for each test:
#   1. page.goto opens demo/order.html
#   2. page.expect_popup starts listening for a new tab
#   3. the click on "View contract" opens demo/contract.html in a new tab
#   4. popup.value hands over that tab, saved as contract_tab
#   5. every later step uses contract_tab (`page` is still the order page)
#
# HOW IT'S LINKED
#   Run by:  the logged-out-tests job in .gitlab-ci.yml, and pytest
#            (`pytest tests/logged_out/test_contract.py -v`)
#   Uses:    the `page` fixture (pytest-playwright's own: a plain browser tab, no
#            Salesforce login; the login lives in tests/logged_in/conftest.py)
#   Opens:   demo/order.html, then demo/contract.html in a new tab
#            (stand-in pages: not Salesforce)
#   Reads:   data/signed-contract.pdf (made-up file; the path starts at the repo
#            root, so run pytest from there)
# History: the first version read page.context.pages[-1] ("the last tab") right
# after the click. The new tab wasn't in the list yet, so it got the order page
# and failed: "element(s) not found" for the heading "Your contract".
# =============================================================================

# Path: builds the full address of our demo page on this machine.
from pathlib import Path

# Page: the type of the `page` parameter; expect: Playwright's retrying check.
from playwright.sync_api import Page, expect

# file:///Users/.../demo/order.html (a page on disk, not on the internet)
ORDER_PAGE = Path("demo/order.html").resolve().as_uri()


# The contract opens in a new tab, and it is the right page.
def test_customer_opens_contract(page: Page):
    # Open the order page
    page.goto(ORDER_PAGE)

    # 1. Listen for a new tab BEFORE the click (up to 30 seconds).
    #    (TS: page.waitForEvent('popup'))
    with page.expect_popup() as popup:
        # The click that opens the tab; it runs while we are listening
        page.get_by_role("link", name="View contract").click()

    # 2. The new tab we caught; use it exactly like page
    contract_tab = popup.value

    # 3. Check the heading "Your contract" in the new tab
    expect(contract_tab.get_by_role("heading", name="Your contract")).to_be_visible()


# The customer uploads the signed contract, and the page confirms the file.
def test_customer_uploads_signed_contract(page: Page):
    # 1. Open the order page
    page.goto(ORDER_PAGE)

    # 2. Listen for a new tab before the click
    with page.expect_popup() as popup:
        # The click that opens the tab
        page.get_by_role("link", name="View contract").click()

    # 3. The new tab we caught
    contract_tab = popup.value

    # 4. Put data/signed-contract.pdf in the "Signed contract" field, without
    #    the computer's file window (TS: setInputFiles). Nothing is sent yet.
    contract_tab.get_by_label("Signed contract").set_input_files("data/signed-contract.pdf")

    # 5. Click the button "Upload"
    contract_tab.get_by_role("button", name="Upload").click()

    # 6. Check the page confirms the file by name: the text
    #    "signed-contract.pdf received" is visible
    expect(contract_tab.get_by_text("signed-contract.pdf received")).to_be_visible()
