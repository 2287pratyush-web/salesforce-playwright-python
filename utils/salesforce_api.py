# =============================================================================
# utils/salesforce_api.py: create and delete an Account through the Salesforce
# REST API, with no browser. (TypeScript equivalent: utils/salesforceApi.ts in
# the salesforce-playwright-framework repo.)
#
# PROBLEM IT SOLVES: a test that only NEEDS an Account (a precondition) should
# not click New → type → Save to get one. That is slow, breaks when a button
# changes, and leaves the record behind. One API call creates the Account and
# returns its Id, so the same Account can be deleted afterwards.
#
# STEPS, in run order, for one test that uses the api_account fixture:
#   1. create_account(name) asks get_session() for three things: the org
#      address, the API version and the access token (the key)
#   2. get_session() runs two `sf` commands (first call only, then remembered)
#   3. create_account sends a POST (= create), checks for 201 (= created) and
#      returns the new Id
#   4. after the test, delete_account(account_id) sends a DELETE for that Id
#      and checks for 204 (= deleted, nothing sent back)
# For an Account made by clicking in the UI there is no Id, so
# delete_account_by_name(name) finds it with a SOQL query first, then deletes it.
#
# SECURITY: the access token is a live key to the org. Never print, log or
# commit it.
#
# HOW IT'S LINKED
#   Used by:  tests/logged_in/conftest.py (fixture api_account: create before the test,
#             delete after it; fixture account_name: delete by name after it)
#   Reads:    SF_ORG_ALIAS from .env, via python-dotenv
#   Calls:    the Salesforce CLI (`sf`), which must be installed and logged in;
#             then the org's REST API, with the requests package
# =============================================================================

# cache: remembers a function's answer, so it only really runs once.
from functools import cache
# json: turns JSON text into a Python dictionary (TS: JSON.parse).
import json
# os: access to the environment settings (TS: process.env).
import os
# subprocess: runs a terminal command from inside Python (TS: execSync).
import subprocess

# requests: sends HTTP calls (GET, POST, DELETE...), like Postman but in code.
import requests
# python-dotenv: reads the .env file.
from dotenv import load_dotenv

# Copy the settings from .env into the environment (once, at import time).
load_dotenv()

# Stop waiting for Salesforce after this many seconds. requests has no limit of
# its own, so without this a hung call would hang the whole run.
TIMEOUT_SECONDS = 30


# Run ONE `sf` command and return the "result" part of its JSON answer.
# Example: sf_json("org", "display") runs
#   sf org display --target-org AFDevOrg1 --json
# *words = "any number of pieces of text", collected into one tuple.
# Called by: get_session() (twice).
def sf_json(*words: str) -> dict:
    # The command as a list, one item per word. *words unpacks the pieces passed in.
    command = ["sf", *words, "--target-org", os.environ["SF_ORG_ALIAS"], "--json"]
    # NO_COLOR / FORCE_COLOR=0 keep colour codes out of the JSON text.
    env = {**os.environ, "NO_COLOR": "1", "FORCE_COLOR": "0"}
    # check=True: stop with an error if sf fails (e.g. the CLI login expired).
    done = subprocess.run(command, capture_output=True, text=True, check=True, env=env)
    # stdout = the JSON text sf printed → a dictionary; keep only its "result" part.
    return json.loads(done.stdout)["result"]


# The three things every API call needs. Why TWO commands: each gives only part.
#
#   Command                         accessToken      instanceUrl  apiVersion
#   sf org display                  hidden (text)    yes          yes
#   sf org auth show-access-token   the real token   missing      missing
#
# @cache: the commands run on the first call only; later calls get the
# remembered answer (TS: the `cached` variable).
# Called by: create_account(), delete_account(), delete_account_by_name().
@cache
def get_session() -> dict:
    # Command 1: gives the org address and API version (its token is hidden).
    org = sf_json("org", "display")
    # Command 2: gives the real token, and nothing else we need.
    auth = sf_json("org", "auth", "show-access-token")
    # Put the pieces together, ready for the three functions below.
    return {
        # e.g. https://<your-org>.my.salesforce.com/services/data/v68.0/sobjects/Account
        "accounts_url": f"{org['instanceUrl']}/services/data/v{org['apiVersion']}/sobjects/Account",
        # Where SOQL queries go. Used by: delete_account_by_name().
        "query_url": f"{org['instanceUrl']}/services/data/v{org['apiVersion']}/query",
        # The key, sent the standard way (Postman: Authorization tab, Bearer Token).
        "headers": {"Authorization": f"Bearer {auth['accessToken']}"},
    }


# Create one Account and return its new Id (text, e.g. "001g8...").
# Called by: tests/logged_in/conftest.py, fixture api_account (before yield).
def create_account(name: str) -> str:
    # Address and key (from memory after the first call).
    session = get_session()
    # POST = create. json= sends the record's fields as JSON.
    response = requests.post(session["accounts_url"], headers=session["headers"],
                             json={"Name": name}, timeout=TIMEOUT_SECONDS)
    # 201 = created. Otherwise stop here and show Salesforce's own message
    # (400 bad fields, 401 bad key, 404 wrong address).
    assert response.status_code == 201, f"{response.status_code}: {response.text}"
    # The answer looks like {"id": "001g8...", "success": true, "errors": []}.
    return response.json()["id"]


# Delete one Account by its Id. Returns nothing: it changes the org.
# Called by: tests/logged_in/conftest.py, fixture api_account (after yield), and
# delete_account_by_name() below.
def delete_account(account_id: str) -> None:
    # Address and key (from memory after the first call).
    session = get_session()
    # DELETE = remove. The Id at the end of the address says which record.
    response = requests.delete(f"{session['accounts_url']}/{account_id}",
                               headers=session["headers"], timeout=TIMEOUT_SECONDS)
    # 204 = deleted, nothing sent back. 404 = it was already gone.
    assert response.status_code == 204, f"{response.status_code}: {response.text}"


# Delete the Account with exactly this name, if there is one. For Accounts made
# through the UI: there the test knows the name, not the Id. Safe because the
# tests use unique names (utils/names.py).
# No match is not an error: the test may have failed before it clicked Save.
# Called by: tests/logged_in/conftest.py, fixture account_name (after yield).
def delete_account_by_name(name: str) -> None:
    # Address and key (from memory after the first call).
    session = get_session()
    # A quote inside a SOQL text value must be written \' (backslash first).
    safe_name = name.replace("\\", "\\\\").replace("'", "\\'")
    # GET = read. Same query as: sf data query -q "SELECT Id FROM Account ..."
    response = requests.get(session["query_url"], headers=session["headers"],
                            params={"q": f"SELECT Id FROM Account WHERE Name = '{safe_name}'"},
                            timeout=TIMEOUT_SECONDS)
    # 200 = OK, here is the answer.
    assert response.status_code == 200, f"{response.status_code}: {response.text}"
    # One dictionary per record found; an empty list means nothing to delete.
    for record in response.json()["records"]:
        # SOQL answers use Salesforce's own field names, so "Id" has a capital I.
        delete_account(record["Id"])
