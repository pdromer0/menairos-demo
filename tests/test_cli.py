"""Pruebas de la orden reparto (T-03): formato, --viaje, códigos e instalación."""

import json
import os
import shutil
import subprocess
import sysconfig
import tomllib
from pathlib import Path

import pytest

from menairos_demo.cli import main

ROOT = Path(__file__).resolve().parent.parent


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    """Llama a main y devuelve el código, la salida estándar y la de error."""
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def trip_with(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    people: list[str],
    expenses: list[tuple[str, str]],
) -> str:
    """Crea con la orden un viaje con esos gastos y devuelve su ruta."""
    trip = str(tmp_path / "viaje.json")
    assert run(capsys, "--viaje", trip, "nuevo", *people)[0] == 0
    for payer, amount in expenses:
        assert run(capsys, "--viaje", trip, "apunta", payer, amount)[0] == 0
    return trip


# Formato de los importes


@pytest.mark.parametrize(
    ("people", "expenses", "expected"),
    [
        pytest.param(
            ["Ana", "Luis", "Pedro"],
            [("Ana", "10")],
            [
                "Ana: pagó 10,00 €, le tocaba 3,34 €, saldo +6,66 €",
                "Luis: pagó 0,00 €, le tocaba 3,33 €, saldo -3,33 €",
                "Pedro: pagó 0,00 €, le tocaba 3,33 €, saldo -3,33 €",
            ],
            id="sobrante",
        ),
        pytest.param(
            ["Ana", "Luis"],
            [],
            [
                "Ana: pagó 0,00 €, le tocaba 0,00 €, saldo 0,00 €",
                "Luis: pagó 0,00 €, le tocaba 0,00 €, saldo 0,00 €",
            ],
            id="sin-gastos",
        ),
        pytest.param(
            ["Ana", "Luis"],
            [("Ana", "5"), ("Luis", "5")],
            [
                "Ana: pagó 5,00 €, le tocaba 5,00 €, saldo 0,00 €",
                "Luis: pagó 5,00 €, le tocaba 5,00 €, saldo 0,00 €",
            ],
            id="iguales",
        ),
        pytest.param(
            ["Ana", "Luis"],
            [("Ana", "2469.12")],
            [
                "Ana: pagó 2469,12 €, le tocaba 1234,56 €, saldo +1234,56 €",
                "Luis: pagó 0,00 €, le tocaba 1234,56 €, saldo -1234,56 €",
            ],
            id="sin-separador-de-miles",
        ),
    ],
)
def test_formato_del_balance(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    people: list[str],
    expenses: list[tuple[str, str]],
    expected: list[str],
) -> None:
    trip = trip_with(tmp_path, capsys, people, expenses)
    assert run(capsys, "--viaje", trip, "balance") == (
        0,
        "\n".join(expected) + "\n",
        "",
    )


