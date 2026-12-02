# menairos-demo — producto

> **Estado:** borrador (2026-12-02). Lo escribe `/crear-spec` (fase 2); los encabezados son fijos.

## Visión

**reparto** es una orden de terminal que lee los gastos de un viaje entre amigos (quién pagó qué) y
dice quién paga a quién para quedar en paz, con el menor número de pagos posible. Quien lleva las
cuentas del viaje deja de hacer el cálculo a mano: apunta los gastos, ejecuta la orden y pasa al
grupo la lista de pagos.

Es, además, un proyecto de prueba de Menairos: se elige pequeño y comprobable para recorrer el flujo
completo, no para competir con otras herramientas.

## Problema

Al acabar un viaje hay que saldar cuentas: cada uno ha pagado cosas distintas y nadie sabe cuánto
debe ni a quién. Hoy lo hace a mano o en una hoja de cálculo quien lleva las cuentas: suma lo que
pagó cada uno, calcula cuánto le toca a cada uno y reparte las diferencias. Así salen más transferencias de
las necesarias (pagos cruzados del tipo «A paga a B y B paga a C»), y es fácil equivocarse al sumar
o al cuadrar.

## Usuarios

Un solo usuario: **Pedro**, que lleva las cuentas del viaje y es el único que ejecuta la orden, en
su terminal. Los amigos le dicen lo que han pagado y reciben de él la lista de pagos; no usan
reparto.

Pedro necesita apuntar cada gasto en el momento sin pensar en el cálculo, comprobar a ojo que las
cuentas cuadran y, al final, una lista corta de pagos que pueda pasar al grupo tal cual.

## Casos de uso

- **CU-01 · Apuntar un gasto.** Pedro indica quién pagó, cuánto y en qué concepto; el gasto queda
  guardado con los demás del viaje y la orden confirma lo apuntado.
- **CU-02 · Ver el balance.** Pedro pide el balance y obtiene, por cada persona, cuánto pagó, cuánto
  le tocaba y cuánto le deben o debe.
- **CU-03 · Ver los pagos para saldar.** Pedro pide los pagos y obtiene la lista «X paga N € a Y» con
  el menor número de pagos con el que todos quedan en paz.

## Alcance

<!-- Qué entra y qué queda fuera, con el motivo. -->

## Restricciones

<!-- Límites de coste, plataforma, datos, plazos o legales. -->

## Criterios de éxito

<!-- Cómo se sabrá que el producto cumple, con medidas comprobables. -->
