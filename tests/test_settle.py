"""Pruebas de settle.settle: el mínimo exacto de pagos."""

import dataclasses
import random
from collections.abc import Mapping

import pytest

from menairos_demo.ledger import Balance, balances
from menairos_demo.settle import Payment, settle

SEMILLA = 20261202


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


def nombres(cuantos: int) -> list[str]:
    return [f"P{i}" for i in range(cuantos)]


def saldos(nets: list[int]) -> dict[str, Balance]:
    """Saldos coherentes (net == paid - share) a partir de los net, en orden."""
    return {
        nombre: Balance(paid=max(net, 0), share=max(-net, 0), net=net)
        for nombre, net in zip(nombres(len(nets)), nets, strict=True)
    }


def como_indices(pagos: list[Payment]) -> list[tuple[int, int, int]]:
    """Los pagos como (posición del deudor, posición del acreedor, céntimos)."""
    return [(int(p.debtor[1:]), int(p.creditor[1:]), p.cents) for p in pagos]


def comprobar_pagos(entrada: Mapping[str, Balance], pagos: list[Payment]) -> None:
    """Los pagos saldan todo, son positivos, nadie se paga a sí mismo y van en orden."""
    posicion = {nombre: i for i, nombre in enumerate(entrada)}
    restante = {nombre: saldo.net for nombre, saldo in entrada.items()}
    for pago in pagos:
        assert pago.cents > 0
        assert pago.debtor != pago.creditor
        restante[pago.debtor] += pago.cents
        restante[pago.creditor] -= pago.cents
    assert all(net == 0 for net in restante.values())
    claves = [(posicion[p.debtor], posicion[p.creditor]) for p in pagos]
    assert claves == sorted(claves)
    assert len(set(claves)) == len(claves)


def exhaustiva(nets: list[int]) -> int:
    """Mínimo de pagos por búsqueda exhaustiva, sin nada en común con settle.

    Para la primera persona con saldo, prueba a pasar todo su saldo a cada persona de
    signo contrario y se queda con el menor número de pagos.
    """
    resto = [net for net in nets if net != 0]

    def buscar(inicio: int) -> int:
        while inicio < len(resto) and resto[inicio] == 0:
            inicio += 1
        if inicio == len(resto):
            return 0
        mejor = len(resto)
        for otro in range(inicio + 1, len(resto)):
            if resto[inicio] * resto[otro] < 0:
                resto[otro] += resto[inicio]
                mejor = min(mejor, 1 + buscar(inicio + 1))
                resto[otro] -= resto[inicio]
        return mejor

    return buscar(0)


DOCE = [signo * i * 100 for i in range(1, 7) for signo in (1, -1)]

TABLA = [
    pytest.param([0, 0, 0], 0, id="todos-a-0"),
    pytest.param([3000, -1500, -1500], 2, id="simple"),
    pytest.param([1000, -1000, 500, -500], 2, id="dos-grupos"),
    pytest.param([6000, 4000, -3000, -3000, -4000], 3, id="agrupar"),
    pytest.param(DOCE, 6, id="doce-personas"),
]


@pytest.mark.parametrize(("nets", "minimo"), TABLA)
def test_tabla_de_viajes_de_prueba(nets: list[int], minimo: int) -> None:
    entrada = saldos(nets)
    pagos = settle(entrada)
    assert len(pagos) == minimo
    assert exhaustiva(nets) == minimo
    comprobar_pagos(entrada, pagos)


LISTAS = [
    pytest.param([0, 0, 0], [], id="todos-a-0"),
    pytest.param([3000, -1500, -1500], [(1, 0, 1500), (2, 0, 1500)], id="simple"),
    pytest.param(
        [1000, -1000, 500, -500], [(1, 0, 1000), (3, 2, 500)], id="dos-grupos"
    ),
    pytest.param(
        [6000, 4000, -3000, -3000, -4000],
        [(2, 0, 3000), (3, 0, 3000), (4, 1, 4000)],
        id="agrupar",
    ),
    pytest.param(
        DOCE,
        [
            (1, 0, 100),
            (3, 2, 200),
            (5, 4, 300),
            (7, 6, 400),
            (9, 8, 500),
            (11, 10, 600),
        ],
        id="doce-personas",
    ),
    pytest.param([2600, -700, -1900], [(1, 0, 700), (2, 0, 1900)], id="orden-final"),
    pytest.param(
        [2000, -3000, 2000, -2000, 1000],
        [(1, 2, 2000), (1, 4, 1000), (3, 0, 2000)],
        id="camino-de-vuelta",
    ),
    pytest.param(
        [-3000, 2000, 2000, -1000],
        [(0, 1, 2000), (0, 2, 1000), (3, 2, 1000)],
        id="empates-del-voraz",
    ),
    pytest.param(
        [-500, -500, 300, 700],
        [(0, 3, 500), (1, 2, 300), (1, 3, 200)],
        id="el-que-mas-debe",
    ),
    pytest.param(
        [-300, -700, 400, 600],
        [(0, 2, 300), (1, 2, 100), (1, 3, 600)],
        id="el-que-mas-debe-paga-primero",
    ),
]