def test_pagos_sin_deudas(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    trip = trip_with(tmp_path, capsys, ["Ana", "Luis"], [("Ana", "5"), ("Luis", "5")])
    assert run(capsys, "--viaje", trip, "pagos") == (0, "Nadie debe nada.\n", "")


def test_pagos_con_importe_grande(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    trip = trip_with(tmp_path, capsys, ["Ana", "Luis"], [("Ana", "2469,12")])
    assert run(capsys, "--viaje", trip, "pagos") == (
        0,
        "Luis paga 1234,56 € a Ana\n",
        "",
    )


# nuevo y apunta


def test_nuevo_con_dos_personas(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    trip = str(tmp_path / "v.json")
    assert run(capsys, "--viaje", trip, "nuevo", " Ana ", "Luis") == (
        0,
        f"Viaje creado en {trip} con 2 personas: Ana y Luis.\n",
        "",
    )


def test_nuevo_muestra_la_ruta_tal_como_se_paso(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "--viaje", "./viaje.json", "nuevo", "Ana", "Luis") == (
        0,
        "Viaje creado en ./viaje.json con 2 personas: Ana y Luis.\n",
        "",
    )


def test_apunta_sin_concepto_guarda_el_concepto_vacio(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    trip = trip_with(tmp_path, capsys, ["Ana", "Luis", "Pedro"], [])
    assert run(capsys, "--viaje", trip, "apunta", "Luis", "12") == (
        0,
        "Apuntado: Luis pagó 12,00 €.\n",
        "",
    )
    stored = json.loads(Path(trip).read_text(encoding="utf-8"))["gastos"]
    assert stored == [{"quien": "Luis", "importe": "12.00", "concepto": ""}]


def test_apunta_une_el_concepto_y_usa_el_nombre_declarado(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    trip = trip_with(tmp_path, capsys, ["Ana", "Luis", "Pedro"], [])
    assert run(
        capsys, "--viaje", trip, "apunta", "ana", "45,5", "cena", "del", "sábado"
    ) == (
        0,
        "Apuntado: Ana pagó 45,50 € (cena del sábado).\n",
        "",
    )
    stored = json.loads(Path(trip).read_text(encoding="utf-8"))["gastos"]
    assert stored == [
        {"quien": "Ana", "importe": "45.50", "concepto": "cena del sábado"}
    ]


@pytest.mark.parametrize("amount", ["4,5,0", "-3", "-3,5", "0", "1.234,56", "abc"])
def test_importe_mal_escrito_sin_ruta(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], amount: str
) -> None:
    trip = trip_with(tmp_path, capsys, ["Ana", "Luis"], [])
    before = Path(trip).read_bytes()
    assert run(capsys, "--viaje", trip, "apunta", "Ana", amount) == (
        1,
        "",
        f"reparto: importe no válido «{amount}»\n",
    )
    assert Path(trip).read_bytes() == before


def test_el_importe_se_comprueba_antes_que_el_fichero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    trip = tmp_path / "viaje.json"
    trip.write_text("{roto", encoding="utf-8")
    assert run(capsys, "--viaje", str(trip), "apunta", "Ana", "4,5,0") == (
        1,
        "",
        "reparto: importe no válido «4,5,0»\n",
    )


# --viaje antes y después de la orden, y viaje.json por defecto


def test_viaje_antes_y_despues_da_lo_mismo_en_las_cuatro(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before, after = str(tmp_path / "antes.json"), str(tmp_path / "despues.json")
    steps = [
        ["nuevo", "Ana", "Luis", "Pedro"],
        ["apunta", "ana", "45,00", "cena", "del", "sábado"],
        ["apunta", "Luis", "12"],
        ["balance"],
        ["pagos"],
    ]
    for step in steps:
        first = run(capsys, "--viaje", before, *step)
        second = run(capsys, *step, "--viaje", after)
        assert first[0] == second[0] == 0
        assert first[1].replace(before, "R") == second[1].replace(after, "R")
        assert first[2] == second[2] == ""
    assert Path(before).read_bytes() == Path(after).read_bytes()


def test_sin_viaje_usa_viaje_json_de_la_carpeta(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "nuevo", "Ana", "Luis")[1] == (
        "Viaje creado en viaje.json con 2 personas: Ana y Luis.\n"
    )
    assert run(capsys, "apunta", "Ana", "10")[0] == 0
    assert run(capsys, "balance")[1].startswith("Ana: pagó 10,00 €")
    assert run(capsys, "pagos")[1] == "Luis paga 5,00 € a Ana\n"
    assert len(json.loads((tmp_path / "viaje.json").read_text())["gastos"]) == 1


def test_sin_viaje_json_lo_dice(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "balance") == (
        1,
        "",
        "reparto: viaje.json: no existe; créalo con «reparto nuevo»\n",
    )


# Errores de uso


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["foo"],
        ["nuevo"],
        ["apunta"],
        ["apunta", "Luis"],
        ["balance", "de", "más"],
        ["--viaje"],
    ],
    ids=[
        "sin-orden",
        "desconocida",
        "nuevo",
        "apunta",
        "apunta-quien",
        "sobran",
        "viaje",
    ],
)
def test_uso_incorrecto_sale_con_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    code, out, err = run(capsys, *argv)
    assert (code, out) == (2, "")
    assert "reparto" in err and "usage" in err
    assert list(tmp_path.iterdir()) == []


def test_ayuda_sale_con_0(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, "--help")
    assert code == 0
    for word in ("nuevo", "apunta", "balance", "pagos", "--viaje"):
        assert word in out


def test_las_opciones_no_se_abrevian(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "nuevo", "Ana", "Luis")[0] == 0
    assert run(capsys, "--via", "otro.json", "balance")[0] == 2
    assert run(capsys, "apunta", "Ana", "10", "cena", "--via", "x.json")[0] == 2
    assert not (tmp_path / "otro.json").exists() and not (tmp_path / "x.json").exists()


# La orden instalada en el entorno del proyecto


def test_la_orden_del_entorno_funciona(tmp_path: Path) -> None:
    reparto = shutil.which("reparto", path=sysconfig.get_path("scripts"))
    assert reparto, "reparto no está en el entorno: ¿falta [project.scripts]?"

    def shell(*argv: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [reparto, *argv],
            cwd=tmp_path,
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=30,
        )

    outputs = [
        shell("nuevo", "Ana", "Luis", "Pedro"),
        shell("apunta", "ana", "45,00", "cena", "del", "sábado"),
        shell("apunta", "Luis", "12"),
        shell("balance"),
        shell("pagos"),
    ]
    assert [o.returncode for o in outputs] == [0] * 5
    assert "".join(o.stdout for o in outputs) == (
        "Viaje creado en viaje.json con 3 personas: Ana, Luis y Pedro.\n"
        "Apuntado: Ana pagó 45,00 € (cena del sábado).\n"
        "Apuntado: Luis pagó 12,00 €.\n"
        "Ana: pagó 45,00 €, le tocaba 19,00 €, saldo +26,00 €\n"
        "Luis: pagó 12,00 €, le tocaba 19,00 €, saldo -7,00 €\n"
        "Pedro: pagó 0,00 €, le tocaba 19,00 €, saldo -19,00 €\n"
        "Luis paga 7,00 € a Ana\n"
        "Pedro paga 19,00 € a Ana\n"
    )
    error = shell("apunta", "Marta", "3")
    assert (error.returncode, error.stdout) == (1, "")
    assert error.stderr == "reparto: viaje.json: «Marta» no es del viaje\n"


def test_pyproject_declara_la_orden_sin_dependencias() -> None:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["scripts"] == {"reparto": "menairos_demo.cli:main"}
    assert data["project"]["dependencies"] == []
    assert data["build-system"] == {
        "requires": ["uv_build>=0.13.10,<0.14.0"],
        "build-backend": "uv_build",
    }


def test_salida_cortada_sin_traza(tmp_path: Path) -> None:
    """Con la tubería ya cerrada (reparto pagos | head -0), sale con 0 y sin traza."""
    reparto = shutil.which("reparto", path=sysconfig.get_path("scripts"))
    assert reparto
    subprocess.run(
        [reparto, "nuevo", "Ana", "Luis"], cwd=tmp_path, check=True, capture_output=True
    )
    read_end, write_end = os.pipe()
    os.close(read_end)
    try:
        result = subprocess.run(
            [reparto, "balance"],
            cwd=tmp_path,
            stdout=write_end,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            check=False,
            timeout=30,
        )
    finally:
        os.close(write_end)
    assert (result.returncode, result.stderr) == (0, "")
