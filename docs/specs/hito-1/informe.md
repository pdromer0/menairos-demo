# Informe del hito 1

<!-- Lo genera `menairos informe 1`. Marca tus veredictos aquí mismo (6.2); `menairos cierre --aprobar` los lee. -->

Cambia `Versión: pendiente` por la versión que se publica (`X.Y.Z`): la etiqueta y la Release serán `vX.Y.Z`.

Versión: 0.1.0

## Decisiones marcadas

43 decisiones en el hito (33 de Pedro, 10 del agente); 1 marcadas, difíciles de revertir o de impacto alto.

Cambia cada `Veredicto: pendiente` por `aceptada`, `corregir` o `elevar-a-adr`.

### T-01-D1

- Tarea: T-01 · Decidida por: pedro · Reversibilidad: reversible · Impacto: alto

> **Decisión:** load busca cada «quien» sin espacios exteriores y sin distinguir mayúsculas, y devuelve el gasto con el nombre tal como se declaró en «personas»: «ana» con «Ana» declarada da Expense(payer="Ana").
>
> **Motivo:** Nota de Pedro: ledger (T-02) nunca debe recibir un payer que no esté en people. Es la misma regla que add_expense aplica al apuntar (R-20).
>
> **Alternativas:**
> - Rechazar «ana» con «Ana» declarada como «no es del viaje».
> - Devolver el nombre tal como está en el gasto y que ledger normalice.

Veredicto: aceptada

## Validación funcional

El agente ha ejecutado cada ✅: `[x]` es que su orden pasó. Las 👁 son tuyas: marca `[x]` lo que funciona, o cambia `[ ]` por `[!]` y añade `fallo: …` con lo que has visto.

- [x] ✅ `reparto nuevo Ana Luis Pedro` crea el viaje y lista sus personas; repetirlo con el fichero ya creado da error y no lo toca; con 13 personas o con un nombre repetido, no lo crea — `uv run --frozen pytest tests/test_demo.py::test_new`
- [x] ✅ `reparto apunta` añade cada gasto y lo confirma; con alguien que no está en el viaje o un importe no válido, sale con 1 y el fichero no cambia — `uv run --frozen pytest tests/test_demo.py::test_add`
- [x] ✅ `reparto balance` coincide con los viajes de prueba, incluidos los céntimos sobrantes, y sus saldos suman 0,00 € — `uv run --frozen pytest tests/test_demo.py::test_balance`
- [x] ✅ `reparto pagos` da el mínimo esperado en todos los viajes de prueba y deja todos los saldos en 0 — `uv run --frozen pytest tests/test_demo.py::test_payments`
- [x] ✅ Con un `viaje.json` roto a mano, `apunta`, `balance` y `pagos` dicen qué falla y dónde y `nuevo` dice que ya existe, y las cuatro salen con 1; también con un JSON válido de forma incorrecta (`null` en la raíz, `"gastos": null`, un número en `personas`), sin traza de Python y con el fichero intacto — `uv run --frozen pytest tests/test_demo.py::test_broken_file`
- [x] 👁 En el PR de T-04, Pedro instala `reparto` desde esa rama con `uv tool install --reinstall .`, mete los gastos de un viaje real en un fichero fuera del repo (`reparto --viaje ~/viajes/verano.json nuevo …`, `apunta …`) y da por buena la lista de `reparto --viaje ~/viajes/verano.json pagos` para pasarla al grupo.
- [x] 👁 En el mismo PR, Pedro ejecuta `uv run --frozen python scripts/measure.py` con `reparto` ya instalada y comprueba que la última línea dice `Todas por debajo de 0,5 s`. Su OK y el mayor tiempo de cada orden quedan en la entrada de T-04 del Anexo.

## Métricas

4 tareas; 4 con PR, de ellos 4 fusionados. PR descartados por su autor o su rama: 0.

