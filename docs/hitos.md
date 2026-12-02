# menairos-demo — hitos

> **Estado:** borrador (2026-12-02). Un `##` por hito, con sus cuatro `###` fijos.

## Vista general

Después del hito 0 (el entorno, que prepara `/preparar-entorno`), un solo hito lleva todo el alcance:

- **Hito 1 — La orden reparto:** empezar un viaje, apuntar sus gastos, ver el balance de cada persona
  y ver el mínimo exacto de pagos para saldar (CU-01 a CU-04).

## Hito 1 — La orden reparto

### Objetivo

Pedro puede instalar `reparto` en su portátil, empezar un viaje con sus personas, apuntar cada gasto
y, al final, ver el balance de cada uno y la lista mínima de pagos para que todos queden en paz, lista
para pasarla al grupo (CU-01 a CU-04).

### Contenido

- **Pagos:** el mínimo exacto de pagos a partir de los saldos, con empates resueltos por el orden de
  las personas, y el conjunto de viajes de prueba de solución conocida. Es el bloque más delicado.
- **Almacén:** crear, leer, validar y escribir `viaje.json` (escritura atómica), con mensajes que
  dicen qué falla y dónde.
- **Cuentas:** el balance de cada persona en céntimos, con los sobrantes para quien pagó.
- **Orden:** `reparto nuevo`, `apunta`, `balance` y `pagos`, con `--viaje`, sus salidas, sus errores
  y códigos de salida, y su instalación con `uv tool install .`.
- **Medición:** una orden preparada que genera un viaje de 12 personas y 500 gastos en una carpeta
  temporal, ejecuta las cuatro órdenes con la orden instalada y muestra sus tiempos.

### Criterios de salida

- CU-01 a CU-04 funcionan con `reparto` instalada en el portátil de Pedro.
- En todos los viajes de prueba, `reparto pagos` da el número mínimo de pagos esperado y, aplicados
  los pagos, todos los saldos quedan en 0 al céntimo.
- En todo viaje de prueba, los saldos de `reparto balance` suman exactamente 0,00 €.
- Con un `viaje.json` roto o con datos no válidos, con una persona que no está en el viaje o con un
  importe no válido, la orden sale con 1, dice qué falla y no modifica el fichero.
- En el portátil de Pedro, con la orden instalada, cada una de las cuatro órdenes responde en menos de
  0,5 s con 12 personas y 500 gastos.
- Los pasos ✅ de la demo pasan y Pedro da por buenos los 👁.

### Demo funcional

Los pasos ✅ usan carpetas temporales y viajes de prueba; los 👁 se hacen en el portátil de Pedro.

- ✅ `reparto nuevo Ana Luis Pedro` crea el viaje y lista sus personas; repetirlo con el fichero ya
  creado da error y no lo toca; con 13 personas o con un nombre repetido, no lo crea.
- ✅ `reparto apunta` añade cada gasto y lo confirma; con alguien que no está en el viaje o un importe
  no válido, sale con 1 y el fichero no cambia.
- ✅ `reparto balance` coincide con los viajes de prueba, incluidos los céntimos sobrantes, y sus
  saldos suman 0,00 €.
- ✅ `reparto pagos` da el mínimo esperado en todos los viajes de prueba y deja todos los saldos en 0.
- ✅ Con un `viaje.json` roto a mano, cada orden sale con 1 sin tocarlo: `apunta`, `balance` y `pagos`
  dicen qué falla y dónde, y `nuevo`, que ya existe.
- 👁 Pedro instala `reparto` con `uv tool install .`, mete los gastos de un viaje real y da por buena
  la lista de `reparto pagos` para pasarla al grupo.
- 👁 Pedro ejecuta la orden de medición en su portátil y comprueba que todas las órdenes bajan de 0,5 s.
