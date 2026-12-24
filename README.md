# salesforce-playwright-python

Playwright + pytest tests for Salesforce Lightning: a Python port of the design in my TypeScript framework, [salesforce-playwright-framework](https://github.com/2287pratyush-web/salesforce-playwright-framework).

**Why it exists:** the same framework ideas (log in once, page objects, fixtures, unique test data) in a second language, to show they're design choices, not one tool's syntax.

## What's in it (23 Dec 2026)

| Piece | File | What it does |
|---|---|---|
| Login once per run | `tests/logged_in/conftest.py` (`admin_key_card`, `browser_context_args`), `utils/salesforce_login.py` | Gets a one-time login link from the Salesforce CLI (no password or MFA in the tests), saves the browser's storage state once, and starts every test's browser with it |
| Door test | `tests/logged_in/test_home.py` | Proves a test starts logged in (fails on the login page otherwise) |
| Page object | `pages/account_page.py` | Locators and actions for Accounts (`goto`, `create_account`), role-based locators |
| Page object fixture | `tests/logged_in/conftest.py` (`account_page`) | Builds the page object on the test's own logged-in tab |
| API test data with clean-up | `tests/logged_in/conftest.py` (`api_account`), `utils/salesforce_api.py` | Creates an Account through the REST API before the test and deletes it after `yield`, pass or fail |
| Account tests | `tests/logged_in/test_account.py` | List view opens; create an Account and check its record page; open an Account created through the API |
| Clean-up for UI-created data | `tests/logged_in/conftest.py` (`account_name`) | Hands the test a unique name, then deletes the Account with that name |
| Failure evidence | `pytest.ini` | A failed test saves a screenshot and a trace in `test-results/` (git-ignored) |
| Data-driven test | `tests/logged_out/test_addresses.py`, `utils/addresses.py`, `data/addresses.csv` | One test runs once per CSV row, with the expected result in the file and the postcode in the test name |
| Faked vendor answers | `tests/logged_out/test_booking.py`, `demo/booking.html` | `page.route` answers in place of a vendor with no test environment: a slot, no slots, a 503. `demo/booking.html` is a stand-in page, not Salesforce |
| Card form in an iframe | `tests/logged_out/test_payment.py`, `demo/payment.html`, `demo/card-form.html` | `frame_locator` points at the embedded card form: an accepted card confirms the order, a declined card doesn't. Stand-in pages, no real payment |
| New tab and file upload | `tests/logged_out/test_contract.py`, `demo/order.html`, `demo/contract.html`, `data/signed-contract.pdf` | `expect_popup` catches the tab a link opens; `set_input_files` uploads a file without the computer's file window. Stand-in pages, made-up file |
| Smoke set | `@pytest.mark.smoke` on 2 tests | `pytest -m smoke` runs the Home check and Account creation only |
| Tests split by login | `tests/logged_in/`, `tests/logged_out/` | Only the tests in `logged_in/` log in to Salesforce, because `conftest.py` sits in that folder. The rest need no org |
| GitLab CI | `.gitlab-ci.yml` | Runs in Playwright's Docker image on every merge request and on a nightly schedule. The logged-out tests run every time; the Salesforce tests run as a smoke set on merge requests and in full at night. The job logs in to the org with a key stored as a masked CI/CD variable. Keeps screenshots and traces, pass or fail, and shows a test summary on the merge request |
| Unique names | `utils/names.py` | `unique_name("Account")` → `Account 3f9a2c1e`, so parallel runs never clash |

Every file starts with a header: the problem it solves, its steps in run order and **HOW IT'S LINKED** (what calls it, what it calls).

## How to run

Needs Python 3, the Salesforce CLI authorised to a practice org, and that org's alias and URL.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env          # fill in SF_ORG_ALIAS and SF_BASE_URL
pytest -v                     # everything
pytest -m smoke -v            # the smoke set only
pytest tests/logged_out -v    # no Salesforce org or login needed
```

Secrets stay out of Git: `.env` and the saved login (`playwright/.auth/`) are git-ignored.

## Roadmap

- [x] Repo set-up: pinned packages, `.gitignore`, `pytest.ini` with strict markers
- [x] Log in once via the Salesforce CLI; door test
- [x] Account page object + fixture + tests
- [x] API test data: created before the test, deleted after it (fixture teardown after `yield`)
- [x] Clean-up for the Account created through the UI (`account_name` fixture deletes by unique name)
- [x] Data-driven test with `parametrize`, rows from a CSV file
- [x] `smoke` marker in use
- [x] Fake another system's answers with `page.route`, including its failures
- [x] Test a form inside an iframe with `frame_locator`, including a declined card
- [x] Follow a link into a new tab with `expect_popup` and upload a file there
- [ ] `regression` marker in use
- [x] GitLab CI: logged-out tests on merge requests and nightly, evidence kept, results on the merge request
- [x] Salesforce tests in CI: login key in a masked variable, smoke on merge requests, full set at night
