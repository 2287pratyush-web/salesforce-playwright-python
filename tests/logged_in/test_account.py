# =============================================================================
# tests/logged_in/test_account.py: the Account tests, through the AccountPage page
# object. (TypeScript equivalents in salesforce-playwright-framework:
# tests/logged-in/account.spec.ts for the first two tests,
# tests/logged-in/api-data.spec.ts for the third.)
#
# PROBLEM IT SOLVES: proves the page object works on the real org: the list
# view opens, a new Account can be created and shown, and an Account made
# through the API opens on its record page (and is deleted afterwards).
#
# STEPS, in run order, for test_creates_an_account:
#   1. pytest sees the test asks for `page` and `account_page` → conftest.py
#      gives a logged-in tab and builds AccountPage on that same tab
#   2. the account_name fixture hands over e.g. "Account 3f9a2c1e" (unique, so
#      no clash with other runs or tests running at the same time)
#   3. goto() opens the Accounts list → create_account() clicks New, types, Saves
#   4. the check: a heading with that name is visible (the record page)
#   5. pass or fail, the account_name fixture deletes that Account
#
# STEPS, in run order, for test_api_account_shows_on_its_record_page:
#   1. the api_account fixture creates the Account through the API and hands
#      over {"id": ..., "name": ...}
#   2. the test opens that record's page and checks the heading
#   3. pass or fail, the fixture then deletes the Account
#
# HOW IT'S LINKED
#   Run by:  pytest (`pytest` or `pytest tests/logged_in/test_account.py`);
#            `pytest -m smoke` runs only test_creates_an_account from this file
#   Uses:    fixtures `page` (pytest-playwright) and `account_page`
#            (tests/logged_in/conftest.py) → pages/account_page.py (goto, create_account);
#            fixtures `api_account` and `account_name` (tests/logged_in/conftest.py)
#            → utils/salesforce_api.py and utils/names.py
#   Writes:  real Accounts in the test org while running; the fixtures delete
#            them, so nothing is left behind
# History: each check was proven by breaking it on purpose.
#          21 Dec: heading check changed to "Not My Account" → 1 failed,
#          "element(s) not found".
#          22 Dec: heading check changed to "Wrong Name" in the api_account test
#          → 1 failed, and 0 Accounts left in the org (the clean-up still ran).
# =============================================================================

# re: text patterns (TS: /.../); used for the address check.
import re
# pytest: used for the @pytest.mark.smoke label.
import pytest

# Page: the type of the `page` parameter (type hint only);
# expect: Playwright's retrying check (TS: expect).
from playwright.sync_api import Page, expect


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
# `account_name` = the unique name from the fixture, e.g. "Account 3f9a2c1e"; the
# fixture deletes the Account with that name afterwards, pass or fail.
# smoke = part of the quick set (`pytest -m smoke`): creating an Account proves
# login, the form, saving and the record page in one go.
@pytest.mark.smoke
def test_creates_an_account(page: Page, account_page, account_name):
    # The New button is on the list view, so open it first.
    account_page.goto()
    # New → type the name → Save (all inside the page object).
    account_page.create_account(account_name)
    # The record page's heading shows the name. No quotes around
    # account_name: check for what the variable holds.
    expect(page.get_by_role("heading", name=account_name)).to_be_visible()


# An Account made through the API opens on its record page. `api_account` = the
# dictionary from the fixture. Dictionary values are read with brackets,
# api_account["name"], not a dot (TS: testAccount.name); keys are case-sensitive.
def test_api_account_shows_on_its_record_page(page: Page, api_account):
    # Open the record page: /lightning/r/Account/<the Id>/view
    # Single quotes in ['id'] because the text around it uses double quotes
    # (Python before 3.12 gives a SyntaxError otherwise).
    page.goto(f"/lightning/r/Account/{api_account['id']}/view")

    # Check that a heading with the Account's name is visible
    expect(page.get_by_role("heading", name=api_account["name"])).to_be_visible()
