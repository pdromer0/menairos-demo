"""Pruebas de ledger.balances: el saldo de cada persona, en céntimos."""

import dataclasses
import random

import pytest

from menairos_demo.ledger import Balance, TripLike, balances


@dataclasses.dataclass(frozen=True)
class Gasto:
    """Un gasto con la forma de trip.Expense."""

    payer: str
    cents: int
    concept: str = ""


@dataclasses.dataclass(frozen=True)
class Viaje:
    """Un viaje con la forma de trip.Trip."""

    people: tuple[str, ...]
    expenses: tuple[Gasto, ...] = ()


TRES = ("Ana", "Luis", "Pedro")


def test_cumple_el_protocolo() -> None:
    viaje: TripLike = Viaje(TRES, (Gasto("Ana", 100),))
    assert list(balances(viaje)) == list(TRES)


def test_una_entrada_por_persona_en_orden() -> None:
    viaje = Viaje(("Pedro", "Ana", "Luis", "Marta"), (Gasto("Ana", 400),))
    resultado = balances(viaje)
    assert list(resultado) == ["Pedro", "Ana", "Luis", "Marta"]
    assert resultado["Pedro"] == Balance(paid=0, share=100, net=-100)
    assert resultado["Ana"] == Balance(paid=400, share=100, net=300)
    assert resultado["Luis"] == Balance(paid=0, share=100, net=-100)
    assert resultado["Marta"] == Balance(paid=0, share=100, net=-100)


def test_viaje_sin_gastos() -> None:
    resultado = balances(Viaje(TRES))
    assert list(resultado) == list(TRES)
    assert all(saldo == Balance(paid=0, share=0, net=0) for saldo in resultado.values())


@pytest.mark.parametrize(
    ("quien", "esperado"),
    [
        ("Pedro", [(0, 333, -333), (0, 333, -333), (1000, 334, 666)]),
        ("Ana", [(1000, 334, 666), (0, 333, -333), (0, 333, -333)]),
        ("Luis", [(0, 333, -333), (1000, 334, 666), (0, 333, -333)]),
    ],
)
def test_reparto_de_1000_entre_3(
    quien: str, esperado: list[tuple[int, int, int]]
) -> None:
    resultado = balances(Viaje(TRES, (Gasto(quien, 1000),)))
    assert [(s.paid, s.share, s.net) for s in resultado.values()] == esperado


def test_ejemplo_de_la_orden() -> None:
    viaje = Viaje(TRES, (Gasto("Ana", 4500, "cena del sábado"), Gasto("Luis", 1200)))
    resultado = balances(viaje)
    assert resultado == {
        "Ana": Balance(paid=4500, share=1900, net=2600),
        "Luis": Balance(paid=1200, share=1900, net=-700),
        "Pedro": Balance(paid=0, share=1900, net=-1900),
    }


def test_sobrantes_de_varios_gastos() -> None:
    viaje = Viaje(TRES, (Gasto("Ana", 1000), Gasto("Luis", 1001)))
    resultado = balances(viaje)
    assert resultado == {
        "Ana": Balance(paid=1000, share=667, net=333),
        "Luis": Balance(paid=1001, share=668, net=333),
        "Pedro": Balance(paid=0, share=666, net=-666),
    }


def test_un_centimo_entre_12() -> None:
    gente = tuple(f"P{i}" for i in range(1, 13))
    resultado = balances(Viaje(gente, (Gasto("P1", 1),)))
    assert resultado["P1"] == Balance(paid=1, share=1, net=0)
    assert all(
        s == Balance(paid=0, share=0, net=0) for p, s in resultado.items() if p != "P1"
    )


def test_importes_grandes_sin_float() -> None:
    grande = 10**18 + 1
    resultado = balances(Viaje(TRES, (Gasto("Luis", grande),)))
    assert resultado["Ana"].share == grande // 3
    assert resultado["Luis"].share == grande // 3 + grande % 3
    assert sum(s.net for s in resultado.values()) == 0


def viaje_aleatorio(azar: random.Random) -> Viaje:
    """Un viaje de 2 a 12 personas con hasta 20 gastos."""
    gente = tuple(f"P{i}" for i in range(azar.randint(2, 12)))
    gastos = tuple(
        Gasto(azar.choice(gente), azar.randint(1, 100_000))
        for _ in range(azar.randint(0, 20))
    )
    return Viaje(gente, gastos)


def test_los_net_suman_cero() -> None:
    azar = random.Random(20261202)
    for _ in range(500):
        viaje = viaje_aleatorio(azar)
        resultado = balances(viaje)
        assert list(resultado) == list(viaje.people)
        assert sum(s.net for s in resultado.values()) == 0
        assert sum(s.share for s in resultado.values()) == sum(
            g.cents for g in viaje.expenses
        )
        assert all(s.net == s.paid - s.share for s in resultado.values())


def test_reordenar_los_gastos_no_cambia_nada() -> None:
    azar = random.Random(20261202)
    for _ in range(200):
        viaje = viaje_aleatorio(azar)
        gastos = list(viaje.expenses)
        azar.shuffle(gastos)
        assert balances(Viaje(viaje.people, tuple(gastos))) == balances(viaje)


def test_balance_es_inmutable() -> None:
    saldo = Balance(paid=1, share=1, net=0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        saldo.net = 5  # type: ignore[misc]
