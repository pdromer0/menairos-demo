"""Per-person balances of a trip, in cents.

The trip is received by its shape (``TripLike`` and ``ExpenseLike``), so this
module does not depend on how trips are stored.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class ExpenseLike(Protocol):
    """An expense: who paid and how many cents."""

    @property
    def payer(self) -> str: ...

    @property
    def cents(self) -> int: ...


class TripLike(Protocol):
    """A trip: its people, in declaration order, and its expenses."""

    @property
    def people(self) -> Sequence[str]: ...

    @property
    def expenses(self) -> Sequence[ExpenseLike]: ...


@dataclass(frozen=True)
class Balance:
    """What a person paid, what their share is and the difference, in cents.

    A positive ``net`` means the person is owed money; a negative one, that they
    owe it.
    """

    paid: int
    share: int
    net: int


def balances(trip: TripLike) -> dict[str, Balance]:
    """Return one balance per person, in declaration order, also for non-payers.

    Each expense of ``c`` cents is split among the ``n`` people as ``c // n`` each,
    and the payer also takes the ``c % n`` leftover cents. The trip is assumed to be
    validated: its people are not empty and have no duplicates, and every payer is
    one of them.
    """
    people = list(trip.people)
    paid = dict.fromkeys(people, 0)
    share = dict.fromkeys(people, 0)
    count = len(people)
    for expense in trip.expenses:
        each, leftover = divmod(expense.cents, count)
        for person in people:
            share[person] += each
        share[expense.payer] += leftover
        paid[expense.payer] += expense.cents
    return {
        person: Balance(
            paid=paid[person], share=share[person], net=paid[person] - share[person]
        )
        for person in people
    }
