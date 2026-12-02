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

- **CU-01 · Empezar un viaje.** Pedro crea el viaje con la lista de personas que van (como mucho
  12); obtiene un viaje vacío, listo para apuntar gastos, y la orden confirma quiénes son.
- **CU-02 · Apuntar un gasto.** Pedro indica quién pagó, cuánto y en qué concepto; el gasto queda
  guardado con los demás del viaje y la orden confirma lo apuntado. Si quien pagó no es una persona
  del viaje, la orden da error y no apunta nada.
- **CU-03 · Ver el balance.** Pedro pide el balance y obtiene, por cada persona, cuánto pagó, cuánto
  le tocaba y cuánto le deben o debe.
- **CU-04 · Ver los pagos para saldar.** Pedro pide los pagos y obtiene la lista «X paga N € a Y» con
  el menor número de pagos con el que todos quedan en paz.

## Alcance

**Entra:**

- CU-01 a CU-04: empezar un viaje, apuntar un gasto, ver el balance y ver los pagos para saldar.
- Un viaje a la vez: un fichero de gastos por viaje.
- Las personas del viaje se declaran al empezarlo; un gasto pagado por alguien que no está en la
  lista da error. Motivo: así no se cuela una persona de más por un nombre mal escrito.
- Cada gasto se reparte **a partes iguales entre todas las personas del viaje**. Motivo: basta con
  «quién pagó, cuánto, concepto» y cubre el caso más común.
- **El mínimo exacto de pagos**, no una aproximación. Motivo: es lo que promete la visión y se
  comprueba con casos de solución conocida; a cambio, el viaje tiene un tope de personas
  (§Restricciones).
- Una sola moneda, el euro: importes con dos decimales, mostrados con «€»; nombres de persona libres.

**Queda fuera** (motivo común: es una prueba de Menairos y se mantiene corta):

- Repartos desiguales: gastos de solo una parte del grupo, pesos o importes por persona.
- Borrar o editar gastos desde la orden: se corrige editando el fichero a mano o apuntando otro gasto.
- Cambiar las personas de un viaje ya empezado: se corrige editando el fichero a mano.
- Varias monedas y conversión entre ellas.
- Varios usuarios, compartir datos o sincronizar entre equipos.
- Registrar los pagos ya hechos para saldar.

## Restricciones

- **Sin red:** funciona sin conexión y sin servicios externos; los datos se quedan en el portátil
  de Pedro.
- **Coste:** 0 € en licencias, servicios y alojamiento.
- **Tamaño del viaje:** como mucho 12 personas, que es lo que permite calcular el mínimo exacto en
  poco tiempo; al empezar un viaje con más, la orden lo dice y no lo crea.
- **Céntimos:** todo cálculo es exacto al céntimo (sin errores de coma flotante). Cuando un gasto no
  se divide en céntimos exactos entre todos, los céntimos sobrantes se asignan con una regla fija y
  reproducible, que se define en la fase 5.

## Criterios de éxito

1. Con un conjunto de viajes de prueba de solución conocida, los pagos dejan a todos en paz al
   céntimo y su número es el mínimo esperado en todos los casos.
2. En todo viaje, la suma de los balances es exactamente 0,00.
3. Cada orden (empezar, apuntar, balance, pagos) responde en menos de 0,5 s con 12 personas y 500 gastos.
4. Pedro, con los gastos de un viaje real, da la lista de pagos por buena para pasarla al grupo.
