# =============================================================================
# utils/names.py: makes unique record names for tests.
# Python twin of utils/names.ts in the TypeScript framework (uniqueName).
#
# PROBLEM IT SOLVES: two tests running at the same moment made Accounts with
# the same name (Date.now() gave the same millisecond, 11 Dec), so a lookup
# found two matches and failed. A random UUID makes every name different.
#
# STEPS, in order, when a test calls unique_name("Acme"):
#   1. uuid.uuid4() makes a random UUID object, e.g. 831b4327-5e1a-...
#   2. str(...) turns it into text: "831b4327-5e1a-..."
#   3. [:8] keeps the first 8 characters: "831b4327"
#   4. the f-string joins prefix + space + code: "Acme 831b4327"
#
# HOW IT'S LINKED
#   Called by: tests/test_account.py (test_creates_an_account);
#              tests/conftest.py (fixture api_account)
#   Calls:     uuid (built into Python: no pip install needed)
# History: written by Pratyush on 18 Dec as the PY-01 solo task in his
#          pytest-practice folder; type hints added after a review comment;
#          copied into this repo unchanged on 21 Dec (PY-02).
# =============================================================================

# uuid: Python's built-in module for random unique IDs (TS: crypto.randomUUID()).
import uuid


# prefix: str  = type hint: the caller passes text (a hint only, not checked).
# -> str       = type hint: the function gives back text.
# Called by: tests/test_account.py (test_creates_an_account) and
# tests/conftest.py (fixture api_account).
def unique_name(prefix: str) -> str:
    # f"..." puts values into the text (TS: backticks + ${}).
    # str(uuid.uuid4()) = a new random UUID as text; [:8] = its first 8
    # characters (TS: .slice(0, 8)). Result e.g. "Acme 831b4327".
    return f"{prefix} {str(uuid.uuid4())[:8]}"
