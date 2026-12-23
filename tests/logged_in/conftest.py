# =============================================================================
# tests/logged_in/conftest.py: shared pytest fixtures. pytest finds this file by its name;
# tests never import it. (TypeScript equivalent: tests/auth.setup.ts + the
# `storageState` line in playwright.config.ts, in salesforce-playwright-framework.)
#
# PROBLEM IT SOLVES: logging in through the UI in every test is slow and meets
# MFA. Instead we log in ONCE per run, save the browser's cookies to a file
# (the "key card"), and every test's browser starts with that key card.
#
# STEPS, in run order, for `pytest`:
#   1. the first test asks for `page` → pytest-playwright needs
#      `browser_context_args` (the settings for each test's browser) → ours
#      below asks for `admin_key_card`
#   2. admin_key_card (once per run): opens a throwaway browser, goes to the CLI
#      login link, waits for Lightning Home, saves the cookies to
#      playwright/.auth/admin.json, closes that browser
#   3. browser_context_args returns: "start every browser with that file,
#      and put SF_BASE_URL in front of every goto('/...')"
#   4. each test gets a fresh browser (own tab) that is already logged in
#   5. later tests reuse steps 2–3: they run once per run (scope="session")
#   6. a test that also asks for `account_page` gets an AccountPage built on
#      its own logged-in tab (fixture account_page, once per test)
#   7. a test that asks for `api_account` gets a real Account made through the
#      API; after the test, pass or fail, the fixture deletes it
#   8. a test that asks for `account_name` gets a unique name to type in the
#      UI; after the test, the fixture deletes the Account with that name
#
# WHY IT SITS IN tests/logged_in/: pytest offers a conftest.py's fixtures to the
# tests in its own folder and the folders below it, and to no others. The tests
# in tests/logged_out/ therefore get pytest-playwright's plain `page`, never log
# in, and can run in CI without a Salesforce login.
#
# HOW IT'S LINKED
#   Run by:   pytest, automatically (any test in this folder that asks for `page`)
#   Used by:  tests/logged_in/test_home.py, tests/logged_in/test_account.py
#   Calls:    utils/salesforce_login.py (get_login_url); pages/account_page.py
#             (AccountPage); utils/salesforce_api.py (create_account,
#             delete_account, delete_account_by_name); utils/names.py
#             (unique_name); `browser` and
#             `browser_context_args` from pytest-playwright
#   Reads:    .env (SF_BASE_URL); Writes: playwright/.auth/admin.json (git-ignored)
# History: 23 Dec: it was in tests/, so in CI even the demo-page tests tried to
#   log in and stopped with KeyError: 'SF_ORG_ALIAS' (.env is git-ignored, so the
#   CI machine has no such setting). Moved here with the two test files that need it.
# =============================================================================

# --- Imports: the tools this file uses ("import X" = the whole toolbox, used
# as X.something; "from X import Y" = one tool, used directly as Y) ---------
# Group 1: built into Python.
# os: environment settings (TS: process.env). Used: os.environ["SF_BASE_URL"].
import os
# re: text patterns / regular expressions (TS: /.../). Used: re.compile(...) to
# check the address is Lightning Home.
import re
# Path: a tool for file and folder paths. Used: make the playwright/.auth/
# folder before saving the key card.
from pathlib import Path

# Group 2: installed packages (requirements.txt; needs the .venv switched on,
# otherwise ModuleNotFoundError).
# pytest: used for the @pytest.fixture label that turns a function into a fixture.
import pytest
# expect: Playwright's retrying check (TS: expect). Used: wait for Home before
# saving the key card.
from playwright.sync_api import expect

# Group 3: our own code. get_login_url: utils/salesforce_login.py, returns the
# one-time CLI login link.
from utils.salesforce_login import get_login_url
# AccountPage: pages/account_page.py (the page object the account_page fixture builds).
from pages.account_page import AccountPage
# From utils/salesforce_api.py (REST calls, no browser): create_account and
# delete_account for the api_account fixture, delete_account_by_name for account_name.
from utils.salesforce_api import create_account, delete_account, delete_account_by_name
# unique_name: utils/names.py, e.g. "API Account 3f9a2c1e" (api_account, account_name).
from utils.names import unique_name

