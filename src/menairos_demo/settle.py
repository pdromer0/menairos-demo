"""The exact minimum list of payments that leaves every balance at zero."""

from collections.abc import Mapping
from dataclasses import dataclass

from menairos_demo.ledger import Balance

MAX_PEOPLE = 12


@dataclass(frozen=True)
class Payment:
    """``debtor`` pays ``cents`` (always greater than 0) to ``creditor``."""

    debtor: str
    creditor: str
    cents: int


def settle(balances: Mapping[str, Balance]) -> list[Payment]:
    """Return the exact minimum number of payments that settles every balance.

    The people with a non-zero ``net`` are split into the largest number of disjoint
    zero-sum groups (dynamic programming over bit masks); within each group, whoever
    owes the most pays whoever is owed the most, with ties going to the earlier
    person. Payments are sorted by the position of the debtor and then of the
    creditor, positions being the iteration order of ``balances``.

    Raises ``ValueError`` if there are more than 12 people or the nets do not add
    up to 0.
    """
    if len(balances) > MAX_PEOPLE:
        raise ValueError(f"más de {MAX_PEOPLE} personas: {len(balances)}")
    total = sum(balance.net for balance in balances.values())
    if total != 0:
        raise ValueError(f"los saldos no suman 0: suman {total} céntimos")

    names = list(balances)
    position = {name: index for index, name in enumerate(names)}
    active = [name for name in names if balances[name].net != 0]
    nets = [balances[name].net for name in active]

    payments: list[Payment] = []
    for group in _zero_sum_groups(nets):
        payments.extend(_settle_group({active[i]: nets[i] for i in group}, position))
    payments.sort(key=lambda p: (position[p.debtor], position[p.creditor]))
    return payments


def _zero_sum_groups(nets: list[int]) -> list[list[int]]:
    """Split the indices of ``nets`` (which add up to 0) into the most zero-sum groups.

    ``dp[m]`` is the largest number of zero-sum sets in a chain of subsets of ``m``
    obtained by removing one element at a time. Walking back from the full set, the
    highest index that keeps ``dp`` is removed at each step; the zero-sum masks left
    along the way form a chain whose differences are the groups.
    """
    size = len(nets)
    full = (1 << size) - 1
    sums = [0] * (full + 1)
    dp = [0] * (full + 1)
    for mask in range(1, full + 1):
        lowest = (mask & -mask).bit_length() - 1
        sums[mask] = sums[mask & (mask - 1)] + nets[lowest]
        best = max(dp[mask ^ (1 << i)] for i in range(size) if mask >> i & 1)
        dp[mask] = best + (1 if sums[mask] == 0 else 0)

    chain: list[int] = []
    mask = full
    while mask:
        closes = 1 if sums[mask] == 0 else 0
        if closes:
            chain.append(mask)
        for i in range(size - 1, -1, -1):
            if mask >> i & 1 and dp[mask ^ (1 << i)] + closes == dp[mask]:
                mask ^= 1 << i
                break
    chain.append(0)

    groups: list[list[int]] = []
    for outer, inner in zip(chain, chain[1:], strict=False):
        difference = outer ^ inner
        groups.append([i for i in range(size) if difference >> i & 1])
    return groups


def _settle_group(nets: dict[str, int], position: Mapping[str, int]) -> list[Payment]:
    """Settle one zero-sum group: the biggest debtor pays the biggest creditor."""
    remaining = dict(nets)
    payments: list[Payment] = []
    while any(remaining.values()):
        debtor = min(
            (name for name, net in remaining.items() if net < 0),
            key=lambda name: (remaining[name], position[name]),
        )
        creditor = min(
            (name for name, net in remaining.items() if net > 0),
            key=lambda name: (-remaining[name], position[name]),
        )
        cents = min(-remaining[debtor], remaining[creditor])
        payments.append(Payment(debtor=debtor, creditor=creditor, cents=cents))
        remaining[debtor] += cents
        remaining[creditor] -= cents
    return payments