@pytest.mark.parametrize(("nets", "esperado"), LISTAS)
def test_lista_exacta_de_pagos(
    nets: list[int], esperado: list[tuple[int, int, int]]
) -> None:
    entrada = saldos(nets)
    pagos = settle(entrada)
    assert como_indices(pagos) == esperado
    comprobar_pagos(entrada, pagos)


def test_ejemplo_de_la_orden_con_nombres() -> None:
    viaje = Viaje(("Ana", "Luis", "Pedro"), (Gasto("Ana", 4500), Gasto("Luis", 1200)))
    assert settle(balances(viaje)) == [
        Payment(debtor="Luis", creditor="Ana", cents=700),
        Payment(debtor="Pedro", creditor="Ana", cents=1900),
    ]


def test_sin_saldos_la_lista_esta_vacia() -> None:
    assert settle({}) == []
    assert settle(saldos([0] * 12)) == []


def test_quien_tiene_saldo_0_no_paga_ni_cobra_pero_cuenta_su_posicion() -> None:
    entrada = saldos([0, -700, 0, 700, 0])
    assert como_indices(settle(entrada)) == [(1, 3, 700)]


def test_doce_personas_sin_subgrupos() -> None:
    nets = [2**i for i in range(11)]
    nets.append(-sum(nets))
    entrada = saldos(nets)
    pagos = settle(entrada)
    assert len(pagos) == 11
    comprobar_pagos(entrada, pagos)


def test_mas_de_12_personas() -> None:
    with pytest.raises(ValueError, match="más de 12 personas: 13"):
        settle(saldos([0] * 13))


@pytest.mark.parametrize("nets", [[1, 0], [3000, -1500, -1499], [5]])
def test_net_que_no_suman_cero(nets: list[int]) -> None:
    with pytest.raises(ValueError, match="los saldos no suman 0"):
        settle(saldos(nets))


def viaje_aleatorio(azar: random.Random) -> Viaje:
    """Un viaje de 2 a 6 personas con hasta 8 gastos."""
    gente = tuple(nombres(azar.randint(2, 6)))
    gastos = tuple(
        Gasto(azar.choice(gente), azar.randint(1, 20_000))
        for _ in range(azar.randint(0, 8))
    )
    return Viaje(gente, gastos)


def test_viajes_aleatorios_frente_a_la_busqueda_exhaustiva() -> None:
    azar = random.Random(SEMILLA)
    for _ in range(300):
        entrada = balances(viaje_aleatorio(azar))
        pagos = settle(entrada)
        assert len(pagos) == exhaustiva([s.net for s in entrada.values()])
        comprobar_pagos(entrada, pagos)


def test_saldos_con_subgrupos_frente_a_la_busqueda_exhaustiva() -> None:
    azar = random.Random(SEMILLA)
    con_subgrupos = 0
    for _ in range(300):
        nets = [
            azar.choice([-3, -2, -1, 1, 2, 3]) * 1000 for _ in range(azar.randint(1, 5))
        ]
        nets.append(-sum(nets))
        entrada = saldos(nets)
        pagos = settle(entrada)
        minimo = exhaustiva(nets)
        assert len(pagos) == minimo
        comprobar_pagos(entrada, pagos)
        if minimo < sum(1 for net in nets if net != 0) - 1:
            con_subgrupos += 1
    assert con_subgrupos > 50


def test_reordenar_los_gastos_no_cambia_los_pagos() -> None:
    azar = random.Random(SEMILLA)
    for _ in range(200):
        viaje = viaje_aleatorio(azar)
        gastos = list(viaje.expenses)
        azar.shuffle(gastos)
        assert settle(balances(Viaje(viaje.people, tuple(gastos)))) == settle(
            balances(viaje)
        )


def test_payment_es_inmutable() -> None:
    pago = Payment(debtor="Ana", creditor="Luis", cents=1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        pago.cents = 5  # type: ignore[misc]
