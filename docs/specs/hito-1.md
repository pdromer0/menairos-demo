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

Las tres tareas: T-01 (almacén) y T-02 (cuentas y pagos) no dependen entre sí y no se importan una a
otra; T-03 (orden y medición) las une.

## Almacén

Es el módulo `src/menairos_demo/trip.py`, el único que accede al fichero del viaje. El formato es el
de [`diseno.md` §Datos](../diseno.md#datos). Expone:

- `Expense`: dataclass inmutable con `payer: str`, `cents: int` y `concept: str`.
- `Trip`: dataclass inmutable con `people: tuple[str, ...]` (en el orden de declaración) y
  `expenses: tuple[Expense, ...]` (en el orden en que se apuntaron).
- `parse_amount(text: str) -> int`: convierte un importe escrito en céntimos. Acepta dígitos, y
  opcionalmente una coma o un punto seguidos de uno o dos dígitos: `45`, `45,5`, `45.50`. Rechaza el
  resto (`0`, `-3`, `45,505`, `1.234,56`, `4 5`, vacío) con `TripError`. El importe debe ser mayor
  que 0. Nunca pasa por `float`.
- `load(path: Path) -> Trip`: lee y valida el viaje.
- `create(path: Path, people: Sequence[str]) -> Trip`: crea el viaje sin gastos.
- `add_expense(path: Path, payer: str, cents: int, concept: str) -> Expense`: lee el viaje, añade el
  gasto al final y lo escribe; devuelve el gasto tal como se guardó.
- `TripError`: la excepción de todo lo que falla, con un mensaje en español que dice la ruta y el
  problema (y, si toca, la línea o el número de gasto).

**Validación al leer** (`load`, y también `add_expense` antes de escribir). Cada regla da un
`TripError` con su motivo:

| Caso | Mensaje (tras la ruta) |
| --- | --- |
| El fichero no existe | `no existe; créalo con «reparto nuevo»` |
| No es JSON válido | `línea N: no es JSON válido` |
| Falta una clave o hay una que no se conoce, en el viaje o en un gasto | `falta la clave «personas»`, `gasto 3: clave desconocida «importes»` |
| `version` distinta de 1 | `versión N no soportada` |
| Menos de 2 o más de 12 personas | `un viaje tiene de 2 a 12 personas` |
| Un nombre vacío o repetido (sin distinguir mayúsculas) | `nombre vacío`, `«ana» está repetido` |
| En un gasto, quien pagó no está en el viaje | `gasto 3: «Marta» no es del viaje` |
| En un gasto, el importe no es un texto con el formato de `parse_amount` | `gasto 3: importe no válido «4,5,0»` |
| En un gasto, el concepto no es un texto | `gasto 3: el concepto debe ser un texto` |

Los gastos se numeran desde 1. Si hay varios problemas, basta con el primero.

**Nombres.** Al crear, los nombres se guardan tal cual (sin espacios al principio ni al final) y se
rechazan los vacíos y los repetidos sin distinguir mayúsculas. Al apuntar, `payer` se busca sin
distinguir mayúsculas y el gasto se guarda con el nombre declarado: `ana` apunta a `Ana`.

**Escritura.** `create` da error si el fichero ya existe y no lo toca. `create` y `add_expense`
escriben el JSON completo (UTF-8, sangría de dos espacios, `ensure_ascii=False`, importes como
`"45.00"`) en `RUTA.tmp`, en la misma carpeta, y lo cambian por el original con `os.replace`. Si algo
falla al escribir, el original queda como estaba, se borra el `.tmp` y se lanza `TripError`. Los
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

Las cuatro órdenes aceptan `--viaje RUTA` (por defecto, `viaje.json` en la carpeta actual).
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

- **Qué mide:** la orden instalada con `uv tool install .`. La busca en la carpeta que indica
  `uv tool dir --bin`, no en el `PATH`, porque `uv run` puede poner delante la del entorno de
  desarrollo. Para las pruebas, admite como argumento opcional la ruta de otro ejecutable.
- **Datos:** en una carpeta temporal, escribe un `viaje.json` válido con 12 personas y 500 gastos
  (semilla fija) y la borra al terminar, también si hay un error. No toca ningún viaje real.
- **Cómo mide:** ejecuta 5 veces cada orden (`nuevo` en otra ruta de la carpeta temporal cada vez,
  `apunta`, `balance` y `pagos` sobre el viaje grande) con un reloj monótono, desde que lanza el
  proceso hasta que termina. La primera ejecución también cuenta.
- **Salida:** la ruta del ejecutable medido y, por orden, sus 5 tiempos en segundos con tres
  decimales y el mayor. Pedro decide si se cumple el límite: sale con 0 si todas las ejecuciones
  terminan bien, aunque alguna pase de 0,5 s.
- **Errores:** si no encuentra uv o el ejecutable, o si una ejecución falla, muestra el motivo por la
  salida de error y sale con 1.

Las pruebas no exigen el límite de 0,5 s, porque el equipo de la nube no es el de Pedro; el límite se
comprueba en la demo, en su portátil.

## Decisiones de Pedro

- Tres tareas: leer gastos (T-01), calcular deudas (T-02) y la orden con su salida (T-03), que
  incluye la medición. T-01 y T-02 no dependen entre sí: T-01 se hace en local y T-02 en la nube.
- Ninguna tarea es crítica.
- El código va en inglés, en el paquete `menairos_demo` de la plantilla; la orden se llama `reparto`.

## Validación funcional

Las comprobaciones ✅ usan carpetas temporales y viajes de prueba; las 👁 se hacen en el portátil de
Pedro.

- ✅ `reparto nuevo Ana Luis Pedro` crea el viaje y lista sus personas; repetirlo con el fichero ya creado da error y no lo toca; con 13 personas o con un nombre repetido, no lo crea — `uv run --frozen pytest tests/test_demo.py::test_new`
- ✅ `reparto apunta` añade cada gasto y lo confirma; con alguien que no está en el viaje o un importe no válido, sale con 1 y el fichero no cambia — `uv run --frozen pytest tests/test_demo.py::test_add`
- ✅ `reparto balance` coincide con los viajes de prueba, incluidos los céntimos sobrantes, y sus saldos suman 0,00 € — `uv run --frozen pytest tests/test_demo.py::test_balance`
- ✅ `reparto pagos` da el mínimo esperado en todos los viajes de prueba y deja todos los saldos en 0 — `uv run --frozen pytest tests/test_demo.py::test_payments`
- ✅ Con un `viaje.json` roto a mano, cada orden dice qué falla y dónde, y sale con 1 — `uv run --frozen pytest tests/test_demo.py::test_broken_file`
- 👁 Pedro instala `reparto` con `uv tool install .`, mete los gastos de un viaje real y da por buena
  la lista de `reparto pagos` para pasarla al grupo.
- 👁 Pedro ejecuta `uv run --frozen python scripts/measure.py` con `reparto` ya instalada y comprueba
  que ningún tiempo pasa de 0,5 s.

## Anexo

<!-- Una entrada por tarea, con la plantilla anexo-tarea.md, en el PR de la tarea. -->
