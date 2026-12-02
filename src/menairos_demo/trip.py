"""Trip storage: the only module that reads and writes the trip file (viaje.json)."""

import json
import os
import re
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

MIN_PEOPLE = 2
MAX_PEOPLE = 12

_ROOT_KEYS = ("version", "personas", "gastos")
_EXPENSE_KEYS = ("quien", "importe", "concepto")

# Amount typed in the terminal: digits, then optionally a comma or a dot and 1-2 digits.
_TYPED_AMOUNT = re.compile(r"([0-9]+)(?:[.,]([0-9]{1,2}))?")
# Amount stored in the file: the same, but only with a dot.
_FILE_AMOUNT = re.compile(r"([0-9]+)(?:\.([0-9]{1,2}))?")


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


def load(path: Path) -> Trip:
    """Read and validate the trip at path."""
    return _validate(path, _decode(path, _read_text(path)))


def create(path: Path, people: Sequence[str]) -> Trip:
    """Create a trip with these people and no expenses; never touch an existing file."""
    if isinstance(people, str):  # a str is a Sequence[str] of letters
        raise _error(path, "«personas» debe ser una lista")
    trip = Trip(people=_check_people(path, people), expenses=())
    if path.is_dir():
        raise _error(path, "es una carpeta")
    if path.exists() or path.is_symlink():
        raise _error(path, "ya existe; no se toca")
    # os.link fails if the file appeared since the check above: nothing is overwritten.
    temp = _write(path, _to_json(trip), os.link)
    # Already published: if removing the temporary file fails, it is left behind.
    _remove_quietly(temp)
    return trip


def add_expense(path: Path, payer: str, cents: int, concept: str) -> Expense:
    """Append an expense to the trip at path and return it as it was stored.

    The new expense is checked with the same rules as load before writing, so the
    file never holds a trip that load would reject; if a check fails, it is untouched.
    """
    trip = load(path)
    if not isinstance(payer, str):
        raise _error(path, "«quien» debe ser un texto")
    declared = _find_person(trip.people, payer)
    if declared is None:
        raise _error(path, f"«{payer.strip()}» no es del viaje")
    if type(cents) is not int or cents <= 0:
        raise _error(path, f"importe no válido: {cents} céntimos")
    if not isinstance(concept, str):
        raise _error(path, "el concepto debe ser un texto")
    expense = Expense(payer=declared, cents=cents, concept=concept)
    updated = Trip(people=trip.people, expenses=(*trip.expenses, expense))
    _write(path, _to_json(updated), os.replace)
    return expense


def _error(path: Path, reason: str, where: str | None = None) -> TripError:
    """Build a TripError that says the path, where in the file (if known) and why."""
    place = f"{path}, {where}" if where else str(path)
    return TripError(f"{place}: {reason}")


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise _error(path, "no existe; créalo con «reparto nuevo»") from exc
    except IsADirectoryError as exc:
        raise _error(path, "es una carpeta") from exc
    except PermissionError as exc:
        raise _error(path, "no hay permiso") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise _error(path, "no se puede leer") from exc


def _parse_int(text: str) -> int | Decimal:
    """Read a JSON integer; one too long for int() is kept as a Decimal."""
    try:
        return int(text)
    except ValueError:
        return Decimal(text)


def _decode(path: Path, text: str) -> object:
    """Parse JSON text without ever producing a float."""
    try:
        return json.loads(
            text, parse_float=Decimal, parse_int=_parse_int, parse_constant=Decimal
        )
    except json.JSONDecodeError as exc:
        raise _error(path, "no es JSON válido", f"línea {exc.lineno}") from exc
    except RecursionError as exc:  # nested too deep for the parser
        raise _error(path, "no es JSON válido", "línea 1") from exc


