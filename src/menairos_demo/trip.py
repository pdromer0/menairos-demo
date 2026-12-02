"""Trip storage: the only module that reads and writes the trip file (viaje.json)."""

import re
from dataclasses import dataclass

# Amount typed in the terminal: digits, then optionally a comma or a dot and 1-2 digits.
_TYPED_AMOUNT = re.compile(r"([0-9]+)(?:[.,]([0-9]{1,2}))?")


class TripError(Exception):
    """Anything that goes wrong with a trip, with a message in Spanish."""


@dataclass(frozen=True)
class Expense:
    """An expense: who paid, how many cents and what for."""

    payer: str
    cents: int
    concept: str


@dataclass(frozen=True)
class Trip:
    """A trip: its people in declaration order and its expenses in insertion order."""

    people: tuple[str, ...]
    expenses: tuple[Expense, ...]


def _to_cents(text: str, pattern: re.Pattern[str]) -> int | None:
    """Return the cents of an amount matching pattern, or None if it is not valid."""
    match = pattern.fullmatch(text)
    if match is None:
        return None
    whole, fraction = match.group(1), match.group(2) or ""
    try:
        cents = int(whole) * 100 + int(fraction.ljust(2, "0"))
    except ValueError:  # more digits than int() accepts
        return None
    return cents if cents > 0 else None


def parse_amount(text: str) -> int:
    """Convert a typed amount ("45", "45,5", "45.50") to cents, without float.

    The error carries only the reason, not a path: the caller adds it if it knows one.
    """
    cents = _to_cents(text, _TYPED_AMOUNT) if isinstance(text, str) else None
    if cents is None:
        raise TripError(f"importe no válido «{text}»")
    return cents
