"""Pruebas del almacén del viaje (T-01)."""

import copy
import json
import random
from pathlib import Path
from typing import Any

import pytest

from menairos_demo.trip import Expense, Trip, TripError, load, parse_amount

# Un viaje válido, base de los casos que lo estropean.
VALID: dict[str, Any] = {
    "version": 1,
    "personas": ["Ana", "Luis", "Pedro"],
    "gastos": [
        {"quien": "Ana", "importe": "45.00", "concepto": "cena"},
        {"quien": "Luis", "importe": "12.5", "concepto": ""},
        {"quien": "Pedro", "importe": "3", "concepto": "pan"},
    ],
}


def valid() -> dict[str, Any]:
    return copy.deepcopy(VALID)


def write_json(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def load_error(path: Path) -> str:
    with pytest.raises(TripError) as error:
        load(path)
    return str(error.value)


# --- parse_amount ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "cents"),
    [
        ("45", 4500),
        ("45,5", 4550),
        ("45.50", 4550),
        ("45,05", 4505),
        ("0.01", 1),
        ("007", 700),
    ],
)
def test_parse_amount_acepta_coma_y_punto(text: str, cents: int) -> None:
    assert parse_amount(text) == cents


@pytest.mark.parametrize(
    "text",
    [
        "0",
        "0,00",
        "-3",
        "45,505",
        "1.234,56",
        "4 5",
        "",
        "45.",
        ",5",
        "45,5,0",
        "٤٥",
        " 45",
    ],
)
def test_parse_amount_rechaza_lo_demas(text: str) -> None:
    with pytest.raises(TripError) as error:
        parse_amount(text)
    assert str(error.value) == f"importe no válido «{text}»"


def test_parse_amount_no_pierde_centimos_con_importes_grandes() -> None:
    # Con float, 12345678901234567.89 perdería los céntimos.
    assert parse_amount("12345678901234567,89") == 1234567890123456789


def test_parse_amount_con_demasiados_digitos_da_trip_error() -> None:
    with pytest.raises(TripError):
        parse_amount("9" * 5000)


# --- load -----------------------------------------------------------------------


def test_load_devuelve_personas_y_gastos_en_su_orden(tmp_path: Path) -> None:
    path = write_json(tmp_path / "viaje.json", valid())
    assert load(path) == Trip(
        people=("Ana", "Luis", "Pedro"),
        expenses=(
            Expense(payer="Ana", cents=4500, concept="cena"),
            Expense(payer="Luis", cents=1250, concept=""),
            Expense(payer="Pedro", cents=300, concept="pan"),
        ),
    )


def test_load_devuelve_el_nombre_declarado_aunque_quien_cambie_mayusculas(
    tmp_path: Path,
) -> None:
    # Nota de Pedro: «ana» con «Ana» declarada se devuelve como «Ana».
    data = valid()
    data["gastos"][0]["quien"] = "ana"
    data["gastos"][1]["quien"] = " LUIS "
    trip = load(write_json(tmp_path / "viaje.json", data))
    assert [expense.payer for expense in trip.expenses] == ["Ana", "Luis", "Pedro"]
    assert all(expense.payer in trip.people for expense in trip.expenses)


def test_load_quita_los_espacios_exteriores_de_las_personas(tmp_path: Path) -> None:
    data = valid()
    data["personas"] = [" Ana ", "Luis", "Pedro"]
    assert load(write_json(tmp_path / "viaje.json", data)).people == (
        "Ana",
        "Luis",
        "Pedro",
    )


@pytest.mark.parametrize(
    ("amount", "cents"), [("45", 4500), ("45.5", 4550), ("45.50", 4550)]
)
def test_load_acepta_importes_con_punto(
    tmp_path: Path, amount: str, cents: int
) -> None:
    data = valid()
    data["gastos"][2]["importe"] = amount
    assert load(write_json(tmp_path / "viaje.json", data)).expenses[2].cents == cents


def broken(change: str) -> dict[str, Any]:
    """Un viaje válido con un cambio, escrito como código de Python sobre «data»."""
    data = valid()
    exec(change, {"data": data})
    return data


