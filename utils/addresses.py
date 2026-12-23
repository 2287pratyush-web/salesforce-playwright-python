# =============================================================================
# utils/addresses.py: reads the address test data and checks a postcode's
# format. No browser and no Salesforce org needed.
#
# PROBLEM IT SOLVES: the addresses live in a data file, so adding a case means
# adding a row, not changing a test. And a badly written postcode is caught in
# the data, before it causes a confusing failure somewhere else.
#
# STEPS, in run order, for tests/logged_out/test_addresses.py:
#   1. pytest reads the test file and reaches read_addresses() → the CSV rows
#      come back as a list, before any test has started
#   2. each test gets one row and calls is_valid_postcode() on its postcode
#
# HOW IT'S LINKED
#   Used by:  tests/logged_out/test_addresses.py (read_addresses, is_valid_postcode)
#   Calls:    csv and re (built into Python)
#   Reads:    data/addresses.csv (columns: postcode, serviceable,
#             valid_format = the expected result of the format check)
# =============================================================================

# csv: Python's built-in CSV reader.
import csv
# re: text patterns (TS: /.../); used to check the postcode's shape.
import re


# Read the CSV and return its rows, one dictionary per row:
# [{"postcode": "OX29 4AB", "serviceable": "True", "valid_format": "True"}, ...].
# Every value is TEXT.
# Called by: tests/logged_out/test_addresses.py, in the parametrize line.
def read_addresses() -> list[dict]:
    # Path from the repo root (where pytest is run); `with` closes the file after.
    with open("data/addresses.csv") as file:
        # DictReader uses the header row as the keys; list(...) collects the rows.
        return list(csv.DictReader(file))


# True if the text has the usual shape of a UK postcode: 1-2 letters, a digit,
# an optional digit or letter, ONE SPACE, a digit, 2 letters ("OX29 4AB").
# It checks the shape only, not whether the postcode exists.
# Called by: tests/logged_out/test_addresses.py.
def is_valid_postcode(postcode: str) -> bool:
    # fullmatch: the whole text must fit the pattern; bool(...) → True or False.
    return bool(re.fullmatch(r"[A-Z]{1,2}[0-9][A-Z0-9]? [0-9][A-Z]{2}", postcode))
