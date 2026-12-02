"""Test de humo: el paquete se importa."""

import menairos_demo


def test_el_paquete_se_importa() -> None:
    assert menairos_demo.__version__ == "0.1.0"
