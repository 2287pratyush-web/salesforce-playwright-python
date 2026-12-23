# =============================================================================
# tests/logged_out/test_booking.py: tests a page that depends on another company's system,
# without that system: Playwright answers in the vendor's place.
#
# PROBLEM IT SOLVES: the booking vendor has no test environment, so (1) nothing
# answers and the page can't be tested, and (2) you can't ask a vendor to fail
# on demand. With page.route the test decides the answer: a slot, no slots, 503.
#
# STEPS, in run order, for each test:
#   1. page.route sets a RULE for this tab: "calls ending in /slots get this answer"
#   2. page.goto opens demo/booking.html
#   3. the click makes the page call https://vendor.example/slots
#   4. Playwright catches that call and sends the rule's answer; it never leaves
#      the browser
#   5. the page shows the result, and expect(...) checks it
# The rule must come BEFORE the click: a rule set later never sees the call.
#
# WHAT THE VENDOR ANSWERS -> WHAT THE CUSTOMER SHOULD SEE
#   200 with one slot      -> the slot
#   503 (system down)      -> "Booking is unavailable. Please try again later."
#   200 with an empty list -> "No slots available"
#
# LIMIT: page.route only sees calls made by the BROWSER. A call made by
# Salesforce's server (an Apex callout, an Integration Procedure) never passes
# through here; that needs a mock service behind the address Salesforce calls.
#
# HOW IT'S LINKED
#   Run by:  the logged-out-tests job in .gitlab-ci.yml, and pytest
#            (`pytest tests/logged_out/test_booking.py -v`)
#   Uses:    the `page` fixture (pytest-playwright's own: a plain browser tab, no
#            Salesforce login; the login lives in tests/logged_in/conftest.py)
#   Opens:   demo/booking.html (a stand-in page, not Salesforce)
# History: the 503 test failed first: the page showed "No slots available"
# because it never looked at the status. Fixed in the page; the test is unchanged.
# =============================================================================

# Path: builds the full address of our demo page on this machine.
from pathlib import Path

# Page: the type of the `page` parameter; expect: Playwright's retrying check.
from playwright.sync_api import Page, expect

# file:///Users/.../demo/booking.html (a page on disk, not on the internet)
BOOKING_PAGE = Path("demo/booking.html").resolve().as_uri()


# The vendor has a free slot: the customer sees it.
def test_customer_sees_free_slots(page: Page):
    # Rule first. "**/slots" = any address ending in /slots; lambda route: = a
    # one-line function Playwright runs with the caught call (TS: route => ...);
    # json=[...] = the answer: a list of plain text, the shape this page expects.
    page.route("**/slots", lambda route: route.fulfill(json=["Tue 5 Jan, 09:00"]))
    # 1. Open the booking page
    page.goto(BOOKING_PAGE)

    # 2. Find the "Show slots" button
    button = page.get_by_role("button", name="Show slots")
    # Click it: this is the moment the page calls the vendor
    button.click()

    # 3. Check the slot is visible
    expect(page.get_by_text("Tue 5 Jan, 09:00")).to_be_visible()


# The vendor's system is down: the customer is told to try later, not "no slots".
def test_customer_sees_message_when_vendor_is_down(page: Page):
    # status=503 = "Service Unavailable", with an empty body. (json= is WHAT the
    # vendor says; status= is WHETHER the call worked. Without it: 200.)
    page.route("**/slots", lambda route: route.fulfill(status=503))
    # 1. Open the booking page
    page.goto(BOOKING_PAGE)

    # 2. Find the "Show slots" button
    button = page.get_by_role("button", name="Show slots")
    # Click it: the page calls the vendor and gets the 503
    button.click()

    # 3. Check the customer sees the "unavailable" message
    expect(page.get_by_text("Booking is unavailable. Please try again later.")).to_be_visible()


# The vendor works but is fully booked: a normal answer with nothing in it.
def test_customer_sees_message_when_no_slots(page: Page):
    # json=[] = a successful answer (200) holding an empty list
    page.route("**/slots", lambda route: route.fulfill(json=[]))
    # 1. Open the booking page
    page.goto(BOOKING_PAGE)

    # 2. Find the "Show slots" button
    button = page.get_by_role("button", name="Show slots")
    # Click it: the page calls the vendor and gets the empty list
    button.click()

    # 3. Check the customer sees the "no slots" message
    expect(page.get_by_text("No slots available")).to_be_visible()
