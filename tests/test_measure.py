"""Pruebas de scripts/measure.py (T-04), con un ejecutable simulado.

No exigen el límite de 0,5 s ni que reparto esté instalada: el reloj y el ejecutable son
simulados. Solo la prueba lenta del final ejecuta la reparto del entorno de desarrollo.
"""

import ast
import importlib.util
import itertools
import json
import shutil
import stat
import sys
import sysconfig
import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from menairos_demo.trip import load

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "measure.py"


def _load_measure() -> ModuleType:
    spec = importlib.util.spec_from_file_location("measure", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


measure = _load_measure()

# El simulado apunta cada llamada en el registro (una línea JSON) e imita lo que importa
# de reparto: nuevo falla si el destino existe y apunta añade un gasto. Sale con 1 en la
# orden de FAKE_FAIL.
FAKE = """\
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
trip = Path(args[1])
command = args[2]
existed = trip.exists()
expenses = len(json.loads(trip.read_text())["gastos"]) if existed else None
with open(os.environ["FAKE_LOG"], "a") as log:
    call = {"args": args, "existed": existed, "expenses": expenses}
    log.write(json.dumps(call) + "\\n")
if os.environ.get("FAKE_FAIL") == command:
    print("reparto: algo falla", file=sys.stderr)
    sys.exit(1)
if command == "nuevo":
    if existed:
        print("reparto: ya existe; no se toca", file=sys.stderr)
        sys.exit(1)
    trip.write_text(json.dumps({"version": 1, "personas": args[3:], "gastos": []}))
elif command == "apunta":
    data = json.loads(trip.read_text())
    data["gastos"].append({"quien": args[3], "importe": "12.34", "concepto": "cena"})
    trip.write_text(json.dumps(data))
"""


def write_executable(path: Path, body: str) -> Path:
    """Escribe un script de Python ejecutable con el intérprete de las pruebas."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


@pytest.fixture
def fake(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un reparto simulado, con su registro y la carpeta temporal dentro de tmp_path."""
    monkeypatch.setenv("FAKE_LOG", str(tmp_path / "log.jsonl"))
    monkeypatch.delenv("FAKE_FAIL", raising=False)
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    monkeypatch.delenv(
        "UV", raising=False
    )  # «uv run» lo pone; las pruebas usan el PATH
    return write_executable(tmp_path / "bin" / "reparto", FAKE)


@pytest.fixture
def quick(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un reparto en sh que no hace nada, para las pruebas del reloj: es rápido."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    path = tmp_path / "bin" / "reparto"
    path.parent.mkdir()
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def calls(tmp_path: Path) -> list[dict[str, Any]]:
    log = tmp_path / "log.jsonl"
    return [json.loads(row) for row in log.read_text().splitlines()]


def ticking(durations: Iterator[float]) -> Callable[[], float]:
    """Un reloj que da 0 al empezar cada muestra y su duración exacta al acabar."""
    started = [False]

    def clock() -> float:
        started[0] = not started[0]
        return 0.0 if started[0] else next(durations)

    return clock


def run(
    capsys: pytest.CaptureFixture[str],
    *argv: str,
    clock: Callable[[], float] | None = None,
) -> tuple[int, list[str], str]:
    code = (
        measure.main(list(argv)) if clock is None else measure.main(list(argv), clock)
    )
    out, err = capsys.readouterr()
    return code, out.splitlines(), err


def per_command(**durations: float) -> Callable[[], float]:
    """Reloj con la misma duración en las 5 muestras de cada orden (0,1 s si no)."""
    values = [
        durations.get(c, 0.1) for c in measure.COMMANDS for _ in range(measure.RUNS)
    ]
    return ticking(iter(values))


# Qué se ejecuta


def test_cinco_muestras_por_orden(
    fake: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = run(capsys, str(fake))
    assert (code, err) == (0, "")
    commands = [call["args"][2] for call in calls(tmp_path)]
    assert commands == [c for c in measure.COMMANDS for _ in range(5)]
    assert len(out) == 6


def test_la_primera_muestra_cuenta(
    quick: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clock = ticking(itertools.chain([0.9], itertools.repeat(0.1)))
    code, out, _ = run(capsys, str(quick), clock=clock)
    assert code == 0
    assert out[1] == "nuevo: 0,900 0,100 0,100 0,100 0,100 · mayor 0,900 s"
    assert out[-1] == "Pasan de 0,5 s: nuevo"


def test_cada_muestra_de_apunta_recibe_un_viaje_de_500_gastos(
    fake: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(capsys, str(fake))[0] == 0
    copies = [c for c in calls(tmp_path) if c["args"][2] != "nuevo"]
    assert len(copies) == 15
    assert all(c["existed"] and c["expenses"] == 500 for c in copies)
    paths = [c["args"][1] for c in copies]
    assert len(set(paths)) == 15  # una copia recién hecha en cada muestra


def test_apunta_recibe_quien_importe_y_concepto(
    fake: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(capsys, str(fake))[0] == 0
    adds = [c["args"] for c in calls(tmp_path) if c["args"][2] == "apunta"]
    assert all(args[3:] == ["Ana", "12,34", "cena"] for args in adds)


def test_nuevo_va_a_un_destino_que_no_existe_distinto_en_cada_muestra(
    fake: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(capsys, str(fake))[0] == 0
    news = [c for c in calls(tmp_path) if c["args"][2] == "nuevo"]
    assert len(news) == 5
    assert not any(c["existed"] for c in news)
    assert len({c["args"][1] for c in news}) == 5
    assert all(c["args"][3:] == list(measure.NAMES) for c in news)
    assert len(measure.NAMES) == 12


def test_todo_va_con_viaje_dentro_de_la_carpeta_temporal_que_se_borra(
    fake: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(capsys, str(fake))[0] == 0
    temp = tmp_path / "temp"
    for call in calls(tmp_path):
        args = call["args"]
        assert args[0] == "--viaje"
        assert Path(args[1]).parent.parent == temp
    assert list(temp.iterdir()) == []


def test_la_copia_se_hace_fuera_del_tiempo_medido(
    quick: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    events: list[str] = []
    copyfile = shutil.copyfile

    def recorded_copy(src: Path, dst: Path) -> Path:
        events.append("copia")
        return copyfile(src, dst)

    monkeypatch.setattr(shutil, "copyfile", recorded_copy)
    tick = per_command()

    def clock() -> float:
        events.append("reloj")
        return tick()

    assert run(capsys, str(quick), clock=clock)[0] == 0
    sample = ["copia", "reloj", "reloj"]
    assert events == ["reloj", "reloj"] * 5 + sample * 15


# El viaje medido


def test_el_viaje_es_valido_con_12_personas_y_500_gastos(tmp_path: Path) -> None:
    path = tmp_path / "viaje.json"
    path.write_text(measure.trip_json(), encoding="utf-8")
    trip = load(path)
    assert len(trip.people) == 12
    assert len(trip.expenses) == 500
    first = trip.expenses[0]
    assert (first.payer, first.cents, first.concept) == ("Jon", 5492, "gasto 1")
    assert sum(e.cents for e in trip.expenses) == 5012144


def test_el_viaje_es_siempre_el_mismo() -> None:
    assert measure.trip_json() == measure.trip_json()


# Salida y límite


def test_formato_de_la_salida(quick: Path, capsys: pytest.CaptureFixture[str]) -> None:
    clock = ticking(
        itertools.chain([0.0581, 0.047, 0.0464, 0.0475, 0.051], itertools.repeat(0.1))
    )
    code, out, _ = run(capsys, str(quick), clock=clock)
    assert code == 0
    assert out == [
        f"Ejecutable: {quick}",
        "nuevo: 0,058 0,047 0,046 0,048 0,051 · mayor 0,058 s",
        "apunta: 0,100 0,100 0,100 0,100 0,100 · mayor 0,100 s",
        "balance: 0,100 0,100 0,100 0,100 0,100 · mayor 0,100 s",
        "pagos: 0,100 0,100 0,100 0,100 0,100 · mayor 0,100 s",
        "Todas por debajo de 0,5 s",
    ]


def test_compara_sin_redondear_aunque_ambos_se_muestren_como_0_500(
    quick: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, _ = run(
        capsys, str(quick), clock=per_command(nuevo=0.4996, apunta=0.5004)
    )
    assert code == 0
    assert out[1] == "nuevo: 0,500 0,500 0,500 0,500 0,500 · mayor 0,500 s"
    assert out[2] == "apunta: 0,500 0,500 0,500 0,500 0,500 · mayor 0,500 s"
    assert out[-1] == "Pasan de 0,5 s: apunta"


def test_el_limite_es_estricto(quick: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(capsys, str(quick), clock=per_command(balance=0.5))
    assert code == 0
    assert out[-1] == "Pasan de 0,5 s: balance"


def test_cuenta_el_mayor_de_cada_orden(
    quick: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    durations = [0.1] * 5 + [0.1, 0.1, 0.7, 0.1, 0.1] + [0.1] * 5 + [0.6] + [0.1] * 4
    code, out, _ = run(capsys, str(quick), clock=ticking(iter(durations)))
    assert code == 0
    assert out[2] == "apunta: 0,100 0,100 0,700 0,100 0,100 · mayor 0,700 s"
    assert out[-1] == "Pasan de 0,5 s: apunta, pagos"


def test_sale_con_0_aunque_todas_pasen_del_limite(
    quick: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clock = per_command(nuevo=2.0, apunta=2.0, balance=2.0, pagos=2.0)
    code, out, err = run(capsys, str(quick), clock=clock)
    assert (code, err) == (0, "")
    assert out[-1] == "Pasan de 0,5 s: nuevo, apunta, balance, pagos"


# Qué ejecutable se mide


def fake_uv(folder: Path, body: str) -> None:
    write_executable(folder / "uv", body)


def test_sin_argumento_mide_la_de_uv_tool_dir_y_no_la_del_path(
    fake: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    other = write_executable(tmp_path / "path" / "reparto", "raise SystemExit(1)\n")
    fake_uv(other.parent, f"print({str(fake.parent)!r})\n")
    monkeypatch.setenv("PATH", str(other.parent))
    code, out, err = run(capsys)
    assert (code, err) == (0, "")
    assert out[0] == f"Ejecutable: {fake}"
    assert len(calls(tmp_path)) == 20


def test_sin_uv_sale_con_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("UV", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    code, out, err = run(capsys)
    assert (code, out, err) == (1, [], "measure: no se encuentra uv\n")


def test_si_uv_tool_dir_falla_sale_con_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("UV", raising=False)
    fake_uv(tmp_path, "import sys\nprint('roto', file=sys.stderr)\nsys.exit(2)\n")
    monkeypatch.setenv("PATH", str(tmp_path))
    code, out, err = run(capsys)
    assert (code, out, err) == (1, [], "measure: «uv tool dir --bin» falló: roto\n")


def test_sin_reparto_instalada_sale_con_1_y_dice_como_instalarla(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("UV", raising=False)
    empty = tmp_path / "vacia"
    empty.mkdir()
    fake_uv(tmp_path, f"print({str(empty)!r})\n")
    monkeypatch.setenv("PATH", str(tmp_path))
    code, out, err = run(capsys)
    assert (code, out) == (1, [])
    assert err == (
        f"measure: no hay ninguna reparto en {empty}; "
        "instálala con uv tool install --reinstall .\n"
    )


@pytest.mark.parametrize("kind", ["no-existe", "carpeta", "sin-permiso"])
def test_argumento_que_no_se_puede_ejecutar_sale_con_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str
) -> None:
    target = tmp_path / kind
    if kind == "carpeta":
        target.mkdir()
    elif kind == "sin-permiso":
        target.write_text("#!/bin/sh\n")
    code, out, err = run(capsys, str(target))
    assert (code, out) == (1, [])
    assert err.startswith(f"measure: {target}: ")


def test_argumento_relativo(
    quick: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    code, out, _ = run(capsys, "bin/reparto")
    assert code == 0
    assert out[0] == f"Ejecutable: {quick}"


# Fallos al medir


def test_si_una_ejecucion_falla_sale_con_1_y_borra_la_carpeta_temporal(
    fake: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("FAKE_FAIL", "balance")
    code, out, err = run(capsys, str(fake))
    assert code == 1
    assert out[-1].startswith("apunta: ")  # lo medido antes del fallo se ve
    assert err == "measure: balance falló con el código 1: reparto: algo falla\n"
    assert len(calls(tmp_path)) == 11
    assert list((tmp_path / "temp").iterdir()) == []


def test_si_no_se_puede_lanzar_sale_con_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    broken = tmp_path / "reparto"
    broken.write_text("no es un programa\n")
    broken.chmod(0o755)
    code, _, err = run(capsys, str(broken))
    assert code == 1
    assert err.startswith(f"measure: nuevo: no se puede ejecutar {broken}: ")
    assert list(tmp_path.iterdir()) == [broken]


def test_uv_de_la_variable_uv_aunque_no_este_en_el_path(
    fake: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    uv = write_executable(tmp_path / "otra" / "uv", f"print({str(fake.parent)!r})\n")
    monkeypatch.setenv("UV", str(uv))
    monkeypatch.setenv("PATH", str(tmp_path / "vacia"))
    code, out, err = run(capsys)
    assert (code, err) == (0, "")
    assert out[0] == f"Ejecutable: {fake}"


def test_argumento_vacio_no_mide_la_instalada(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(capsys, "") == (1, [], "measure: : no existe o no es un fichero\n")


def test_si_una_ejecucion_no_termina_sale_con_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "temp"))
    (tmp_path / "temp").mkdir()
    monkeypatch.setattr(measure, "TIMEOUT", 0.5)
    stuck = write_executable(tmp_path / "reparto", "import time\ntime.sleep(30)\n")
    code, _, err = run(capsys, str(stuck))
    assert code == 1
    assert err == "measure: nuevo no terminó en 0.5 s\n"
    assert list((tmp_path / "temp").iterdir()) == []


def test_una_salida_de_error_que_no_es_utf8_no_da_traza(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    body = "import sys\nsys.stderr.buffer.write(b'mal \\xff')\nsys.exit(1)\n"
    bad = write_executable(tmp_path / "bin" / "reparto", body)
    code, _, err = run(capsys, str(bad))
    assert code == 1
    assert err == "measure: nuevo falló con el código 1: mal \ufffd\n"


def test_errores_de_uso_salen_con_2(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = run(capsys, "uno", "dos")
    assert (code, out) == (2, [])
    assert "usage: measure.py" in err


# El script


def test_solo_usa_la_biblioteca_estandar() -> None:
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module is not None
            modules.add(node.module.split(".")[0])
    assert modules
    assert modules <= sys.stdlib_module_names


def test_no_forma_parte_del_paquete() -> None:
    package = ROOT / "src" / "menairos_demo"
    assert not SCRIPT.resolve().is_relative_to(package)
    assert not any(package.rglob("measure*.py"))


@pytest.mark.slow
def test_mide_la_reparto_del_entorno(capsys: pytest.CaptureFixture[str]) -> None:
    """La orden de verdad acepta el viaje generado; no se exige el límite."""
    name = "reparto.exe" if sys.platform == "win32" else "reparto"
    executable = Path(sysconfig.get_path("scripts")) / name
    code, out, err = run(capsys, str(executable))
    assert (code, err) == (0, "")
    assert out[0] == f"Ejecutable: {executable}"
    for command, row in zip(measure.COMMANDS, out[1:5], strict=True):
        assert row.startswith(f"{command}: ")
        assert row.endswith(" s")
    assert out[-1] == "Todas por debajo de 0,5 s" or out[-1].startswith(
        "Pasan de 0,5 s: "
    )