# (cambio sobre el viaje válido, mensaje tras la ruta), en el orden de la tabla.
TABLE = [
    ("data['extra'] = 1", ": clave desconocida «extra»"),
    ("del data['personas']", ": falta la clave «personas»"),
    ("del data['version']", ": falta la clave «version»"),
    ("data['gastos'][2]['importes'] = '1'", ", gasto 3: clave desconocida «importes»"),
    ("del data['gastos'][2]['concepto']", ", gasto 3: falta la clave «concepto»"),
    ("data['version'] = 2", ": versión 2 no soportada"),
    ("data['version'] = None", ": versión null no soportada"),
    ("data['version'] = '1'", ': versión "1" no soportada'),
    ("data['version'] = True", ": versión true no soportada"),
    ("data['personas'] = 'Ana'", ": «personas» debe ser una lista"),
    ("data['gastos'] = None", ": «gastos» debe ser una lista"),
    ("data['personas'][1] = 3", ", persona 2: el nombre debe ser un texto"),
    ("data['personas'] = ['Ana']", ": un viaje tiene de 2 a 12 personas"),
    ("data['personas'] = []", ": un viaje tiene de 2 a 12 personas"),
    (
        "data['personas'] = [f'P{n}' for n in range(13)]",
        ": un viaje tiene de 2 a 12 personas",
    ),
    ("data['personas'][1] = ''", ": nombre vacío"),
    ("data['personas'][1] = '   '", ": nombre vacío"),
    ("data['personas'][1] = 'ana'", ": «ana» está repetido"),
    ("data['personas'][2] = ' ANA '", ": «ANA» está repetido"),
    ("data['gastos'][2] = ['Ana', '3']", ", gasto 3: debe ser un objeto"),
    ("data['gastos'][2]['quien'] = 7", ", gasto 3: «quien» debe ser un texto"),
    ("data['gastos'][2]['quien'] = 'Marta'", ", gasto 3: «Marta» no es del viaje"),
    ("data['gastos'][2]['importe'] = '45,50'", ", gasto 3: importe no válido «45,50»"),
    ("data['gastos'][2]['importe'] = '0.00'", ", gasto 3: importe no válido «0.00»"),
    ("data['gastos'][2]['importe'] = '-3'", ", gasto 3: importe no válido «-3»"),
    (
        "data['gastos'][2]['importe'] = '45.505'",
        ", gasto 3: importe no válido «45.505»",
    ),
    ("data['gastos'][2]['importe'] = '٤٥'", ", gasto 3: importe no válido «٤٥»"),
    ("data['gastos'][2]['importe'] = 45", ", gasto 3: importe no válido «45»"),
    (
        "data['gastos'][2]['concepto'] = None",
        ", gasto 3: el concepto debe ser un texto",
    ),
]


@pytest.mark.parametrize(("change", "message"), TABLE)
def test_load_rechaza_cada_caso_de_la_tabla(
    tmp_path: Path, change: str, message: str
) -> None:
    path = write_json(tmp_path / "viaje.json", broken(change))
    assert load_error(path) == f"{path}{message}"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("null", ": el viaje debe ser un objeto JSON"),
        ("[]", ": el viaje debe ser un objeto JSON"),
        ("3", ": el viaje debe ser un objeto JSON"),
        ('"viaje"', ": el viaje debe ser un objeto JSON"),
        (
            '{"version": 1.0, "personas": [], "gastos": []}',
            ": versión 1.0 no soportada",
        ),
        (
            '{"version": 1.00, "personas": [], "gastos": []}',
            ": versión 1.00 no soportada",
        ),
        (
            '{"version": NaN, "personas": [], "gastos": []}',
            ": versión NaN no soportada",
        ),
        ('{\n  "version": 1,\n  x\n}', ", línea 3: no es JSON válido"),
        ("", ", línea 1: no es JSON válido"),
        ("\ufeff{}", ", línea 1: no es JSON válido"),
    ],
)
def test_load_con_json_de_forma_incorrecta_da_trip_error(
    tmp_path: Path, text: str, message: str
) -> None:
    path = tmp_path / "viaje.json"
    path.write_text(text, encoding="utf-8")
    assert load_error(path) == f"{path}{message}"


