# menairos-demo — diseño

> **Estado:** borrador (2026-12-02). Lo escribe `/crear-spec` (fases 4 a 6); los encabezados son
> fijos.

## Arquitectura

Una sola orden de terminal, `reparto`, sin servidor ni red. Cada invocación lee el fichero del viaje,
hace su trabajo y, si apunta algo, lo vuelve a escribir entero. Las piezas, de fuera a dentro:

```
reparto (cli) ──► trip (almacén: viaje.json)
      │
      └──────► ledger (balance en céntimos) ──► settle (mínimo exacto)
```

`cli` es la única pieza que habla con la terminal; `ledger` y `settle` son funciones puras sobre
enteros en céntimos, sin ficheros ni salida, para poder probarlas solas. Módulos en
`src/menairos_demo/`, el paquete que genera la plantilla `python-uv`: `cli.py`, `trip.py`,
`ledger.py` y `settle.py`. La orden se llama `reparto` (`[project.scripts]` en `pyproject.toml`). El código va en inglés
(`idioma_codigo = "en"`); las órdenes, los mensajes y las claves de `viaje.json`, en español.

## Componentes

### cli

Define las cuatro órdenes con `argparse`:

| Orden | Caso de uso | Hace |
| --- | --- | --- |
| `reparto nuevo NOMBRE…` | CU-01 | Crea el viaje con esas personas (de 2 a 12, sin repetir) y las lista. Si el fichero ya existe, da error y no lo toca. |
| `reparto apunta QUIEN IMPORTE [CONCEPTO…]` | CU-02 | Añade el gasto y lo repite como confirmación. |
| `reparto balance` | CU-03 | Por persona: pagado, le tocaba y saldo (+ le deben, − debe). |
| `reparto pagos` | CU-04 | Una línea por pago, «Ana paga 12,34 € a Luis», o «Nadie debe nada». |

Todas aceptan `--viaje RUTA`, antes o después de la orden (por defecto, `viaje.json` en la carpeta actual). Los importes se
escriben con coma o punto decimal y como mucho dos decimales; se muestran con coma y «€». Códigos de
salida: 0 si va bien, 1 si los datos no son válidos (fichero, persona o importe), con un mensaje que
dice qué falla, y 2 si la orden está mal escrita (lo da `argparse`). Depende de `trip`, `ledger` y
`settle`.

### trip (almacén)

Lee, valida y escribe el fichero del viaje. Expone `load(path) -> Trip`, `create(path, people)` y
`add_expense(path, expense)`. Al leer comprueba todo lo de §Datos y, si algo falla, lanza un error que dice
qué (la línea, si el JSON está roto; el número de gasto, si un gasto no es válido). Escribe siempre en un
temporal propio de cada escritura en la misma carpeta (`.viaje.json.XXXXXXXX.tmp`, con `tempfile.mkstemp`)
y lo publica sin dejar nunca un fichero a medias: `create` con `os.link`, que no pisa un destino que ya
exista, y `add_expense` con `os.replace`.
Depende solo de la biblioteca estándar.

### ledger (cuentas)

Calcula el balance: `balances(trip) -> dict[str, Balance]` con lo pagado, lo que le tocaba y el
saldo, todo en céntimos enteros. Cada gasto se divide a partes iguales entre todas las personas; los
céntimos que sobran de la división entera se suman a la parte de quien pagó el gasto (10,00 € entre
3: 333, 333 y 334 céntimos, estos últimos para quien pagó). Por construcción, los saldos suman 0.

### settle (pagos)

Calcula el mínimo exacto de pagos: `settle(balances) -> list[Payment]`. Con *k* personas de saldo distinto
de cero, el mínimo es *k* menos el mayor número de grupos disjuntos que se saldan entre sí (suma 0).
Ese máximo se busca por programación dinámica sobre los subconjuntos (como mucho 2¹² = 4.096); dentro
de cada grupo se salda casando al que más debe con al que más le deben, lo que da *tamaño − 1* pagos.
Ante empates manda el orden en que se declararon las personas, así que el resultado es siempre el
mismo para los mismos datos.

## Datos

Un fichero JSON por viaje, `viaje.json` en la carpeta actual salvo que se indique `--viaje RUTA`,
en UTF-8 y con sangría de dos espacios para que se lea y se edite a mano:

```json
{
  "version": 1,
  "personas": ["Ana", "Luis", "Pedro"],
  "gastos": [
    {"quien": "Ana", "importe": "45.00", "concepto": "cena"}
  ]
}
```

- **`version`:** el entero 1; otro valor o tipo es un error, para poder cambiar el formato más adelante.
- **`personas`:** de 2 a 12 nombres no vacíos y sin repetir; «Ana» y «ana» cuentan como el mismo, y
  se rechaza. El orden es el de declaración y desempata los pagos.
- **`gastos`:** en el orden en que se apuntaron. `quien` debe estar en `personas`; `importe` es un
  texto con punto decimal y como mucho dos decimales, mayor que 0 (nunca un número de coma flotante);
  `concepto` es un texto, que puede estar vacío.

No se guardan los balances ni los pagos: se calculan cada vez. No hay datos personales más allá de
nombres de pila e importes, y no salen del portátil.

## Stack

- **Lenguaje:** Python 3.14, gestionado con uv.
- **Plantillas de Menairos:** `base` y `python-uv` (formato, lint, tipos y pruebas ya incluidos).
- **Dependencias en ejecución:** ninguna fuera de la biblioteca estándar; `argparse` para las órdenes
  y cálculo exacto al céntimo (`decimal` o enteros en céntimos, a fijar en la fase 5).
- **Dependencias de desarrollo:** las que traiga la plantilla `python-uv`.

La decisión y sus alternativas (Rust, Go, Python con bibliotecas de terceros) están en
[ADR 0001](decisiones/0001-python-con-uv.md).

## Entornos

- **Desarrollo y pruebas:** por defecto, en sesiones en la nube de Claude Code. Las pruebas trabajan
  en carpetas temporales con su propio `viaje.json` (vía `--viaje`), así que nunca tocan un viaje
  real de Pedro.
- **Uso:** en el portátil de Pedro, con la orden instalada desde una copia local del repo con
  `uv tool install .`. Para actualizarla, se actualiza la copia y se ejecuta
  `uv tool install --reinstall .`. No hay servidores ni despliegue.
- **Medición de los 0,5 s:** en el portátil de Pedro, con la orden instalada y un viaje de prueba de
  12 personas y 500 gastos en una carpeta temporal.
- **Repo:** `pdromer0/menairos-demo`, público; lo crea `/preparar-entorno`. Los viajes reales no se
  suben: `viaje.json` y sus temporales (`.viaje.json.*.tmp`) van al `.gitignore`.
- **Modo de trabajo:** manual por defecto. El agente prepara el plan de cada tarea y Pedro lo aprueba
  antes de implementarla.

## Coste

0 € en licencias, servicios y alojamiento: todo es software libre y corre en el portátil de Pedro,
sin servicios externos. No cuenta el tiempo de Pedro ni el coste de la IA.

## Riesgos

| Riesgo | Probabilidad | Impacto | Qué se hace |
| --- | --- | --- | --- |
| El mínimo de pagos sale mal en algún caso (algoritmo sutil) | Media | Alto: rompe la promesa del producto | Pruebas con viajes de solución conocida, comparación con fuerza bruta en viajes pequeños y comprobación de que tras los pagos todos quedan a 0. |
| Python tarda en arrancar más de 0,5 s en el portátil | Baja | Medio | Prueba de tiempos con 12 personas y 500 gastos; si falla, importar solo lo necesario en cada orden. |
| Al editar a mano, el fichero queda roto o con datos no válidos | Media | Medio | La orden valida al leer y dice qué falla y dónde, sin escribir nada; la escritura es atómica. |
| Dos `apunta` a la vez sobre el mismo viaje y se pierde un gasto | Muy baja | Medio | Fuera de alcance: un solo usuario lanza las órdenes una a una, y un cerrojo de fichero (`fcntl`) no existe en Windows. El temporal único y `create` sin pisar evitan dañar un fichero ajeno. |
| Errores de céntimos al dividir | Baja | Alto | Todo en enteros en céntimos y regla fija de sobrantes; prueba de que los saldos suman 0 en todo viaje. |
| Falta Python 3.14 o uv en el portátil | Baja | Bajo | Instalarlos una vez con red; lo cubre el hito 0. |