| Tarea | PR | Estado | Abierto → fusionado | Plan aprobado | N3 | Rondas | Ajustes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-01 | [#6](https://github.com/pdromer0/menairos-demo/pull/6) | fusionado | 0:02:05 | 2026-12-02T13:56:11Z | 2,2 s | 0 | no |
| T-02 | [#7](https://github.com/pdromer0/menairos-demo/pull/7) | fusionado | 0:04:05 | 2026-12-02T13:52:22Z | 2,1 s | 0 | sí |
| T-03 | [#8](https://github.com/pdromer0/menairos-demo/pull/8) | fusionado | 1:12:42 | 2026-12-02T15:52:28Z | 3,9 s | 0 | no |
| T-04 | [#9](https://github.com/pdromer0/menairos-demo/pull/9) | fusionado | 14:02:02 | 2026-12-02T17:15:27Z | 9 s | 0 | sí |

## Desviaciones y pendientes

**T-01 · Pendiente**

> - `os.link` falla en sistemas de ficheros sin enlaces duros (exFAT, algunos recursos de red): la
>   spec lo exige; si hace falta, otra forma de publicar en exclusiva.
> - Claves repetidas en el JSON (la última gana en silencio) y nombres en Unicode NFC/NFD: fuera de
>   la tabla; para decidir en un hito posterior.

**T-02 · Pendiente**

> - Un `"quien"` que solo coincide sin distinguir mayúsculas (`"ana"` con `"Ana"` declarada),
>   escrito a mano en `viaje.json`: resuelto en T-01 (T-01-D1), porque `load` devuelve el nombre
>   declarado, así que `balances` nunca recibe un `payer` que no esté en `people` (T-02-D8).

**T-03 · Pendiente**

> - `os.link` sin enlaces duros (ya en el Pendiente de T-01): `reparto nuevo` lo muestra como `no se
>   puede escribir`.
> - Una consola sin UTF-8 (Windows con página 437) no puede escribir `€`: la orden fallaría tras
>   guardar el gasto. Fuera de alcance en Linux/WSL.
> - Una palabra del concepto que empiece por `-` (también `-h`) se toma por opción: se pasa tras `--`.

**T-04 · Pendiente**

> - El 👁 del viaje con datos reales queda sin hacer (T-04-D10): si se quiere, se repite con un
>   viaje real fuera del repo, con el mismo `--viaje`.

## Disparadores del método

Estado de cada módulo en `menairos.toml` y su disparador escrito. Los disparadores se evalúan a mano.

| Módulo | Estado | Disparador | Evaluación |
| --- | --- | --- | --- |
| revisor_plan | activo | sin disparador definido | a mano |
| mutante | inactivo | más de 2 versiones incorrectas por tarea, o el árbol se ensucia (5.7) | a mano |
| orquestador | inactivo | sin disparador definido | a mano |
| auto_merge | inactivo | sin disparador definido | a mano |

## Lecciones del método

Cambia «Ninguna.» por una lista, con un elemento `- …` por lección sobre Menairos: `menairos cierre --aprobar` abre un issue por cada una en el repo de Menairos.

- /preparar-entorno no copia las plantillas de PR e issue a .github/ (el repo generado solo tiene workflows/ci.yml).
- menairos spec nuevo no crea .gitignore: la caché .cache/menairos entró en dos commits antes de /preparar-entorno.
- /preparar-entorno publica después de subir main y proteger la rama, así que la marca «publicada» siempre exige un PR aparte.
- El clasificador del modo auto de Claude Code bloquea el push de /implementar (en local hubo que lanzarlo con !; en la nube, con autorización explícita): el modo automático del H1 tiene que contar con ello.
- /crear-spec no comprueba en qué carpeta se lanza ni avisa de que, para retomar tras un /clear, la sesión debe abrirse dentro de la carpeta del proyecto.
- El script de la nube usa UV_NATIVE_TLS, que uv da por obsoleta (UV_SYSTEM_CERTS); y el paso manual no deja claro que la segunda línea export MENAIROS_NUBE=… la añade Pedro.
- El formato del informe no admite una nota en una 👁 marcada [x] (C03): una comprobación hecha con un matiz (por ejemplo, con datos inventados y una desviación aceptada) solo puede contarse fuera del informe.
