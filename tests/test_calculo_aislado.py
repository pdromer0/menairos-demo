"""El cálculo no importa trip ni cli, no lee ficheros ni escribe en la terminal."""

import ast
import dataclasses
from pathlib import Path

import pytest

from menairos_demo.ledger import balances
from menairos_demo.settle import settle

PAQUETE = Path(__file__).resolve().parents[1] / "src" / "menairos_demo"

PERMITIDOS = {"__future__", "collections.abc", "dataclasses", "typing"}
PERMITIDOS_EN_SETTLE = PERMITIDOS | {"menairos_demo.ledger"}
PROHIBIDOS = {
    "open",
    "print",
    "input",
    "breakpoint",
    "sys",
    "os",
    "io",
    "pathlib",
    "__import__",
    "__builtins__",
    "builtins",
    "importlib",
    "eval",
    "exec",
    "compile",
    "globals",
}


def importados(arbol: ast.Module) -> set[str]:
    """Los módulos que importa un fichero, con los relativos como menairos_demo.x."""
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level == 1 and nodo.module:
                modulos.add(f"menairos_demo.{nodo.module}")
            elif nodo.level == 1:
                modulos.update(f"menairos_demo.{alias.name}" for alias in nodo.names)
            else:
                modulos.add(("." * nodo.level) + (nodo.module or ""))
    return modulos


def nombres_usados(arbol: ast.Module) -> set[str]:
    return {nodo.id for nodo in ast.walk(arbol) if isinstance(nodo, ast.Name)}


@pytest.mark.parametrize(
    ("fichero", "permitidos"),
    [("ledger.py", PERMITIDOS), ("settle.py", PERMITIDOS_EN_SETTLE)],
)
def test_solo_importa_lo_permitido(fichero: str, permitidos: set[str]) -> None:
    arbol = ast.parse((PAQUETE / fichero).read_text(encoding="utf-8"))
    assert importados(arbol) <= permitidos
    assert not nombres_usados(arbol) & PROHIBIDOS


def test_importados_reconoce_la_importacion_relativa() -> None:
    arbol = ast.parse(
        "from .ledger import Balance\nfrom . import cli\nimport menairos_demo.trip\n"
    )
    assert importados(arbol) == {
        "menairos_demo.ledger",
        "menairos_demo.cli",
        "menairos_demo.trip",
    }


@dataclasses.dataclass(frozen=True)
class Gasto:
    payer: str
    cents: int
    concept: str = ""


@dataclasses.dataclass(frozen=True)
class Viaje:
    people: tuple[str, ...]
    expenses: tuple[Gasto, ...] = ()


def test_no_escribe_en_la_terminal(capsys: pytest.CaptureFixture[str]) -> None:
    viaje = Viaje(("Ana", "Luis", "Pedro"), (Gasto("Ana", 4500), Gasto("Luis", 1200)))
    assert len(settle(balances(viaje))) == 2
    salida = capsys.readouterr()
    assert salida.out == ""
    assert salida.err == ""