# Where the key card is saved. Git-ignored (.gitignore: playwright/.auth/),
# because the cookies inside are a live login.
AUTH_FILE = "playwright/.auth/admin.json"


# scope="session" = run this ONCE per pytest run, shared by every test
# (TS: the setup project runs once before the logged-in tests).
@pytest.fixture(scope="session")
def admin_key_card(browser):
    # A throwaway browser window just for logging in (TS: the setup test's page).
    context = browser.new_context()
    # One tab in that window. Not logged in yet.
    page = context.new_page()

    # Open the CLI login link: Salesforce logs us in, no password, no MFA.
    page.goto(get_login_url())
    # Prove the login worked before saving anything: wait (up to 15 s) for Home.
    expect(page).to_have_url(re.compile(r"lightning/page/home"), timeout=15_000)

    # Make the folder if needed, then save the cookies = the key card
    # (TS: page.context().storageState({ path: authFile })).
    Path(AUTH_FILE).parent.mkdir(parents=True, exist_ok=True)
    # Write the cookies to the file: this is the key card.
    context.storage_state(path=AUTH_FILE)
    # Close the login window; the tests use their own browsers.
    context.close()

    # Hand the file path to whoever asked (browser_context_args below).
    yield AUTH_FILE


# pytest-playwright's own fixture holding the settings for every test's browser.
# Defining one with the same name here REPLACES it; asking for it as a parameter
# gives us the plugin's original settings, so we add to them rather than lose them.
@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, admin_key_card):
    # {**old, ...} = copy the old settings, then add/overwrite two keys
    # (TS: the spread `...` operator).
    return {
        **browser_context_args,
        # every test's browser starts with the saved cookies (= logged in)
        "storage_state": admin_key_card,
        # goto("/lightning/page/home") becomes SF_BASE_URL + that path
        # (TS: baseURL in playwright.config.ts)
        "base_url": os.environ["SF_BASE_URL"],
    }


# Builds the Account page object for any test that lists `account_page` as a
# parameter (TS: the `accountPage` fixture in fixtures/fixtures.ts).
# `page` = the test's own logged-in tab (pytest-playwright + browser_context_args
# above), so the page object and the test work in the SAME tab.
# Default scope (one per test): each test gets its own AccountPage.
@pytest.fixture
def account_page(page):
    # yield = hand the object to the test (TS: await use(...)).
    yield AccountPage(page)


# A real Account for any test that lists `api_account` as a parameter
# (TS: the `testAccount` fixture in fixtures/fixtures.ts).
# Above yield = the precondition; below yield = the clean-up.
# The clean-up runs even when the test fails, because pytest always finishes a
# fixture that reached its yield. A delete written as the last line of the TEST
# would be skipped by a failed check above it.
# If create_account itself fails (e.g. expired CLI login), the test shows E
# (error), not F, and nothing below yield runs: there is nothing to delete.
# Used by: tests/logged_in/test_account.py, test_api_account_shows_on_its_record_page.
@pytest.fixture
def api_account():
    # Precondition: a unique name, then create the Account and keep its Id
    name = unique_name("API Account")
    # POST to Salesforce; returns the new Id, e.g. "001g8..." (utils/salesforce_api.py).
    account_id = create_account(name)

    # Hand both values to the test, then wait here until it finishes
    yield {"id": account_id, "name": name}

    # Clean-up: delete exactly the Account created above
    delete_account(account_id)

# A unique name for a test that creates its Account by CLICKING (New → Save).
# That test never sees the Id, so this fixture owns the name instead: it hands
# the name over, then deletes whatever Account has it. If the test failed before
# Save, there is no such Account and the delete does nothing.
# Used by: tests/logged_in/test_account.py, test_creates_an_account.
@pytest.fixture
def account_name():
    # Precondition: make a unique name that starts with "Account"
    name = unique_name("Account")
    # Hand the name to the test (just the text, no dictionary)
    yield name
    # Clean-up: delete the Account with this name
    delete_account_by_name(name)
