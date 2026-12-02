# menairos-demo — diseño

> **Estado:** borrador (2026-12-02). Lo escribe `/crear-spec` (fases 4 a 6); los encabezados son
> fijos.

## Arquitectura

<!-- Las piezas del sistema y cómo se relacionan; un diagrama si ayuda. -->

## Componentes

<!-- Un apartado por componente: qué hace, qué expone y de qué depende. -->

## Datos

<!-- Qué datos se guardan, dónde y con qué formato. -->

## Stack

- **Lenguaje:** Python 3.14, gestionado con uv.
- **Plantillas de Menairos:** `base` y `python-uv` (formato, lint, tipos y pruebas ya incluidos).
- **Dependencias en ejecución:** ninguna fuera de la biblioteca estándar; `argparse` para las órdenes
  y cálculo exacto al céntimo (`decimal` o enteros en céntimos, a fijar en la fase 5).
- **Dependencias de desarrollo:** las que traiga la plantilla `python-uv`.

La decisión y sus alternativas (Rust, Go, Python con bibliotecas de terceros) están en
[ADR 0001](decisiones/0001-python-con-uv.md).

## Entornos

<!-- Dónde se desarrolla, se prueba y se ejecuta. -->

## Coste

0 € en licencias, servicios y alojamiento: todo es software libre y corre en el portátil de Pedro,
sin servicios externos. No cuenta el tiempo de Pedro ni el coste de la IA.

## Riesgos

<!-- Cada riesgo, su probabilidad, su impacto y qué se hace si ocurre. -->
