# =============================================================================
# utils/salesforce_login.py: gets a one-time Salesforce login link from the
# Salesforce CLI, so tests never type a password or meet an MFA prompt.
# (TypeScript equivalent: the first two lines of tests/auth.setup.ts in the
# salesforce-playwright-framework repo.)
#
# PROBLEM IT SOLVES: Salesforce asks for MFA on a UI login. The CLI is already
# logged in to the org (sf org login web, done once by a person), so we ask the
# CLI for a "frontdoor" link that opens the org already logged in.
#
# STEPS, in run order, when get_login_url() is called:
#   1. load_dotenv() (at import time) has copied .env into the environment
#   2. read SF_ORG_ALIAS (e.g. AFDevOrg1) from the environment
#   3. run: sf org open --url-only --path lightning/page/home
#           --target-org AFDevOrg1 --json
#   4. turn the JSON text the CLI printed into a dictionary
#   5. return data["result"]["url"]: the login link
#
# SECURITY: the link contains a session key. Anyone holding it is logged in as
# that user. Never print, log or commit it.
#
# HOW IT'S LINKED
#   Called by: tests/logged_in/conftest.py (admin_key_card fixture, once per run)
#   Reads:     .env (SF_ORG_ALIAS) via python-dotenv
#   Calls:     the Salesforce CLI (`sf`), which must be installed and logged in
# History: written 21 Dec as a 4-gap fill (all 4 right). Gap 1 was first
#   os.getenv(...); changed to os.environ[...] so a missing setting fails with
#   a clear error (see the comment on that line).
# =============================================================================

# json: turns JSON text into a Python dictionary (TS: JSON.parse).
import json
# os: access to the environment settings (TS: process.env).
import os
# subprocess: runs a terminal command from inside Python (TS: execSync).
import subprocess

# python-dotenv: reads the .env file.
from dotenv import load_dotenv

# Copy the settings from .env into the environment (runs once, when this file
# is first imported).
load_dotenv()


# Ask the CLI for a one-time login link and return it as text.
# Called by: tests/logged_in/conftest.py, fixture admin_key_card (once per run).
def get_login_url() -> str:
    # Which org? os.environ["..."] stops with KeyError: 'SF_ORG_ALIAS' if the
    # setting is missing, which names the problem. os.getenv("...") would
    # quietly return None, and the run would crash later inside subprocess
    # with a confusing "expected str ... not NoneType".
    alias = os.environ["SF_ORG_ALIAS"]

    # The same sf command as the TypeScript framework, written as a list: one
    # item per word (Python hands each item to the command exactly as it is).
    command = ["sf", "org", "open", "--url-only", "--path", "lightning/page/home",
               "--target-org", alias, "--json"]

    # Run it. capture_output=True keeps what it prints (instead of showing it),
    # text=True gives it back as text, check=True stops with an error if sf fails
    # (e.g. the org's CLI login has expired).
    result = subprocess.run(command, capture_output=True, text=True, check=True)

    # result.stdout = the JSON text the CLI printed; json.loads makes it a dictionary.
    data = json.loads(result.stdout)

    # The link sits at result -> url in that JSON. Dictionaries use square
    # brackets, not dots (data.result would raise AttributeError).
    return data["result"]["url"]
