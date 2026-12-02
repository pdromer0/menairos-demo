# Hito 1 — La orden reparto

> **Estado:** borrador (2026-12-02). Tareas: `hito-1.tareas.yaml`. Objetivo,
> criterios de salida y demo funcional: `../hitos.md`.

## Objetivo

Construir `reparto` con sus cuatro órdenes, `nuevo`, `apunta`, `balance` y `pagos` (CU-01 a CU-04),
para que Pedro pueda llevar las cuentas de un viaje y obtener el mínimo exacto de pagos con el que
todos quedan en paz. También se construye la orden que mide si se cumple el límite de 0,5 s.

El hito parte del entorno que prepara `/preparar-entorno` en el hito 0. El código va en el paquete
`menairos_demo` (`src/menairos_demo/`), el que genera la plantilla `python-uv`, y en ejecución solo
usa la biblioteca estándar. El código va en inglés; las órdenes, los mensajes y las claves de
`viaje.json`, en español. La arquitectura y el formato de los datos están en
[`diseno.md`](../diseno.md).

Las cuatro tareas: T-01 (almacén) y T-02 (cuentas y pagos) no dependen entre sí y no se importan una a
otra; T-03 (orden) las une, y T-04 (medición) mide la orden de T-03 ya instalada.

## Almacén