def test_load_con_un_entero_gigante_da_trip_error(tmp_path: Path) -> None:
    path = tmp_path / "viaje.json"
    huge = "9" * 5000
    path.write_text(f'{{"version": 1, "personas": [{huge}, "Ana"], "gastos": []}}')
    assert load_error(path) == f"{path}, persona 1: el nombre debe ser un texto"
    path.write_text(f'{{"version": {huge}, "personas": [], "gastos": []}}')
    assert load_error(path) == f"{path}: versión {huge} no soportada"


def test_load_con_json_muy_anidado_da_trip_error(tmp_path: Path) -> None:
    path = tmp_path / "viaje.json"
    path.write_text("[" * 200_000)
    assert load_error(path) == f"{path}, línea 1: no es JSON válido"


def test_load_se_queda_con_el_primer_problema(tmp_path: Path) -> None:
    data = valid()
    data["version"] = 2
    data["personas"] = "Ana"
    data["gastos"][0]["concepto"] = None
    data["gastos"][1]["quien"] = "Marta"
    path = write_json(tmp_path / "viaje.json", data)
    assert load_error(path) == f"{path}: versión 2 no soportada"
    data["version"] = 1
    data["personas"] = ["Ana", "Luis", "Pedro"]
    write_json(path, data)
    assert load_error(path) == f"{path}, gasto 1: el concepto debe ser un texto"


def random_value(rng: random.Random, depth: int = 0) -> object:
    kinds = ["null", "bool", "int", "float", "str", "name"]
    if depth < 2:
        kinds += ["list", "dict"]
    kind = rng.choice(kinds)
    if kind == "null":
        return None
    if kind == "bool":
        return rng.random() < 0.5
    if kind == "int":
        return rng.randint(-3, 3)
    if kind == "float":
        return rng.choice([0.5, 1.0, -2.25])
    if kind == "str":
        return rng.choice(["", " ", "1", "45,50", "45.5", "x"])
    if kind == "name":
        return rng.choice(["Ana", "ana", "Luis", "Marta"])
    if kind == "list":
        return [random_value(rng, depth + 1) for _ in range(rng.randint(0, 3))]
    keys = ["quien", "importe", "concepto", "otra"]
    return {key: random_value(rng, depth + 1) for key in rng.sample(keys, 3)}


def test_load_solo_lanza_trip_error_con_contenido_aleatorio(tmp_path: Path) -> None:
    rng = random.Random(1)
    path = tmp_path / "viaje.json"
    for _ in range(2000):
        data = valid()
        target = rng.choice(
            ["raiz", "version", "personas", "persona", "gastos", "gasto"]
        )
        value = random_value(rng)
        if target == "raiz":
            data = value
        elif target in ("version", "personas", "gastos"):
            data[target] = value
        elif target == "persona":
            data["personas"][rng.randrange(3)] = value
        else:
            data["gastos"][rng.randrange(3)][
                rng.choice(["quien", "importe", "concepto"])
            ] = value
        write_json(path, data)
        try:
            load(path)
        except TripError:
            pass


def test_load_sin_fichero(tmp_path: Path) -> None:
    path = tmp_path / "viaje.json"
    assert load_error(path) == f"{path}: no existe; créalo con «reparto nuevo»"


def test_load_con_una_carpeta_en_lugar_del_fichero(tmp_path: Path) -> None:
    path = tmp_path / "viaje.json"
    path.mkdir()
    assert load_error(path) == f"{path}: es una carpeta"


def test_load_sin_permiso_de_lectura(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_json(tmp_path / "viaje.json", valid())

    def denied(*args: object, **kwargs: object) -> str:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "read_text", denied)
    assert load_error(path) == f"{path}: no hay permiso"


def test_load_con_otro_fallo_de_lectura(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_json(tmp_path / "viaje.json", valid())

    def broken_disk(*args: object, **kwargs: object) -> str:
        raise OSError(5, "Input/output error")

    monkeypatch.setattr(Path, "read_text", broken_disk)
    assert load_error(path) == f"{path}: no se puede leer"


def test_load_de_un_fichero_que_no_es_utf8(tmp_path: Path) -> None:
    path = tmp_path / "viaje.json"
    path.write_bytes('{"version": 1, "personas": ["Begoña"]}'.encode("latin-1"))
    assert load_error(path) == f"{path}: no se puede leer"
