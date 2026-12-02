"""Measure the four commands of the installed reparto against the 0.5 s limit.

Usage: uv run --frozen python scripts/measure.py [EXECUTABLE]

Without EXECUTABLE it measures the reparto in the folder given by ``uv tool dir --bin``
(the one installed with ``uv tool install --reinstall .``), never the one in PATH. It
writes a trip of 12 people and 500 expenses (fixed seed) in a temporary folder that is
removed at the end, runs each command 5 times and prints the times. Only the standard
library is used: this script is not part of the menairos_demo package.

Exit codes: 0 if every run ended well (even if some took 0.5 s or more), 1 if uv or the
executable cannot be found or a run fails, 2 on a usage error.
"""

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

LIMIT = 0.5
RUNS = 5
TIMEOUT = 60  # seconds a run may take before it counts as a failure
SEED = 20261202
EXPENSES = 500
NAMES = (
    "Ana",
    "Bea",
    "Carlos",
    "Dani",
    "Elena",
    "Fran",
    "Gema",
    "Hugo",
    "Irene",
    "Jon",
    "Lara",
    "Marta",
)
COMMANDS = ("nuevo", "apunta", "balance", "pagos")
_ADD_ARGS = ("Ana", "12,34", "cena")


class MeasureError(Exception):
    """Anything that stops the measurement, with a message in Spanish."""


def main(
    argv: list[str] | None = None, clock: Callable[[], float] = time.perf_counter
) -> int:
    """Run the measurement and return the exit code; the tests replace the clock."""
    parser = argparse.ArgumentParser(
        prog="measure.py",
        description="Mide las órdenes de la reparto instalada con un viaje grande.",
    )
    parser.add_argument(
        "ejecutable",
        nargs="?",
        metavar="EJECUTABLE",
        help="otra reparto que medir (por defecto, la de «uv tool dir --bin»)",
    )
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # usage errors (2) and --help (0)
        return exc.code if isinstance(exc.code, int) else 2
    try:
        given = args.ejecutable
        executable = _installed() if given is None else _given(given)
        _say(f"Ejecutable: {executable}")
        times = _measure(executable, clock)
    except MeasureError as exc:
        print(f"measure: {exc}", file=sys.stderr)
        return 1
    _say(verdict(times))
    return 0


def trip_json() -> str:
    """The trip measured: 12 people and 500 expenses, always the same (fixed seed)."""
    rng = random.Random(SEED)
    expenses = []
    for number in range(1, EXPENSES + 1):
        cents = rng.randint(1, 20000)
        expenses.append(
            {
                "quien": rng.choice(NAMES),
                "importe": f"{cents // 100}.{cents % 100:02d}",
                "concepto": f"gasto {number}",
            }
        )
    data = {"version": 1, "personas": list(NAMES), "gastos": expenses}
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def seconds(value: float) -> str:
    """Show a time with three decimals and a decimal comma: 0.0581 -> «0,058»."""
    return f"{value:.3f}".replace(".", ",")


def line(command: str, samples: list[float]) -> str:
    """One line of results: «nuevo: 0,058 0,047 … · mayor 0,058 s»."""
    shown = " ".join(seconds(value) for value in samples)
    return f"{command}: {shown} · mayor {seconds(max(samples))} s"


def verdict(times: dict[str, list[float]]) -> str:
    """The last line: compared with the unrounded times, and the limit is strict."""
    slow = [command for command, samples in times.items() if max(samples) >= LIMIT]
    if not slow:
        return "Todas por debajo de 0,5 s"
    return f"Pasan de 0,5 s: {', '.join(slow)}"


def _say(text: str) -> None:
    print(text, flush=True)


def _given(path: str) -> Path:
    """The executable given as an argument, if it is an executable file."""
    executable = Path(path).absolute()
    if not executable.is_file():
        raise MeasureError(f"{path}: no existe o no es un fichero")
    if not os.access(executable, os.X_OK):
        raise MeasureError(f"{path}: no se puede ejecutar")
    return executable


def _installed() -> Path:
    """The reparto in the folder of «uv tool dir --bin», not the one in PATH."""
    uv = os.environ.get("UV") or shutil.which("uv")  # «uv run» sets UV
    if uv is None:
        raise MeasureError("no se encuentra uv")
    try:
        result = _call([uv, "tool", "dir", "--bin"])
    except subprocess.TimeoutExpired as exc:
        raise MeasureError(f"uv no terminó en {TIMEOUT} s") from exc
    except OSError as exc:
        raise MeasureError(f"no se puede ejecutar uv: {exc}") from exc
    folder = result.stdout.strip()
    if result.returncode != 0 or not folder:
        detail = result.stderr.strip() or f"código {result.returncode}"
        raise MeasureError(f"«uv tool dir --bin» falló: {detail}")
    found = shutil.which("reparto", path=folder)
    if found is None:
        raise MeasureError(
            f"no hay ninguna reparto en {folder}; "
            "instálala con uv tool install --reinstall ."
        )
    return Path(found)


def _measure(executable: Path, clock: Callable[[], float]) -> dict[str, list[float]]:
    """Run each command RUNS times, preparing every sample before reading the clock."""
    times: dict[str, list[float]] = {}
    with tempfile.TemporaryDirectory(prefix="measure-") as name:
        folder = Path(name)
        base = folder / "base.json"
        base.write_text(trip_json(), encoding="utf-8")
        for command in COMMANDS:
            samples = []
            for number in range(1, RUNS + 1):
                trip = folder / f"{command}-{number}.json"
                if command == "nuevo":
                    args = ["--viaje", str(trip), "nuevo", *NAMES]
                else:
                    shutil.copyfile(base, trip)
                    extra = _ADD_ARGS if command == "apunta" else ()
                    args = ["--viaje", str(trip), command, *extra]
                samples.append(_run(executable, command, args, clock))
            times[command] = samples
            _say(line(command, samples))
    return times


def _run(
    executable: Path, command: str, args: list[str], clock: Callable[[], float]
) -> float:
    """Run one sample and return how long it took, from launch to exit."""
    start = clock()
    try:
        result = _call([str(executable), *args])
    except subprocess.TimeoutExpired as exc:
        raise MeasureError(f"{command} no terminó en {TIMEOUT} s") from exc
    except OSError as exc:
        raise MeasureError(
            f"{command}: no se puede ejecutar {executable}: {exc}"
        ) from exc
    elapsed = clock() - start
    if result.returncode != 0:
        detail = result.stderr.strip() or "sin salida de error"
        raise MeasureError(
            f"{command} falló con el código {result.returncode}: {detail}"
        )
    return elapsed


def _call(argv: list[str]) -> subprocess.CompletedProcess[str]:
    """Run argv with its output captured as UTF-8; a bad byte never raises."""
    return subprocess.run(
        argv,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT,
        check=False,
    )


if __name__ == "__main__":
    sys.exit(main())
