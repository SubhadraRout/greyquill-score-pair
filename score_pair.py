"""Greyquill forward deployed engineer intern task, Part 1.

score_pair compares two customer records and returns a MatchResult with a
confidence between 0.0 and 1.0. It uses only the Python standard library.

Methods:
  - phonetic:       compares names token by token. Each token is compared with a
                    Soundex code (so "Sanjay"/"Saanjay" and "Deepika"/"Depika"
                    match), an edit-distance ratio, and a rule for initials
                    ("S. Bhat" vs "Swathi Bhat" scores well). Word order and
                    case do not matter because names are split into tokens.
  - edit_distance:  1 - (Levenshtein distance / length of the longer string),
                    on the trimmed, lower-cased value.
  - normalized_phone: digits only, after removing +91, a leading 0, spaces and
                    hyphens. 1.0 when equal, else 0.0.
  - date:           parses ISO, dd/mm/yyyy, dd.mm.yy and dd-Mon-yyyy. 1.0 when
                    both are the same calendar date, else 0.0.
  - exact:          1.0 when equal after trimming spaces and ignoring case.
  - phonetic name:  see above; the score is the average of the best token match
                    in each direction.

A blank or missing value on either side gives no evidence: the field is left
out of field_scores and out of the weighted average. confidence is the weighted
average of the compared field scores, or 0.0 if nothing was compared.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date


@dataclass
class FieldComparison:
    """How to compare one field."""

    attribute: str  # a column name, such as "phone"
    method: str  # "phonetic", "edit_distance", "normalized_phone", "exact" or "date"
    weight: float


@dataclass
class MatchResult:
    confidence: float  # 0.0 to 1.0
    algorithm: str  # which methods produced the score, such as "phonetic+normalized_phone"
    field_scores: dict[str, float]  # one score from 0.0 to 1.0 for each field that was compared


# The plan we use for customer-records.csv. You may try others, but our tests use this one.
PLAN = [
    FieldComparison("name", "phonetic", 0.25),
    FieldComparison("email", "edit_distance", 0.20),
    FieldComparison("phone", "normalized_phone", 0.20),
    FieldComparison("date_of_birth", "date", 0.20),
    FieldComparison("pin_code", "exact", 0.10),
    FieldComparison("city", "exact", 0.05),
]


def _text(value: object) -> str:
    """Return a trimmed string, or an empty string for blank or missing values."""
    if value is None:
        return ""
    return str(value).strip()


def _fold(value: str) -> str:
    """Lower-case and remove accents and punctuation from a name token."""
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return value.lower()


def _tokens(value: str) -> list[str]:
    """Split a name into lower-case alphabetic tokens."""
    value = _fold(value)
    value = re.sub(r"[^a-z\s]", " ", value)
    return [token for token in value.split() if token]


def _soundex(token: str) -> str:
    """A simple Soundex code: first letter plus up to three consonant digits."""
    if not token:
        return ""
    table = {
        **dict.fromkeys("bfpv", "1"),
        **dict.fromkeys("cgjkqsxz", "2"),
        **dict.fromkeys("dt", "3"),
        "l": "4",
        **dict.fromkeys("mn", "5"),
        "r": "6",
    }
    first = token[0]
    digits: list[str] = []
    previous = table.get(first, "")
    for ch in token[1:]:
        code = table.get(ch, "")
        if code:
            if code != previous:
                digits.append(code)
            previous = code
        elif ch not in "hw":
            previous = ""
    return (first + "".join(digits) + "000")[:4]


def _levenshtein(a: str, b: str) -> int:
    """Edit distance between two strings."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(
                min(
                    previous[j] + 1,  # delete
                    current[j - 1] + 1,  # insert
                    previous[j - 1] + (ca != cb),  # substitute
                )
            )
        previous = current
    return previous[-1]


def _edit_similarity(a: str, b: str) -> float:
    """1.0 for equal strings, falling to 0.0 as edits grow."""
    if not a or not b:
        return 0.0
    longest = max(len(a), len(b))
    return 1.0 - _levenshtein(a, b) / longest


def _token_similarity(a: str, b: str) -> float:
    """Similarity of two name tokens, taking initials and spelling into account."""
    if a == b:
        return 1.0
    # An initial such as "S." matches any token that starts with the same letter.
    if len(a) == 1 or len(b) == 1:
        return 0.9 if a[0] == b[0] else 0.0
    phonetic = 0.0
    if _soundex(a) == _soundex(b):
        phonetic = 1.0
    return max(phonetic, _edit_similarity(a, b))


