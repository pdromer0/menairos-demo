"""Pruebas del almacén del viaje (T-01)."""

import pytest

from menairos_demo.trip import TripError, parse_amount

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
