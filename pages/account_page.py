# =============================================================================
# pages/account_page.py: the page object for Salesforce Accounts (Lightning).
# Python twin of pages/AccountPage.ts in salesforce-playwright-framework.
#
# PROBLEM IT SOLVES: without it, every Account test repeats the list address
# and the New → name → Save clicks; when Salesforce renames a button, every
# test needs editing. Here it's one line. Tests say WHAT they do
# ("create an account"); this class knows HOW. Checks stay in the tests.
#
# STEPS, in the order a test uses them:
#   1. AccountPage(page): store the test's tab and describe the 3 elements
#      (nothing is clicked or looked up yet)
#   2. goto(): open the Accounts list view
#   3. create_account(name): New → type the name → Save; Salesforce then
#      opens the new Account's record page (the TEST checks it)
#
# HOW IT'S LINKED
#   Built by: tests/logged_in/conftest.py, fixture `account_page` (AccountPage(page))
#   Used by:  tests/logged_in/test_account.py (test_accounts_tab_opens,
#             test_creates_an_account)
#   Calls:    Playwright's sync API (playwright.sync_api); goto() relies on
#             "base_url" (SF_BASE_URL from .env), set in tests/logged_in/conftest.py
# History: ported on 21 Dec from AccountPage.ts. The first goto address
#          (/lightning/page/accounts) was wrong: Salesforce quietly redirected
#          and there was no "New" button to click.
# =============================================================================

# Page = Playwright's type for one browser tab. Only for the type hint below
# (`page: Page`), so the editor can suggest methods; changes nothing at run time.
# "sync" = the version without async/await (TS needs `await` on every call).
from playwright.sync_api import Page


# The page object: one class for the Accounts screens (TS: export class
# AccountPage). A class is only a blueprint: nothing runs until a fixture
# calls AccountPage(page).
class AccountPage:
    # __init__ runs when someone writes AccountPage(page) (TS: the constructor).
    # `self` = this object (TS: `this`). `page: Page` = a parameter with a type hint.
    # Called by: tests/logged_in/conftest.py, fixture account_page.
    def __init__(self, page: Page):
        # Keep the tab (the SAME tab as the test's `page`, because the fixture
        # passes that tab in), so the methods below can use it.
        self.page = page
        # The "New" button on the Accounts list view (opens the New Account form).
        # Found by role + the text a user sees, never Salesforce's generated ids.
        # exact=True = only a button named exactly "New" (otherwise name matching
        # is "contains", case-insensitive). The TS version leaves this out:
        # exact is stricter. Used by: create_account().
        self.new_button = page.get_by_role("button", name="New", exact=True)
        # The "Account Name" box on the New Account form. Used by: create_account().
        self.name_box = page.get_by_role("textbox", name="Account Name")
        # The "Save" button. exact=True = only "Save", not "Save & New"
        # (TS: { exact: true }; Python's True has a capital T).
        # Used by: create_account().
        self.save_button = page.get_by_role("button", name="Save", exact=True)

    # Open the Accounts list view. A path (starts with /), so Playwright puts
    # base_url (the org address) in front of it.
    # Object list views follow /lightning/o/<Object>/list; Home is different
    # (/lightning/page/home). A wrong path doesn't fail here: Salesforce
    # redirects somewhere else and the NEXT step (the New click) times out.
    # Called by: both tests in tests/logged_in/test_account.py.
    def goto(self):
        # Go there in the stored tab. Returns nothing: it changes the browser.
        self.page.goto("/lightning/o/Account/list")

    # New → type the name → Save. Call goto() first: the New button is on the list view.
    # `name: str` = the test hands in text; the tests pass the result of
    # unique_name(), e.g. "Account 3f9a2c1e".
    # Called by: tests/logged_in/test_account.py, test_creates_an_account.
    def create_account(self, name: str):
        # Click "New": the New Account form opens (auto-waits until clickable).
        self.new_button.click()
        # Type the name. No quotes around `name`: type what the variable holds,
        # not the word "name".
        self.name_box.fill(name)
        # Click "Save": Salesforce saves and opens the record page.
        self.save_button.click()