def _phonetic_name_similarity(a: str, b: str) -> float:
    """Compare two names token by token, ignoring word order and case."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    forward = sum(max(_token_similarity(x, y) for y in tb) for x in ta) / len(ta)
    backward = sum(max(_token_similarity(x, y) for x in ta) for y in tb) / len(tb)
    return (forward + backward) / 2.0


def _normalized_phone(value: str) -> str:
    """Digits only, with +91, a leading 0, spaces and hyphens removed."""
    digits = re.sub(r"\D", "", value)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 13 and digits.startswith("091"):
        digits = digits[3:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def _parse_date(value: str) -> date | None:
    """Parse the date formats found in customer-records.csv."""
    value = value.strip()
    match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", value)
    if match:
        year, month, day = (int(part) for part in match.groups())
        return _make_date(year, month, day)
    match = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", value)
    if match:
        day, month, year = (int(part) for part in match.groups())
        return _make_date(year, month, day)
    match = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{2})", value)
    if match:
        day, month, short_year = (int(part) for part in match.groups())
        year = 2000 + short_year if short_year <= 10 else 1900 + short_year
        return _make_date(year, month, day)
    match = re.fullmatch(r"(\d{1,2})-([A-Za-z]{3,})-(\d{4})", value)
    if match:
        day = int(match.group(1))
        month_name = match.group(2)[:3].lower()
        months = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        }
        month = months.get(month_name)
        if month is None:
            return None
        return _make_date(int(match.group(3)), month, day)
    return None


def _make_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _score(method: str, a: str, b: str) -> float | None:
    """Score one field with the requested method. None means no evidence."""
    if not a or not b:
        return None
    if method == "phonetic":
        return _phonetic_name_similarity(a, b)
    if method == "edit_distance":
        return _edit_similarity(a.strip().lower(), b.strip().lower())
    if method == "normalized_phone":
        pa, pb = _normalized_phone(a), _normalized_phone(b)
        if not pa or not pb:
            return None
        return 1.0 if pa == pb else 0.0
    if method == "date":
        da, db = _parse_date(a), _parse_date(b)
        if da is None or db is None:
            return None
        return 1.0 if da == db else 0.0
    if method == "exact":
        return 1.0 if a.strip().lower() == b.strip().lower() else 0.0
    raise ValueError(f"Unknown comparison method: {method}")


def score_pair(a: dict[str, object], b: dict[str, object], plan: list[FieldComparison]) -> MatchResult:
    """Return how likely records a and b belong to the same person.

    What we expect:
      - A blank or missing value on either side gives no evidence. Leave that field out of
        field_scores and out of the weighted average.
      - confidence is the weighted average of the field scores that were compared, so it is
        always between 0.0 and 1.0. If nothing could be compared, it is 0.0.
      - "normalized_phone": 1.0 when the numbers are the same after removing +91, a leading 0,
        spaces and hyphens. Otherwise 0.0.
      - "date": 1.0 when both values are the same calendar date, in any of the formats in the
        file. Otherwise 0.0.
      - "exact": 1.0 when the values are equal after trimming spaces and ignoring case.
        Otherwise 0.0.
      - "phonetic" and "edit_distance": a similarity from 0.0 to 1.0 that you choose and
        explain. A name written in a different order, case or with an initial should still
        score well against the full name.
    """
    field_scores: dict[str, float] = {}
    methods: list[str] = []
    weighted_sum = 0.0
    total_weight = 0.0

    for comparison in plan:
        field_score = _score(
            comparison.method,
            _text(a.get(comparison.attribute)),
            _text(b.get(comparison.attribute)),
        )
        if field_score is None:
            continue
        field_score = max(0.0, min(1.0, field_score))
        field_scores[comparison.attribute] = round(field_score, 4)
        weighted_sum += field_score * comparison.weight
        total_weight += comparison.weight
        if comparison.method not in methods:
            methods.append(comparison.method)

    if total_weight == 0:
        return MatchResult(confidence=0.0, algorithm="none", field_scores=field_scores)

    confidence = max(0.0, min(1.0, weighted_sum / total_weight))
    return MatchResult(
        confidence=round(confidence, 4),
        algorithm="+".join(methods),
        field_scores=field_scores,
    )
