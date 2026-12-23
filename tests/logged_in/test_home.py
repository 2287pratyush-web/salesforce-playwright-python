# =============================================================================
# tests/logged_in/test_home.py: the "door test": one tiny check that a test starts
# already logged in to Salesforce. (TypeScript equivalent:
# tests/logged-in/home.spec.ts in salesforce-playwright-framework.)
#
# PROBLEM IT SOLVES: if the saved login (the key card) is broken, every
# logged-in test would fail in confusing ways. This test fails first, clearly.
#
# STEPS, in run order:
#   1. pytest sees the test asks for `page` → conftest.py logs in once and
#      gives this test a browser that already holds the key card
#   2. go to /lightning/page/home (the org address comes from SF_BASE_URL)
#   3. check the address stayed on Home. Without the key card Salesforce
#      redirects to its login page instead, and this check fails (proved
#      21 Dec: a run without the key card ended on "/?ec=302&startURL=...")
#
# HOW IT'S LINKED
#   Run by:  pytest (`pytest`, `pytest tests/logged_in/test_home.py` or `pytest -m smoke`)
#   Uses:    the `page` fixture (pytest-playwright), set up by tests/logged_in/conftest.py
#            (admin_key_card + browser_context_args)
# History: written 21 Dec by copying home.spec.ts (2 lines, both right first time).
# =============================================================================

# re: text patterns (TS: /.../); used for the address check below.
import re
# pytest: used for the @pytest.mark.smoke label.
import pytest

# Page: the type of the `page` parameter (a type hint, for the editor);
# expect: Playwright's retrying check (TS: expect).
from playwright.sync_api import Page, expect


# The Home page opens for a logged-in user (no login steps in the test).
# `page` is asked for by name: pytest-playwright hands in a fresh, logged-in tab.
# smoke = a label for a test that proves the basics work; `pytest -m smoke` runs
# only the labelled tests (TS: @smoke in the test title, run with --grep @smoke).
@pytest.mark.smoke
def test_home_page_opens(page: Page):
    # Go to Home: path only, the org address (SF_BASE_URL) is added in front
    # automatically (base_url in conftest.py; TS: baseURL).
    page.goto("/lightning/page/home")
    # Check the address contains lightning/page/home. Retries up to 5 s
    # (Playwright's default), so a slow Lightning load is not a failure.
    expect(page).to_have_url(re.compile(r"lightning/page/home"))
