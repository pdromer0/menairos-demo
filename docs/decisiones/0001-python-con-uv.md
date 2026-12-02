# ADR 0001 — Python con uv

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Tipo:** stack
- **Decidido por:** pedro
- **Reversibilidad:** alta mientras no haya código; después, cambiar de lenguaje obliga a reescribir
  la orden y su cálculo.

## Contexto

`reparto` es una orden de terminal para un solo usuario que funciona sin red, cuesta 0 € y guarda
cada viaje en un fichero del portátil. Calcula con exactitud al céntimo y busca el mínimo exacto de
pagos para viajes de hasta 12 personas; cada orden debe responder en menos de 0,5 s con 12 personas
y 500 gastos. Menairos tiene en esta versión las plantillas `base` y `python-uv`.

## Decisión

Usar Python 3.14 con uv y las plantillas `base` y `python-uv` de Menairos. En ejecución, solo la
biblioteca estándar: `argparse` para las órdenes, `decimal` (o enteros en céntimos) para el dinero
y la biblioteca estándar para guardar los datos y buscar el mínimo de pagos.

## Alternativas consideradas

- **Rust.** A favor: un solo binario, muy rápido y con tipos estrictos para el dinero. En contra: no
  hay plantilla, así que el hito 0 tendría que crearla, y la prueba se alarga en algo ajeno a
  reparto.
- **Go.** A favor: un solo binario y un lenguaje sencillo. En contra: tampoco hay plantilla, con el
  mismo coste que Rust.
- **Python con bibliotecas de terceros** (por ejemplo, `typer` para las órdenes). A favor: el código
  de las órdenes queda más corto. En contra: añade dependencias y su mantenimiento a una prueba, y
  `argparse` basta.

## Consecuencias

- La plantilla ya trae el formato, el lint, los tipos y las pruebas; el hito 0 no crea ninguna.
- Se necesitan Python 3.14 y uv en el portátil de Pedro; descargarlos puede requerir red una vez.
- Python tarda algo en arrancar y la búsqueda del mínimo exacto crece deprisa con las personas: el
  límite de 0,5 s con 12 personas no se ha medido y hay que comprobarlo con una prueba.