Es el módulo `src/menairos_demo/trip.py`, el único que accede al fichero del viaje. El formato es el
de [`diseno.md` §Datos](../diseno.md#datos). Expone:

- `Expense`: dataclass inmutable con `payer: str`, `cents: int` y `concept: str`.
- `Trip`: dataclass inmutable con `people: tuple[str, ...]` (en el orden de declaración) y
  `expenses: tuple[Expense, ...]` (en el orden en que se apuntaron).
- `parse_amount(text: str) -> int`: convierte un importe escrito en céntimos. Acepta dígitos, y
  opcionalmente una coma o un punto seguidos de uno o dos dígitos: `45`, `45,5`, `45.50`. Rechaza el
  resto (`0`, `-3`, `45,505`, `1.234,56`, `4 5`, vacío) con `TripError`. El importe debe ser mayor
  que 0. Nunca pasa por `float`. Es el formato de lo que se escribe en la terminal; su `TripError`
  lleva solo el motivo (`importe no válido «4,5,0»`), sin ruta, porque la función no la conoce.
- `load(path: Path) -> Trip`: lee y valida el viaje.
- `create(path: Path, people: Sequence[str]) -> Trip`: crea el viaje sin gastos.
- `add_expense(path: Path, payer: str, cents: int, concept: str) -> Expense`: lee el viaje, añade el
  gasto al final y lo escribe; devuelve el gasto tal como se guardó. Antes de escribir valida el gasto
  nuevo con las mismas reglas que `load`: `payer` es del viaje, `cents` es un `int` (no `bool`) mayor
  que 0 y `concept` es un texto. Si algo falla, da `TripError` (`importe no válido: N céntimos`, `el
  concepto debe ser un texto`) y el fichero no cambia, para que nunca se guarde un viaje que `load`
  rechace después.
- `TripError`: la excepción de todo lo que falla, con un mensaje en español que dice la ruta y el
  problema (y, si toca, la línea o el número de gasto). La excepción es la de `parse_amount`, que no
  lleva ruta: si el importe viene del fichero, `load` le añade la ruta y el número de gasto; si viene
  de la terminal, la orden muestra el motivo tal cual, porque el fichero no tiene la culpa.

**Validación al leer** (`load`, y también `add_expense` antes de escribir). Cada regla da un
`TripError` con su motivo:

| Caso | Mensaje (tras la ruta) |
| --- | --- |
| El fichero no existe | `no existe; créalo con «reparto nuevo»` |
| No es JSON válido | `línea N: no es JSON válido` |
| La raíz no es un objeto | `el viaje debe ser un objeto JSON` |
| Falta una clave o hay una que no se conoce, en el viaje o en un gasto | `falta la clave «personas»`, `gasto 3: clave desconocida «importes»` |
| `version` no es el entero 1 (tampoco valen `1.0`, `"1"` ni `true`) | `versión N no soportada`, con el valor tal como está escrito |
| `personas` o `gastos` no es una lista | `«personas» debe ser una lista`, `«gastos» debe ser una lista` |
| Una persona no es un texto | `persona 2: el nombre debe ser un texto` |
| Menos de 2 o más de 12 personas | `un viaje tiene de 2 a 12 personas` |
| Un nombre vacío o repetido (sin distinguir mayúsculas) | `nombre vacío`, `«ana» está repetido` |
| Un gasto no es un objeto | `gasto 3: debe ser un objeto` |
| En un gasto, `quien` no es un texto | `gasto 3: «quien» debe ser un texto` |
| En un gasto, quien pagó no está en el viaje | `gasto 3: «Marta» no es del viaje` |
| En un gasto, el importe no es un texto de dígitos con, opcionalmente, un punto y uno o dos decimales, mayor que 0 (la coma no vale en el fichero) | `gasto 3: importe no válido «45,50»` |
| En un gasto, el concepto no es un texto | `gasto 3: el concepto debe ser un texto` |

Las personas y los gastos se numeran desde 1. Las reglas se comprueban en el orden de la tabla y, si
hay varios problemas, basta con el primero. Ningún contenido del fichero, por mal formado que esté,
produce una excepción de Python distinta de `TripError`.

**Nombres.** Al crear, a cada nombre se le quitan los espacios del principio y del final (`" Ana "`
se guarda como `"Ana"`) y después se rechazan los vacíos y los repetidos sin distinguir mayúsculas:
`" Ana "` y `"ana"` chocan. Al apuntar, a `payer` se le quitan igual los espacios exteriores, se
busca sin distinguir mayúsculas y el gasto se guarda con el nombre declarado: `ana` apunta a `Ana`.

**Escritura.** `create` y `add_expense` escriben el JSON completo (UTF-8, sangría de dos espacios,
`ensure_ascii=False`, importes como `"45.00"`) en un temporal propio de cada escritura, en la misma
carpeta, creado con `tempfile.mkstemp(dir=carpeta, prefix=".NOMBRE.", suffix=".tmp")` (para
`viaje.json`, `.viaje.json.XXXXXXXX.tmp`), de modo que nunca abre ni trunca un fichero que ya
existía. Después lo publica:

- `create` lo enlaza con `os.link(temporal, RUTA)`, que falla si el destino ya existe, y luego borra
  el temporal. Si el fichero ya existía, también si apareció entre la comprobación y la publicación,
  da `TripError` (`ya existe; no se toca`) y el fichero existente queda intacto.
- `add_expense` lo cambia por el original con `os.replace`.

Si algo falla al escribir o al publicar, el original queda como estaba, se borra el temporal y se
lanza `TripError`. Si `create` ya publicó con `os.link` y lo único que falla es borrar el temporal,
`create` termina bien: el viaje está creado y es válido, y el temporal sobrante (que `.gitignore` ya
ignora) se deja; la garantía de no dejar temporal no cubre ese caso. Dos `apunta` simultáneos sobre el mismo viaje quedan fuera de alcance (un solo usuario
lanza las órdenes una a una; ver [`diseno.md` §Riesgos](../diseno.md#riesgos)): no hay cerrojo. Los
fallos de lectura o escritura del sistema (permisos, una carpeta en lugar del fichero) dan
`TripError` con un motivo propio en español (`no hay permiso`, `es una carpeta`, `no se puede leer`,
`no se puede escribir`), no el de Python.

## Cuentas

Es el módulo `src/menairos_demo/ledger.py`. No importa `trip`: recibe el viaje por su forma, con dos
`Protocol` propios (`TripLike` con `people` y `expenses`, y `ExpenseLike` con `payer` y `cents`), que
`trip.Trip` y `trip.Expense` cumplen. Expone:

- `Balance`: dataclass inmutable con `paid: int`, `share: int` y `net: int` (céntimos; `net` es
  `paid - share`: positivo, le deben; negativo, debe).
- `balances(trip: TripLike) -> dict[str, Balance]`: una entrada por persona, en el orden de
  declaración, también las que no pagaron nada.

Cada gasto de `c` céntimos entre `n` personas da a cada una `c // n` y a quien pagó, además, los
`c % n` sobrantes. Ejemplo: 1.000 céntimos entre 3 dan 333, 333 y 334, estos últimos para quien pagó.
Los `net` de un viaje suman siempre 0. Supone un viaje ya validado (todo `payer` está en `people`).

## Pagos

Es el módulo `src/menairos_demo/settle.py`, que usa `ledger.Balance`. Expone:

- `Payment`: dataclass inmutable con `debtor: str`, `creditor: str` y `cents: int` (mayor que 0).
- `settle(balances: Mapping[str, Balance]) -> list[Payment]`: el mínimo exacto de pagos.

Si los `net` no suman 0 o hay más de 12 personas, lanza `ValueError`. Con todos los `net` a 0,
devuelve una lista vacía.

**Método.** Sean `p0 … pk-1` las personas con `net` distinto de 0, en el orden de declaración. El
mínimo de pagos es `k − g`, donde `g` es el mayor número de grupos disjuntos de suma 0 en que se
pueden repartir. Para hallarlos:

1. Para cada subconjunto `m` (máscara de bits), `sum[m]` es la suma de sus `net`, y
   `dp[m] = max(dp[m sin i] para cada i de m) + (1 si sum[m] == 0, si no 0)`, con `dp[0] = 0`.
2. Desde el conjunto completo, se quita en cada paso el elemento `i` de mayor índice que cumple
   `dp[m sin i] + (1 si sum[m] == 0) == dp[m]`. Los conjuntos de suma 0 que va dejando el camino
   forman una cadena y sus diferencias son los `g` grupos.
3. Dentro de cada grupo, mientras quede alguien con saldo, el que más debe paga al que más le deben
   el menor de los dos importes; los empates los gana el primero en el orden de declaración. Así,
   cada grupo de tamaño `t` se salda con `t − 1` pagos como mucho.
4. La lista final se ordena por la posición del deudor y después por la del acreedor.

Son como mucho 2¹² subconjuntos, así que con 12 personas el cálculo es de milisegundos. El resultado
depende solo de los saldos y del orden de las personas, no del orden de los gastos.

**Viajes de prueba.** `tests/test_settle.py` lleva una tabla de casos con su mínimo conocido, en
céntimos, en el orden de declaración, entre ellos:

| Saldos | Mínimo | Por qué está |
| --- | --- | --- |
| todos a 0 | 0 | sin pagos |
| +3000, −1500, −1500 | 2 | el caso simple |
| +1000, −1000, +500, −500 | 2 | dos grupos independientes |
| +6000, +4000, −3000, −3000, −4000 | 3 | casar «el que más debe con al que más le deben» sin agrupar daría 4 |
| 12 personas con 6 parejas que se anulan | 6 | el tamaño máximo |

Además, con viajes aleatorios de hasta 6 personas y una semilla fija, el número de pagos coincide con
el de una búsqueda exhaustiva independiente escrita en la propia prueba. En todos los casos, aplicar
los pagos deja todos los saldos a 0, y ningún pago va de alguien a sí mismo.

## Orden

Es el módulo `src/menairos_demo/cli.py`. Expone `main(argv: list[str] | None = None) -> int`, que
devuelve el código de salida; sin `argv`, usa los argumentos de la terminal. Se declara en
`pyproject.toml`, en `[project.scripts]`, como `reparto = "menairos_demo.cli:main"`, sin tocar el
`[build-system]` de la plantilla. Así se instala con `uv tool install .` y se prueba sin instalar con
`uv run --frozen reparto`.

Las cuatro órdenes aceptan `--viaje RUTA` (por defecto, `viaje.json` en la carpeta actual), antes o
después de la orden: `reparto --viaje verano.json balance` y `reparto balance --viaje verano.json` son
lo mismo. En `argparse`, la opción está en el analizador principal y en el de cada orden, con
`default=argparse.SUPPRESS` en las órdenes para que no pise la del principal.
`apunta` recibe `QUIEN IMPORTE [CONCEPTO…]`; las palabras del concepto se unen con un espacio y puede
faltar. Las salidas son exactamente estas, con los datos de cada caso:

```text
$ reparto nuevo Ana Luis Pedro
Viaje creado en viaje.json con 3 personas: Ana, Luis y Pedro.

$ reparto apunta ana 45,00 cena del sábado
Apuntado: Ana pagó 45,00 € (cena del sábado).

$ reparto apunta Luis 12
Apuntado: Luis pagó 12,00 €.

$ reparto balance
Ana: pagó 45,00 €, le tocaba 19,00 €, saldo +26,00 €
Luis: pagó 12,00 €, le tocaba 19,00 €, saldo -7,00 €
Pedro: pagó 0,00 €, le tocaba 19,00 €, saldo -19,00 €

$ reparto pagos
Luis paga 7,00 € a Ana
Pedro paga 19,00 € a Ana
```

- **Importes:** siempre con dos decimales, coma decimal, sin separador de miles y con « €». El saldo
  lleva `+` si es positivo, `-` si es negativo y nada si es 0 (`saldo 0,00 €`).
- **`nuevo`:** muestra la ruta tal como se pasó y los nombres unidos con comas e «y».
- **`balance`:** una línea por persona, en el orden de declaración; un viaje sin gastos muestra todo
  a 0,00.
- **`pagos`:** una línea por pago, en el orden de `settle`; si no hay pagos, `Nadie debe nada.`

**Errores y códigos de salida:**

| Caso | Qué muestra | Código |
| --- | --- | --- |
| Todo va bien | El resultado, por la salida estándar | 0 |
| `TripError` (fichero, persona, importe, lectura o escritura) | `reparto: ` y el mensaje | 1 |
| Orden desconocida, sin orden o con argumentos que faltan | Cómo se usa (lo da `argparse`) | 2 |

Los mensajes de error van por la salida de error, en español y sin traza de Python; la salida
estándar queda vacía. Ejemplo:

```text
reparto: viaje.json, gasto 3: «Marta» no es del viaje
```

`tests/test_demo.py` contiene las pruebas de los pasos ✅ de la validación funcional. Llaman a `main`
con `--viaje` en una carpeta temporal, y sus nombres son los de esa sección. Otra prueba, en
`tests/test_cli.py`, ejecuta la orden `reparto` del entorno del proyecto para comprobar que está bien
declarada.

## Medición

`scripts/measure.py` mide las cuatro órdenes con un viaje grande. Solo usa la biblioteca estándar y
se lanza desde la copia local del repo:

```bash
uv run --frozen python scripts/measure.py
```

- **Qué mide:** la orden instalada con `uv tool install --reinstall .`. La busca en la carpeta que indica
  `uv tool dir --bin`, no en el `PATH`, porque `uv run` puede poner delante la del entorno de
  desarrollo. Para las pruebas, admite como argumento opcional la ruta de otro ejecutable.
- **Datos:** en una carpeta temporal, escribe un `viaje.json` válido con 12 personas y 500 gastos
  (semilla fija) y la borra al terminar, también si hay un error. No toca ningún viaje real.
- **Cómo mide:** ejecuta 5 veces cada orden con un reloj monótono, desde que lanza el proceso hasta
  que termina; la primera ejecución también cuenta. Cada muestra parte del mismo estado, preparado
  fuera del tiempo medido:
  - `nuevo`, con 12 nombres y una ruta de la carpeta temporal que no existe, distinta en cada muestra;
  - `apunta`, `balance` y `pagos`, cada muestra sobre una copia recién hecha del viaje de 12 personas
    y 500 gastos, de modo que `apunta` siempre parte de 500.
- **Salida:** la ruta del ejecutable medido y, por orden, sus 5 tiempos en segundos con tres
  decimales y el mayor. Al final, una línea que dice si todas las ejecuciones bajan de 0,5 s
  (`Todas por debajo de 0,5 s` o `Pasan de 0,5 s: apunta, pagos`). El límite es estricto y se
  compara con los tiempos sin redondear, no con los mostrados. Sale con 0 si todas las ejecuciones
  terminan bien, aunque alguna no cumpla el límite.
- **Errores:** si no encuentra uv o el ejecutable, o si una ejecución falla, muestra el motivo por la
  salida de error y sale con 1.

Las pruebas no exigen el límite de 0,5 s, porque el equipo de la nube no es el de Pedro; el límite se
comprueba en la demo, en su portátil.

## Decisiones de Pedro

- Cuatro tareas: leer gastos (T-01), calcular deudas (T-02), la orden con su salida (T-03) y la
  medición (T-04, tras T-03; separada de T-03 en la revisión, R-06). T-01 y T-02 no dependen entre
  sí: T-01 se hace en local; T-02 se puede hacer en cualquier entorno, con preferencia por la nube
  (R-16).
- T-02 es crítica: calcula lo que cada uno paga y a quién (R-05). Las demás no lo son; T-01 tampoco,
  porque la escritura y la validación tienen criterios y pruebas concretas (R-04).
- El código va en inglés, en el paquete `menairos_demo` de la plantilla; la orden se llama `reparto`.
- R-10: en la terminal el importe se escribe con coma o punto; en `viaje.json`, solo con punto
  (`"45.50"`). Un fichero editado a mano con `"45,50"` se rechaza al leer.
- R-11: `parse_amount` da un `TripError` con el motivo y sin ruta; la añade quien la conoce (`load`,
  con el número de gasto). Un importe mal escrito en la terminal se muestra sin ruta.
- R-12: el concepto de `apunta` es opcional; sin él se guarda `""`.
- R-13: `nuevo` no lee un fichero que ya existe, esté roto o no: dice `ya existe; no se toca` y sale
  con 1. El diagnóstico de un fichero roto se comprueba con `apunta`, `balance` y `pagos`.
- R-14: cada muestra de la medición parte del mismo estado: `nuevo` con 12 nombres y un destino que
  no existe; `apunta`, `balance` y `pagos` sobre una copia recién hecha del viaje de 500 gastos.
- R-15: el límite es estricto, menos de 0,5 s, sobre los tiempos sin redondear; la medición dice al
  final si se cumple.
- R-17: los dos pasos 👁 se hacen al revisar el PR de T-04, antes de fusionarlo: Pedro instala
  `reparto` desde la rama de T-04 en su portátil con `uv tool install --reinstall .`, prueba el viaje real y ejecuta la medición, y el
  agente anota su OK y el mayor tiempo de cada orden en la entrada de T-04 del Anexo. T-01, T-02 y
  T-03 se cierran solo con sus ✅; ningún otro PR espera al portátil.
- R-18: el viaje real va fuera de la copia del repo (por ejemplo, `~/viajes/verano.json`) y se pasa
  con `--viaje`, para que nunca se suba al repo público.
- R-19 (ronda 2): descartado; un `viaje.json` que no esté en UTF-8 se trata como fallo de lectura
  (`no se puede leer`).
- R-20: a los nombres se les quitan los espacios exteriores, al crear y al apuntar, antes de
  comprobar vacíos, repetidos y si `payer` es del viaje.
- R-21: si `create` ya publicó y solo falla el borrado del temporal, termina bien y deja el temporal.
- R-22: en el PR de T-04 se instala con `uv tool install --reinstall .`, para medir la rama revisada.

## Validación funcional

Las comprobaciones ✅ usan carpetas temporales y viajes de prueba; las 👁 se hacen en el portátil de
Pedro.

- ✅ `reparto nuevo Ana Luis Pedro` crea el viaje y lista sus personas; repetirlo con el fichero ya creado da error y no lo toca; con 13 personas o con un nombre repetido, no lo crea — `uv run --frozen pytest tests/test_demo.py::test_new`
- ✅ `reparto apunta` añade cada gasto y lo confirma; con alguien que no está en el viaje o un importe no válido, sale con 1 y el fichero no cambia — `uv run --frozen pytest tests/test_demo.py::test_add`
- ✅ `reparto balance` coincide con los viajes de prueba, incluidos los céntimos sobrantes, y sus saldos suman 0,00 € — `uv run --frozen pytest tests/test_demo.py::test_balance`
- ✅ `reparto pagos` da el mínimo esperado en todos los viajes de prueba y deja todos los saldos en 0 — `uv run --frozen pytest tests/test_demo.py::test_payments`
- ✅ Con un `viaje.json` roto a mano, `apunta`, `balance` y `pagos` dicen qué falla y dónde y `nuevo` dice que ya existe, y las cuatro salen con 1; también con un JSON válido de forma incorrecta (`null` en la raíz, `"gastos": null`, un número en `personas`), sin traza de Python y con el fichero intacto — `uv run --frozen pytest tests/test_demo.py::test_broken_file`
- 👁 En el PR de T-04, Pedro instala `reparto` desde esa rama con `uv tool install --reinstall .`, mete los gastos
  de un viaje real en un fichero fuera del repo (`reparto --viaje ~/viajes/verano.json nuevo …`,
  `apunta …`) y da por buena la lista de `reparto --viaje ~/viajes/verano.json pagos` para pasarla al
  grupo.
- 👁 En el mismo PR, Pedro ejecuta `uv run --frozen python scripts/measure.py` con `reparto` ya
  instalada y comprueba que la última línea dice `Todas por debajo de 0,5 s`. Su OK y el mayor
  tiempo de cada orden quedan en la entrada de T-04 del Anexo.

## Anexo

<!-- Una entrada por tarea, con la plantilla anexo-tarea.md, en el PR de la tarea. -->

### T-01 — Leer gastos: crear, leer, validar y apuntar en viaje.json

*Hecha el 2026-12-02.*

En local (WSL), con Claude Code (Sonnet 5.5, esfuerzo high) y en modo didáctico. Plan sin
contra-plan (tarea no crítica), aprobado por Pedro; `/code-review medium` sobre el diff.

**Qué se hizo**

- `src/menairos_demo/trip.py`: `Expense`, `Trip`, `TripError`, `parse_amount`, `load`, `create` y
  `add_expense`. Solo biblioteca estándar; no importa `ledger`, `settle` ni `cli`.
- `tests/test_trip.py`: una o varias pruebas por criterio de aceptación, todas en carpetas
  temporales; la tabla de validación, parametrizada con el mensaje exacto.
- `.gitignore`: ignora `.*.json.*.tmp`, el temporal que `create` puede dejar (R-21).
- `docs/specs/hito-1/decisiones/T-01.yaml`: 12 decisiones.

**Decisiones del diff**

- T-01-D1 (nota de Pedro): `load` devuelve cada gasto con el nombre declarado en «personas»
  (`"ana"` → `"Ana"`), así `ledger` nunca recibe un `payer` que no esté en `people`.
- T-01-D2: `load` quita los espacios exteriores a las personas, como `create` (R-20).
- T-01-D3 y D9: JSON muy anidado, enteros gigantes y `NaN` acaban en `TripError`; nunca se crea
  un `float` al leer.
- T-01-D5 y D6: formato `RUTA, gasto 3: motivo` y orden de las reglas, gasto a gasto.
- T-01-D7 y D8: `json.dumps(indent=2)` con `fsync` del temporal; el fichero queda con permisos
  `0600` (los de `mkstemp`).
- T-01-D12: ajustes de la revisión (`create` con un texto en lugar de la lista).

**Medidas**

- 121 pruebas en `tests/test_trip.py`, en menos de 1 s; `trip.py`, 310 líneas.
- Una prueba con 2000 viajes aleatorios (semilla fija) comprueba que `load` solo lanza `TripError`.

**Versiones incorrectas**

1. `parse_amount` con `float` → `test_parse_amount_no_pierde_centimos_con_importes_grandes`.
2. `\d` en vez de `[0-9]` → `test_parse_amount_rechaza_lo_demas[٤٥]`.
3. `version == 1` → los casos `true`, `1.0` y `1.00` de la tabla.
4. `isinstance(cents, int)` sin excluir `bool` → el caso `True` de `add_expense`.
5. `load` con `quien` tal cual → `test_load_devuelve_el_nombre_declarado_…`.
6. `create` con `os.replace` → la prueba de la carrera y otras tres.
7. Sin borrar el temporal al fallar → tres pruebas de «no deja nada».
8. La ruta en `parse_amount` o `load` sin `gasto N` → 12 y 6 pruebas de mensaje.

**Revisión**

`/code-review medium`: 9 hallazgos. Corregidos 2 (`create` con un texto; «quien» mostrado sin
espacios en los dos sitios) y precisada D7 (no hay `fsync` de la carpeta). Sin cambio: dos `apunta`
simultáneos (fuera de alcance por la spec), el BOM (decidido en el plan) y los decimales de una
lista en un mensaje (sin efecto).

**Pendiente**

- `os.link` falla en sistemas de ficheros sin enlaces duros (exFAT, algunos recursos de red): la
  spec lo exige; si hace falta, otra forma de publicar en exclusiva.
- Claves repetidas en el JSON (la última gana en silencio) y nombres en Unicode NFC/NFD: fuera de
  la tabla; para decidir en un hito posterior.

### T-02 — Calcular deudas: balance en céntimos y mínimo exacto de pagos

*Hecha el 2026-12-02.*

En la nube, con Claude Code (Opus, esfuerzo high), en modo manual. Tarea crítica: el plan lo revisó
el subagente `menairos:revisor-plan` con contexto limpio (sin bloqueantes; añadió el caso «el que
más debe paga al que más le deben» y las preguntas de R-08 y del `payer` sin normalizar).

**Qué se hizo**

- `src/menairos_demo/ledger.py`: `TripLike`/`ExpenseLike` (`Protocol` de solo lectura), `Balance` y
  `balances`, con el sobrante de cada gasto para quien pagó.
- `src/menairos_demo/settle.py`: `Payment` y `settle`, con la dp sobre máscaras, el camino de vuelta
  por el mayor índice, el voraz por grupo y el orden final; `ValueError` con más de 12 personas o si
  los saldos no suman 0.
- `tests/test_ledger.py`, `tests/test_settle.py` y `tests/test_calculo_aislado.py`.

**Decisiones del diff**

- Mensajes de `ValueError` en español (T-02-D1); `Protocol` con `@property` y `Sequence` (T-02-D2).
- Búsqueda exhaustiva DFS en la prueba, 300 + 300 casos con semilla 20261202 (T-02-D3).
- `balances` no valida el viaje (T-02-D4); el límite de 12 cuenta también los saldos a 0 (T-02-D6);
  posiciones = orden del `Mapping` (T-02-D7).
- Listas exactas de pagos, que cambian lo decidido en R-08 (T-02-D5), con un caso más del lado del
  deudor (T-02-D9, del agente).

**Medidas**

- 44 pruebas en 0,21 s; 172 líneas de código y 488 de pruebas.
- `settle` con 12 personas sin subgrupos de suma 0 (el peor caso, 11 pagos): 5,8 ms.
- En los 300 saldos pequeños, la prueba exige más de 50 casos con subgrupos de suma 0.

**Versiones incorrectas**

Cada una se aplicó, falló y se deshizo:

- El sobrante a la primera o a la última persona: `test_reparto_de_1000_entre_3` y
  `test_sobrantes_de_varios_gastos`.
- Sin el sobrante: `test_los_net_suman_cero` y las de valores exactos.
- `balances` solo con quien pagó: `test_una_entrada_por_persona_en_orden` y otras 9.
- `settle` sin agrupar: la tabla (`agrupar`, 4 pagos) y la exhaustiva con subgrupos.
- Camino de vuelta por el menor índice: lista `camino-de-vuelta`.
- Empate del deudor para el último: lista `el-que-mas-debe`; del acreedor: `empates-del-voraz`.
- Sin el orden final: lista `orden-final` y 11 pruebas más.
- Sin el límite de 12 o sin comprobar la suma: sus pruebas de `ValueError`.
- En cada grupo, primero por posición: solo el deudor, lista `el-que-mas-debe-paga-primero`; solo el
  acreedor o los dos, lista `el-que-mas-debe`.
- Un `print`, `import os` o `__import__` en el cálculo: `test_calculo_aislado.py`.

**Revisión**

`/code-review high`: 4 hallazgos menores. Faltaban el anexo y el Pendiente de T-02-D8 (esta entrada).
La prueba de aislamiento ahora también rechaza `__import__`, `eval`, `exec` y `__builtins__`, y el
docstring de `balances` dice qué supone de un viaje validado.

**Pendiente**

- Un `"quien"` que solo coincide sin distinguir mayúsculas (`"ana"` con `"Ana"` declarada),
  escrito a mano en `viaje.json`: resuelto en T-01 (T-01-D1), porque `load` devuelve el nombre
  declarado, así que `balances` nunca recibe un `payer` que no esté en `people` (T-02-D8).

### T-03 — La orden reparto con su salida y su instalación

*Hecha el 2026-12-02.*

En local (WSL), con Claude Code (Sonnet 5.5, esfuerzo high), en modo manual. Plan sin contra-plan
(tarea no crítica), aprobado por Pedro; `/code-review medium` sobre el diff. `trip`, `ledger` y
`settle` no se tocaron.

**Qué se hizo**

- `src/menairos_demo/cli.py`: `main(argv) -> int` con `nuevo`, `apunta`, `balance` y `pagos`, y
  `--viaje` antes o después de la orden (`default=argparse.SUPPRESS` en las subórdenes). Cada orden
  devuelve sus líneas y `main` solo las imprime si no hubo `TripError`.
- `pyproject.toml`: `reparto = "menairos_demo.cli:main"` en `[project.scripts]`; `uv.lock` no cambia.
- `.gitignore`: `viaje.json` (el temporal ya lo cubría `.*.json.*.tmp`).
- `tests/test_demo.py`: los cinco pasos ✅, con siete viajes de prueba (ejemplo, sobrantes, sin
  gastos, agrupar, dos grupos, doce personas). `tests/test_cli.py`: formatos, `--viaje` en las
  cuatro, códigos 2, la orden del entorno en una carpeta temporal y `pyproject.toml`.
- `docs/specs/hito-1/decisiones/T-03.yaml`: 12 decisiones (9 de Pedro, 3 del agente).

**Decisiones del diff**

- T-03-D1 (P1): los textos fijos de `argparse` se quedan en inglés; lo propio, en español.
- T-03-D2 y D3: `main` devuelve el código del `SystemExit` de `argparse`; solo captura `TripError`.
- T-03-D4: el importe se comprueba antes de leer el fichero (su error va sin ruta, R-11).
- T-03-D5: `nuevo` muestra la ruta tal como se escribió (`./viaje.json`).
- T-03-D10 a D12 (agente): la orden del entorno se busca con `sysconfig`; `BrokenPipeError` sin
  traza; `allow_abbrev=False`.

**Medidas**

- 72 pruebas (40 en `test_demo.py`, 32 en `test_cli.py`) en menos de 1 s; `cli.py`, 126 líneas.

**Versiones incorrectas**

Cada una se aplicó, falló y se deshizo:

1. Punto decimal → 24 pruebas. 2. Separador de miles → «Grande» (2).
3. `+` con saldo 0 → «iguales» y «sin gastos» (4). 4. Negativos sin `abs` → «sobrante» (6).
5. `default` en las subórdenes → `--viaje` antes de la orden (55).
6. Errores por `stdout` → 34. 7. Ruta normalizada en `nuevo` → la de `./viaje.json`.
8. Nombres solo con comas → 5. 9. Nombre tecleado en `apunta` → 3. 10. `()` con concepto vacío → 3.
11. Sin capturar `SystemExit` → códigos 2 y 0 (8). 12. Ruta en el error del importe → 3.

Las dos correcciones de la revisión (abreviaturas y tubería cerrada) también fallan sin su cambio.

**Revisión**

`/code-review medium`: 6 hallazgos. Corregidos 4: `--via` tomado por `--viaje`, `BrokenPipeError`
con `| head`, `reparto.exe` en Windows y el caso `-3,5`. Sin cambio: `os.link` en FAT/exFAT
(anterior, en `trip.py`) y el `€` en una consola sin UTF-8.

**Pendiente**

- `os.link` sin enlaces duros (ya en el Pendiente de T-01): `reparto nuevo` lo muestra como `no se
  puede escribir`.
- Una consola sin UTF-8 (Windows con página 437) no puede escribir `€`: la orden fallaría tras
  guardar el gasto. Fuera de alcance en Linux/WSL.
- Una palabra del concepto que empiece por `-` (también `-h`) se toma por opción: se pasa tras `--`.

### T-04 — La medición de los 0,5 s con la orden instalada

*Hecha el 2026-12-02.*

En local (WSL), con Claude Code (Sonnet 5.5, esfuerzo high), en modo manual. Plan sin contra-plan
(tarea no crítica), aprobado por Pedro; `/code-review medium` sobre el diff. `trip`, `ledger`,
`settle` y `cli` no se tocaron.

**Qué se hizo**

- `scripts/measure.py`: `main(argv, clock) -> int`. Busca `reparto` en `uv tool dir --bin` (o la
  ruta dada), escribe en una carpeta temporal un viaje de 12 personas y 500 gastos (semilla
  20261202) y mide 5 veces cada orden. Prepara cada muestra antes de leer el reloj: un destino nuevo
  para `nuevo`, y una copia recién hecha para `apunta`, `balance` y `pagos`. Solo usa la biblioteca
  estándar.
- `tests/test_measure.py`: un `reparto` simulado en Python, que apunta cada llamada en un registro,
  otro en `sh` para las pruebas del reloj, y una prueba `slow` con la `reparto` del `.venv`.
- `pyproject.toml`: pyright también comprueba `scripts/`.
- `docs/specs/hito-1/decisiones/T-04.yaml`: 10 decisiones (8 de Pedro, 2 del agente).

**Decisiones del diff**

- T-04-D1: el reloj se inyecta; T-04-D3: salida `orden: t1 … t5 · mayor X s` con coma decimal.
- T-04-D2: el viaje se escribe como JSON, sin importar `menairos_demo`.
- T-04-D4: `shutil.which("reparto", path=BIN)`, nunca el `PATH`.
- T-04-D6: `max < 0,5` sin redondear; 0 cumpla o no, 1 si algo falla y 2 en un error de uso.
- T-04-D8 y D9 (agente): reloj simulado exacto; límite de 60 s por ejecución, UTF-8 y `$UV`.

**Medidas**

- 32 pruebas en `tests/test_measure.py` (31 rápidas, en unos 4 s); `measure.py`, 216 líneas.
- La `reparto` del `.venv` en WSL, en el mayor de 5: nuevo 0,062; apunta 0,055; balance 0,053;
  pagos 0,054 s. `pagos` da 11 pagos con el viaje medido (el peor caso de la dp).

**Validación funcional (👁, en el portátil de Pedro)**

Con la `reparto` instalada desde esta rama con `uv tool install --reinstall .`:

- Viaje: OK de Pedro a la lista de `pagos`. **Desviación aceptada por Pedro** (T-04-D10): se hizo
  con un viaje inventado pero creíble (4 personas, 8 gastos), no con datos reales, fuera del repo y
  con `--viaje`; es un proyecto de prueba del método.
- `scripts/measure.py` (`Ejecutable: /home/pedro/.local/bin/reparto`): OK de Pedro, `Todas por
  debajo de 0,5 s`. Mayor de cada orden: nuevo 0,063; apunta 0,062; balance 0,056; pagos 0,059 s.

**Versiones incorrectas**

Cada una se aplicó, falló y se deshizo:

1. Comparar con `round(t, 3)` → la de 0,4996/0,5004. 2. `<=` → la del 0,5 exacto.
3. Una sola copia para `apunta` → «recibe un viaje de 500 gastos» y la del orden copia/reloj.
4. Copiar dentro del tiempo → la del orden copia/reloj. 5. Misma ruta para `nuevo` → 8 pruebas.
6. Descartar la primera muestra → «la primera muestra cuenta» y «el mayor de cada orden».
7. Salir con 1 si pasa del límite → 5. 8. Buscar en el `PATH` → las dos de uv.
9. Sin borrar la carpeta temporal → 4. 10. `import menairos_demo` → la de la biblioteca estándar.

**Revisión**

`/code-review medium`: 6 hallazgos menores, todos corregidos (T-04-D9), cada uno con su prueba: sin
límite de tiempo por ejecución, salida no UTF-8 con traza, uv solo del `PATH`, argumento vacío que
medía la instalada, unas 300 ejecuciones del intérprete en cada N1 y la prueba de «la primera
cuenta» que no lo comprobaba.

**Pendiente**

- El 👁 del viaje con datos reales queda sin hacer (T-04-D10): si se quiere, se repite con un
  viaje real fuera del repo, con el mismo `--viaje`.