def _literal(value: object) -> str:
    """Show a JSON value as it is written in the file."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int | Decimal):
        return str(value)
    return json.dumps(value, ensure_ascii=False, default=str)


def _check_keys(
    path: Path, obj: dict[str, object], expected: tuple[str, ...], where: str | None
) -> None:
    for key in expected:
        if key not in obj:
            raise _error(path, f"falta la clave «{key}»", where)
    for key in obj:
        if key not in expected:
            raise _error(path, f"clave desconocida «{key}»", where)


def _check_people(path: Path, names: Sequence[object]) -> tuple[str, ...]:
    """Validate the names, strip their outer spaces and return them in order."""
    texts: list[str] = []
    for number, name in enumerate(names, 1):
        if not isinstance(name, str):
            raise _error(path, "el nombre debe ser un texto", f"persona {number}")
        texts.append(name.strip())
    if not MIN_PEOPLE <= len(texts) <= MAX_PEOPLE:
        raise _error(path, f"un viaje tiene de {MIN_PEOPLE} a {MAX_PEOPLE} personas")
    seen: set[str] = set()
    for name in texts:
        if not name:
            raise _error(path, "nombre vacío")
        if name.casefold() in seen:
            raise _error(path, f"«{name}» está repetido")
        seen.add(name.casefold())
    return tuple(texts)


def _find_person(people: tuple[str, ...], name: str) -> str | None:
    """Return the declared name matching name, ignoring outer spaces and case."""
    wanted = name.strip().casefold()
    for person in people:
        if person.casefold() == wanted:
            return person
    return None


def _check_expense(
    path: Path, number: int, raw: object, people: tuple[str, ...]
) -> Expense:
    where = f"gasto {number}"
    if not isinstance(raw, dict):
        raise _error(path, "debe ser un objeto", where)
    _check_keys(path, raw, _EXPENSE_KEYS, where)
    payer, amount, concept = raw["quien"], raw["importe"], raw["concepto"]
    if not isinstance(payer, str):
        raise _error(path, "«quien» debe ser un texto", where)
    declared = _find_person(people, payer)
    if declared is None:
        raise _error(path, f"«{payer.strip()}» no es del viaje", where)
    if isinstance(amount, str):
        cents, shown = _to_cents(amount, _FILE_AMOUNT), amount
    else:
        cents, shown = None, _literal(amount)
    if cents is None:
        raise _error(path, f"importe no válido «{shown}»", where)
    if not isinstance(concept, str):
        raise _error(path, "el concepto debe ser un texto", where)
    return Expense(payer=declared, cents=cents, concept=concept)


def _validate(path: Path, data: object) -> Trip:
    """Check the rules of the spec in order; the first one that fails is reported."""
    if not isinstance(data, dict):
        raise _error(path, "el viaje debe ser un objeto JSON")
    _check_keys(path, data, _ROOT_KEYS, None)
    version = data["version"]
    if type(version) is not int or version != 1:
        raise _error(path, f"versión {_literal(version)} no soportada")
    names, expenses = data["personas"], data["gastos"]
    if not isinstance(names, list):
        raise _error(path, "«personas» debe ser una lista")
    if not isinstance(expenses, list):
        raise _error(path, "«gastos» debe ser una lista")
    people = _check_people(path, names)
    return Trip(
        people=people,
        expenses=tuple(
            _check_expense(path, number, raw, people)
            for number, raw in enumerate(expenses, 1)
        ),
    )


def _format_cents(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def _to_json(trip: Trip) -> str:
    data = {
        "version": 1,
        "personas": list(trip.people),
        "gastos": [
            {
                "quien": expense.payer,
                "importe": _format_cents(expense.cents),
                "concepto": expense.concept,
            }
            for expense in trip.expenses
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _write_error(path: Path, exc: Exception) -> TripError:
    if isinstance(exc, FileExistsError):
        return _error(path, "ya existe; no se toca")
    if isinstance(exc, IsADirectoryError):
        return _error(path, "es una carpeta")
    if isinstance(exc, PermissionError):
        return _error(path, "no hay permiso")
    return _error(path, "no se puede escribir")


def _remove_quietly(name: str) -> None:
    try:
        os.unlink(name)
    except OSError:
        pass


def _write(path: Path, text: str, publish: Callable[[str, Path], None]) -> str:
    """Write text to a new temporary file next to path and publish it there.

    The temporary file is created with mkstemp, so no existing file is ever opened or
    truncated. If anything fails, the temporary file is removed, path is left as it
    was and TripError is raised. Returns the name of the temporary file.
    """
    try:
        fd, temp = tempfile.mkstemp(
            dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
        )
    except OSError as exc:
        raise _write_error(path, exc) from exc
    try:
        with open(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        publish(temp, path)
    except (OSError, UnicodeError) as exc:
        _remove_quietly(temp)
        raise _write_error(path, exc) from exc
    except BaseException:
        _remove_quietly(temp)
        raise
    return temp
