# =============================================================================
# tests/test_account.py: the Account tests, through the AccountPage page
# object. (TypeScript equivalent: tests/logged-in/account.spec.ts in
# salesforce-playwright-framework; same two tests.)
#
# PROBLEM IT SOLVES: proves the page object works on the real org: the list
# view opens, and a new Account can be created and shown.
#
# STEPS, in run order, for test_creates_an_account:
#   1. pytest sees the test asks for `page` and `account_page` → conftest.py
#      gives a logged-in tab and builds AccountPage on that same tab
#   2. unique_name("Account") makes e.g. "Account 3f9a2c1e" (no clash with
#      other runs or tests running at the same time)
#   3. goto() opens the Accounts list → create_account() clicks New, types, Saves
#   4. the check: a heading with exactly that name is visible (the record page)
#
# HOW IT'S LINKED
#   Run by:  pytest (`pytest` or `pytest tests/test_account.py`)
#   Uses:    fixtures `page` (pytest-playwright) and `account_page`
#            (tests/conftest.py) → pages/account_page.py (goto, create_account);
#            utils/names.py (unique_name)
#   Writes:  one real Account in AFDevOrg1 per run of test_creates_an_account
#            (no clean-up yet: the clean-up fixture is planned next)
# History: written by Pratyush on 21 Dec (PY-02): 6 gaps, all right first time
#          → 3 passed. Negative proof (Coach, the heading check changed
#          temporarily to "Not My Account"): 1 failed, "element(s) not found",
#          so the check really looks for the name the test created.
# =============================================================================

# re: text patterns (TS: /.../); used for the address check.
import re

# Page: the type of the `page` parameter (type hint only);
# expect: Playwright's retrying check (TS: expect).
from playwright.sync_api import Page, expect

# unique_name: our helper, utils/names.py (TS: uniqueName).
from utils.names import unique_name


# The Accounts list view opens. `page` and `account_page` are the test asking
# pytest by NAME: pytest finds the fixtures with those names and hands in the
# logged-in tab and the page object built on it.
def test_accounts_tab_opens(page: Page, account_page):
    # Open the list (path only; base_url adds the org address).
    account_page.goto()
    # Check the address. r"..." = a raw string: backslashes are kept as typed
    # (none here, but the habit matters for regex). Retries up to 5 s.
    expect(page).to_have_url(re.compile(r"lightning/o/Account/list"))


# Create an Account through the UI and check its record page shows it.
def test_creates_an_account(page: Page, account_page):
    # A new name every run, e.g. "Account 3f9a2c1e".
    account_name = unique_name("Account")
    # The New button is on the list view, so open it first.
    account_page.goto()
    # New → type the name → Save (all inside the page object).
    account_page.create_account(account_name)
    # The record page's heading shows the name. No quotes around
    # account_name: check for what the variable holds.
    expect(page.get_by_role("heading", name=account_name)).to_be_visible()
