"""Pasos ✅ de la validación funcional del hito 1 (T-03).

Cada prueba llama a main con --viaje en una carpeta temporal; sus nombres son los de
la sección «Validación funcional» de docs/specs/hito-1.md.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

from menairos_demo.cli import main


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    """Llama a main y devuelve el código, la salida estándar y la de error."""
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


@dataclass(frozen=True)
class DemoTrip:
    """Un viaje de prueba: sus gastos, su balance y sus pagos esperados."""

    people: list[str]
    expenses: list[tuple[str, str]]
    balance: list[str]
    minimum: int
    payments: list[str]


def _twelve() -> DemoTrip:
    """12 personas en 6 parejas que se anulan: a cada una le tocan 72,00 €."""
    people = [f"P{i:02d}" for i in range(1, 13)]
    expenses: list[tuple[str, str]] = []
    balance: list[str] = []
    payments: list[str] = []
    for k in range(1, 7):
        creditor, debtor = people[2 * k - 2], people[2 * k - 1]
        expenses.append((creditor, str(72 + 12 * k)))
        if 72 - 12 * k > 0:
            expenses.append((debtor, str(72 - 12 * k)))
        share = "le tocaba 72,00 €"
        balance.append(
            f"{creditor}: pagó {72 + 12 * k},00 €, {share}, saldo +{12 * k},00 €"
        )
        balance.append(
            f"{debtor}: pagó {72 - 12 * k},00 €, {share}, saldo -{12 * k},00 €"
        )
        payments.append(f"{debtor} paga {12 * k},00 € a {creditor}")
    return DemoTrip(people, expenses, balance, 6, payments)


TRIPS = {
    "ejemplo": DemoTrip(
        ["Ana", "Luis", "Pedro"],
        [("Ana", "45,00"), ("Luis", "12")],
        [
            "Ana: pagó 45,00 €, le tocaba 19,00 €, saldo +26,00 €",
            "Luis: pagó 12,00 €, le tocaba 19,00 €, saldo -7,00 €",
            "Pedro: pagó 0,00 €, le tocaba 19,00 €, saldo -19,00 €",
        ],
        2,
        ["Luis paga 7,00 € a Ana", "Pedro paga 19,00 € a Ana"],
    ),
    "sobrante": DemoTrip(
        ["Ana", "Luis", "Pedro"],
        [("Ana", "10")],
        [
            "Ana: pagó 10,00 €, le tocaba 3,34 €, saldo +6,66 €",
            "Luis: pagó 0,00 €, le tocaba 3,33 €, saldo -3,33 €",
            "Pedro: pagó 0,00 €, le tocaba 3,33 €, saldo -3,33 €",
        ],
        2,
        ["Luis paga 3,33 € a Ana", "Pedro paga 3,33 € a Ana"],
    ),
    "sobrantes-varios": DemoTrip(
        ["Ana", "Luis", "Pedro"],
        [("Ana", "10"), ("Luis", "1.01"), ("Pedro", "0,01")],
        [
            "Ana: pagó 10,00 €, le tocaba 3,67 €, saldo +6,33 €",
            "Luis: pagó 1,01 €, le tocaba 3,68 €, saldo -2,67 €",
            "Pedro: pagó 0,01 €, le tocaba 3,67 €, saldo -3,66 €",
        ],
        2,
        ["Luis paga 2,67 € a Ana", "Pedro paga 3,66 € a Ana"],
    ),
    "sin-gastos": DemoTrip(
        ["Ana", "Luis"],
        [],
        [
            "Ana: pagó 0,00 €, le tocaba 0,00 €, saldo 0,00 €",
            "Luis: pagó 0,00 €, le tocaba 0,00 €, saldo 0,00 €",
        ],
        0,
        [],
    ),
    "agrupar": DemoTrip(
        ["A", "B", "C", "D", "E"],
        [("A", "100"), ("B", "80"), ("C", "10"), ("D", "10")],
        [
            "A: pagó 100,00 €, le tocaba 40,00 €, saldo +60,00 €",
            "B: pagó 80,00 €, le tocaba 40,00 €, saldo +40,00 €",
            "C: pagó 10,00 €, le tocaba 40,00 €, saldo -30,00 €",
            "D: pagó 10,00 €, le tocaba 40,00 €, saldo -30,00 €",
            "E: pagó 0,00 €, le tocaba 40,00 €, saldo -40,00 €",
        ],
        3,
        ["C paga 30,00 € a A", "D paga 30,00 € a A", "E paga 40,00 € a B"],
    ),
    "dos-grupos": DemoTrip(
        ["A", "B", "C", "D"],
        [("A", "20"), ("C", "15"), ("D", "5")],
        [
            "A: pagó 20,00 €, le tocaba 10,00 €, saldo +10,00 €",
            "B: pagó 0,00 €, le tocaba 10,00 €, saldo -10,00 €",
            "C: pagó 15,00 €, le tocaba 10,00 €, saldo +5,00 €",
            "D: pagó 5,00 €, le tocaba 10,00 €, saldo -5,00 €",
        ],
        2,
        ["B paga 10,00 € a A", "D paga 5,00 € a C"],
    ),
    "doce": _twelve(),
}

BALANCE_LINE = re.compile(
    r"(.+): pagó (\d+),(\d\d) €, le tocaba (\d+),(\d\d) €, saldo ([+-]?)(\d+),(\d\d) €"
)
PAYMENT_LINE = re.compile(r"(.+) paga (\d+),(\d\d) € a (.+)")


def make_trip(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], trip: DemoTrip
) -> str:
    """Crea el viaje con nuevo y apunta, y devuelve su ruta."""
    path = str(tmp_path / "viaje.json")
    assert run(capsys, "--viaje", path, "nuevo", *trip.people)[0] == 0
    for payer, amount in trip.expenses:
        assert run(capsys, "--viaje", path, "apunta", payer, amount)[0] == 0
    return path


def nets(balance_output: str) -> dict[str, int]:
    """Los saldos en céntimos, leídos de la salida de balance."""
    result: dict[str, int] = {}
    for line in balance_output.splitlines():
        match = BALANCE_LINE.fullmatch(line)
        assert match, line
        name, sign, euros, cents = match[1], match[6], match[7], match[8]
        value = int(euros) * 100 + int(cents)
        assert (sign == "") == (value == 0), line
        result[name] = -value if sign == "-" else value
    return result


def test_new(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    trip = tmp_path / "viaje.json"
    assert run(capsys, "--viaje", str(trip), "nuevo", "Ana", "Luis", "Pedro") == (
        0,
        f"Viaje creado en {trip} con 3 personas: Ana, Luis y Pedro.\n",
        "",
    )
    data = json.loads(trip.read_text(encoding="utf-8"))
    assert data == {"version": 1, "personas": ["Ana", "Luis", "Pedro"], "gastos": []}

    # Repetirlo con el fichero ya creado da error y no lo toca.
    before = trip.read_bytes()
    assert run(capsys, "--viaje", str(trip), "nuevo", "Marta", "Juan") == (
        1,
        "",
        f"reparto: {trip}: ya existe; no se toca\n",
    )
    assert trip.read_bytes() == before

    # Con 13 personas o con un nombre repetido, no lo crea.
    other = tmp_path / "otro.json"
    thirteen = [f"P{i}" for i in range(1, 14)]
    assert run(capsys, "--viaje", str(other), "nuevo", *thirteen) == (
        1,
        "",
        f"reparto: {other}: un viaje tiene de 2 a 12 personas\n",
    )
    assert run(capsys, "--viaje", str(other), "nuevo", "Ana", "Luis", "ana") == (
        1,
        "",
        f"reparto: {other}: «ana» está repetido\n",
    )
    assert sorted(p.name for p in tmp_path.iterdir()) == ["viaje.json"]


def test_add(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    trip = tmp_path / "viaje.json"
    assert run(capsys, "--viaje", str(trip), "nuevo", "Ana", "Luis", "Pedro")[0] == 0

    # Añade cada gasto y lo confirma.
    assert run(
        capsys, "--viaje", str(trip), "apunta", "ana", "45,00", "cena", "del", "sábado"
    ) == (0, "Apuntado: Ana pagó 45,00 € (cena del sábado).\n", "")
    assert run(capsys, "--viaje", str(trip), "apunta", "Luis", "12") == (
        0,
        "Apuntado: Luis pagó 12,00 €.\n",
        "",
    )
    assert json.loads(trip.read_text(encoding="utf-8"))["gastos"] == [
        {"quien": "Ana", "importe": "45.00", "concepto": "cena del sábado"},
        {"quien": "Luis", "importe": "12.00", "concepto": ""},
    ]

    # Con alguien de fuera o un importe no válido, sale con 1 y el fichero no cambia.
    before = trip.read_bytes()
    assert run(capsys, "--viaje", str(trip), "apunta", "Marta", "3", "pan") == (
        1,
        "",
        f"reparto: {trip}: «Marta» no es del viaje\n",
    )
    assert run(capsys, "--viaje", str(trip), "apunta", "Luis", "4,5,0") == (
        1,
        "",
        "reparto: importe no válido «4,5,0»\n",
    )
    assert trip.read_bytes() == before


@pytest.mark.parametrize("name", TRIPS)
def test_balance(tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    trip = TRIPS[name]
    path = make_trip(tmp_path, capsys, trip)
    code, out, err = run(capsys, "--viaje", path, "balance")
    assert (code, out, err) == (0, "\n".join(trip.balance) + "\n", "")
    assert list(nets(out)) == trip.people
    assert sum(nets(out).values()) == 0


@pytest.mark.parametrize("name", TRIPS)
def test_payments(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    trip = TRIPS[name]
    path = make_trip(tmp_path, capsys, trip)
    expected = (
        "\n".join(trip.payments) + "\n" if trip.payments else "Nadie debe nada.\n"
    )
    code, out, err = run(capsys, "--viaje", path, "pagos")
    assert (code, out, err) == (0, expected, "")

    # El mínimo esperado, y aplicar los pagos deja todos los saldos en 0.
    remaining = nets(run(capsys, "--viaje", path, "balance")[1])
    lines = out.splitlines() if trip.payments else []
    assert len(lines) == trip.minimum
    for line in lines:
        match = PAYMENT_LINE.fullmatch(line)
        assert match, line
        debtor, creditor = match[1], match[4]
        cents = int(match[2]) * 100 + int(match[3])
        assert debtor != creditor and cents > 0
        remaining[debtor] += cents
        remaining[creditor] -= cents
    assert set(remaining.values()) == {0}


# Viajes rotos a mano: el contenido y el mensaje que dice qué falla y dónde.
BROKEN = {
    "json-roto": (
        '{\n  "version": 1,\n  "personas": [\n',
        "línea 4: no es JSON válido",
    ),
    "null-en-la-raiz": ("null", "el viaje debe ser un objeto JSON"),
    "gastos-null": (
        '{"version": 1, "personas": ["Ana", "Luis"], "gastos": null}',
        "«gastos» debe ser una lista",
    ),
    "numero-en-personas": (
        '{"version": 1, "personas": ["Ana", 7], "gastos": []}',
        "persona 2: el nombre debe ser un texto",
    ),
    "gasto-de-fuera": (
        json.dumps(
            {
                "version": 1,
                "personas": ["Ana", "Luis"],
                "gastos": [
                    {"quien": "Ana", "importe": "10.00", "concepto": ""},
                    {"quien": "Luis", "importe": "5", "concepto": ""},
                    {"quien": "Marta", "importe": "3.00", "concepto": "pan"},
                ],
            }
        ),
        "gasto 3: «Marta» no es del viaje",
    ),
    "importe-con-coma": (
        '{"version": 1, "personas": ["Ana", "Luis"],'
        ' "gastos": [{"quien": "Ana", "importe": "45,50", "concepto": ""}]}',
        "gasto 1: importe no válido «45,50»",
    ),
}


@pytest.mark.parametrize("name", BROKEN)
@pytest.mark.parametrize(
    "command",
    [["apunta", "Ana", "3"], ["balance"], ["pagos"], ["nuevo", "Ana", "Luis"]],
    ids=["apunta", "balance", "pagos", "nuevo"],
)
def test_broken_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, command: list[str]
) -> None:
    content, reason = BROKEN[name]
    trip = tmp_path / "viaje.json"
    trip.write_text(content, encoding="utf-8")
    before = trip.read_bytes()
    # nuevo no lo lee: solo dice que ya existe (R-13).
    if command[0] == "nuevo":
        reason = "ya existe; no se toca"
    separator = ", " if re.match(r"(línea|gasto|persona) \d+: ", reason) else ": "
    assert run(capsys, "--viaje", str(trip), *command) == (
        1,
        "",
        f"reparto: {trip}{separator}{reason}\n",
    )
    assert trip.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["viaje.json"]
