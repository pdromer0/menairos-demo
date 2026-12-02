"""The reparto command: the only module that talks to the terminal."""

import argparse
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from menairos_demo.ledger import balances
from menairos_demo.settle import settle
from menairos_demo.trip import TripError, add_expense, create, load, parse_amount

DEFAULT_TRIP = "viaje.json"
_TRIP_HELP = f"fichero del viaje (por defecto, {DEFAULT_TRIP} en la carpeta actual)"


def main(argv: list[str] | None = None) -> int:
    """Run reparto with argv (the terminal arguments if None) and return the exit code.

    Nothing is printed to stdout until the command has finished: a TripError leaves
    stdout empty and shows ``reparto: MESSAGE`` on stderr.
    """
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:  # usage errors (2) and --help (0)
        return exc.code if isinstance(exc.code, int) else 2
    run: Callable[[argparse.Namespace], list[str]] = args.run
    try:
        lines = run(args)
    except TripError as exc:
        print(f"reparto: {exc}", file=sys.stderr)
        return 1
    try:
        for line in lines:
            print(line)
        sys.stdout.flush()
    except BrokenPipeError:  # the reader stopped early (reparto pagos | head -0)
        # Point stdout at devnull so the flush at exit does not fail again.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return 0


def _euros(cents: int) -> str:
    """Show non-negative cents as euros: two decimals, comma, no thousands separator."""
    return f"{cents // 100},{cents % 100:02d} €"


def _signed(cents: int) -> str:
    """Show a balance: + if positive, - if negative and no sign if 0."""
    sign = "+" if cents > 0 else "-" if cents < 0 else ""
    return sign + _euros(abs(cents))


def _join(names: Sequence[str]) -> str:
    """Join names with commas and a final «y»: «Ana, Luis y Pedro»."""
    return f"{', '.join(names[:-1])} y {names[-1]}"


def _new(args: argparse.Namespace) -> list[str]:
    trip = create(Path(args.viaje), args.nombres)
    people = trip.people
    return [
        f"Viaje creado en {args.viaje} con {len(people)} personas: {_join(people)}."
    ]


def _add(args: argparse.Namespace) -> list[str]:
    cents = parse_amount(args.importe)  # the terminal first: its error has no path
    concept = " ".join(args.concepto)
    expense = add_expense(Path(args.viaje), args.quien, cents, concept)
    detail = f" ({expense.concept})" if expense.concept else ""
    return [f"Apuntado: {expense.payer} pagó {_euros(expense.cents)}{detail}."]


def _balance(args: argparse.Namespace) -> list[str]:
    return [
        f"{person}: pagó {_euros(b.paid)}, le tocaba {_euros(b.share)}, "
        f"saldo {_signed(b.net)}"
        for person, b in balances(load(Path(args.viaje))).items()
    ]


def _payments(args: argparse.Namespace) -> list[str]:
    payments = settle(balances(load(Path(args.viaje))))
    if not payments:
        return ["Nadie debe nada."]
    return [f"{p.debtor} paga {_euros(p.cents)} a {p.creditor}" for p in payments]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reparto",
        description="Lleva las cuentas de un viaje.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--viaje", default=DEFAULT_TRIP, metavar="RUTA", help=_TRIP_HELP
    )
    commands = parser.add_subparsers(
        dest="orden", required=True, metavar="ORDEN", title="órdenes"
    )

    def command(
        name: str, help_text: str, run: Callable[[argparse.Namespace], list[str]]
    ) -> argparse.ArgumentParser:
        sub = commands.add_parser(
            name, help=help_text, description=help_text, allow_abbrev=False
        )
        # SUPPRESS: without --viaje after the command, the main parser's value stays.
        sub.add_argument(
            "--viaje", default=argparse.SUPPRESS, metavar="RUTA", help=_TRIP_HELP
        )
        sub.set_defaults(run=run)
        return sub

    new = command("nuevo", "crea el viaje con sus personas (de 2 a 12)", _new)
    new.add_argument("nombres", nargs="+", metavar="NOMBRE", help="una persona")
    add = command("apunta", "apunta un gasto", _add)
    add.add_argument("quien", metavar="QUIEN", help="quién pagó")
    add.add_argument("importe", metavar="IMPORTE", help="45, 45,5 o 45.50")
    add.add_argument("concepto", nargs="*", metavar="CONCEPTO", help="opcional")
    command(
        "balance", "muestra lo que pagó, le tocaba y su saldo cada persona", _balance
    )
    command("pagos", "muestra el mínimo de pagos para quedar en paz", _payments)
    return parser
