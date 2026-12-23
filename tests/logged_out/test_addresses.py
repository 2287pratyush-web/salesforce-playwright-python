# =============================================================================
# tests/logged_out/test_addresses.py: a data-driven test. One test, run once per row of
# data/addresses.csv. No browser and no Salesforce org needed.
#
# PROBLEM IT SOLVES: a `for` loop of checks inside one test stops at the first
# bad row and hides the rest. Here every row is its own test, with its own pass
# or fail and its postcode in the name. A new case = a new row, no code change.
#
# STEPS, in run order, for `pytest tests/logged_out/test_addresses.py -v`:
#   1. pytest reads this file and reaches the parametrize line → read_addresses()
#      runs and returns the CSV rows, before any test starts
#   2. row_name() runs once per row and gives each test its name,
#      e.g. test_postcode_format[OX29 4AB]
#   3. test_postcode_format runs once per row: expected result (from the file)
#      compared with the actual result (from the checker)
#
# HOW IT'S LINKED
#   Run by:  the logged-out-tests job in .gitlab-ci.yml, and pytest
#            (`pytest -k SN78QT` runs one row only)
#   Calls:   utils/addresses.py (read_addresses, is_valid_postcode)
#   Reads:   data/addresses.csv, through read_addresses()
# History: 22 Dec: comparing the cell with True (no quotes) gave 3 failed, because
#   CSV values are text and the text "True" never equals the value True.
# =============================================================================

# pytest: used for the @pytest.mark.parametrize label.
import pytest

# read_addresses: the CSV rows as a list of dictionaries;
# is_valid_postcode: True or False for one postcode's format.
from utils.addresses import read_addresses, is_valid_postcode


# The name shown in the report for one row: its postcode.
# Called by: pytest, once per row (the ids= part of the parametrize line).
def row_name(row):
    # Read one value from the row's dictionary.
    return row["postcode"]


# WHY parametrize: the steps are the same for every postcode, only the data
# changes. This label tells pytest "run the test below once per row", so each
# postcode gets its own pass or fail. Without it, pytest would look for a fixture
# called `row` and stop with "fixture 'row' not found".
# How to read it: @ = "apply this to the function right below" (a decorator);
# pytest = the package imported above; mark = pytest's family of test labels;
# parametrize = which label (another one is smoke).
# Its three parts:
#   "row"              the name each row gets; must match the test's parameter
#   read_addresses()   the list of rows (brackets = run it now)
#   ids=row_name       names each test (no brackets = pytest calls it per row)
@pytest.mark.parametrize("row", read_addresses(), ids=row_name)
def test_postcode_format(row):
    # Expected result: is the cell the text "True"? (CSV values are always text.)
    expected = row["valid_format"] == "True"
    # Actual result compared with the expected one. A bad postcode that is
    # correctly rejected is a pass (False == False).
    assert is_valid_postcode(row["postcode"]) == expected
