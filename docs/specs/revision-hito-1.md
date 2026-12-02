# Revisión del hito 1 — La orden reparto

> **Estado:** 2026-12-02, ronda 1. La escribe el revisor de `/validar-spec`.

## Bloqueantes

- **R-01** · `docs/specs/hito-1.md` § Almacén — La tabla de validación exige rechazar claves ausentes o desconocidas, pero no define qué error dar ante JSON sintácticamente válido con una estructura incorrecta, como `null` en la raíz, `gastos: null` o un número en `personas`. T-01 exige `TripError` para los casos de la tabla y los criterios de salida de `docs/hitos.md` exigen código 1 para datos no válidos. Una excepción de Python sin traducir incumpliría ese criterio.
  **Cambio:** Especificar los tipos de la raíz, las listas y cada entrada, exigir que `version` sea el entero `1` y fijar los diagnósticos por tipo incorrecto. Añadir a la demo al menos un JSON válido con estructura incorrecta y comprobar código 1 y fichero intacto. **Estado:** resuelto
- **R-02** · `docs/specs/hito-1.md` § Almacén — `add_expense` recibe `cents: int`, pero solo se describe la validación del fichero que lee y la pertenencia de `payer`. Una llamada con una persona válida y `cents=0` puede guardar un viaje que el propio `load` rechaza en la siguiente invocación.
  **Cambio:** Exigir que `add_expense` valide el importe y el concepto antes de escribir y comprobar que un gasto inválido deja intacto el viaje. **Estado:** resuelto
- **R-03** · `docs/specs/hito-1.md` § Escritura — Usar siempre `RUTA.tmp` y terminar con `os.replace` permite truncar un fichero previo con ese nombre. Además, entre comprobar que el destino no existe y reemplazarlo, otra invocación de `nuevo` puede haberlo creado. Dos invocaciones de `apunta` también pueden leer la misma versión y perder uno de los gastos.
  **Cambio:** Exigir temporales exclusivos, una publicación que no sobrescriba el destino en `create` y protección del ciclo completo de lectura y escritura en `add_expense`. Probar que una colisión deja intacto el fichero ajeno y que dos altas concurrentes conservan ambos gastos o que una se rechaza explícitamente. **Estado:** resuelto

## Mejoras

- **R-04** · `docs/specs/hito-1.tareas.yaml` § T-01 — La tarea carece de `critica` y `docs/specs/hito-1.md` § Decisiones de Pedro dice que ninguna tarea es crítica. T-01 reescribe el único fichero que contiene los gastos del viaje y cambia el original con `os.replace`.
  **Cambio:** Marcar T-01 como `critica` y actualizar la decisión del hito. **Estado:** descartado: la escritura atómica y la validación ya tienen criterios y pruebas concretas, y en modo manual Pedro aprueba cada plan
- **R-05** · `docs/specs/hito-1.tareas.yaml` § T-02 — La tarea carece de `critica` pese a que calcula los importes y destinatarios que Pedro pasará al grupo para efectuar los pagos. Un error puede hacer que alguien transfiera dinero de más o a otra persona.
  **Cambio:** Marcar T-02 como `critica` y actualizar la decisión del hito. **Estado:** resuelto
- **R-06** · `docs/specs/hito-1.tareas.yaml` § T-03 — El mismo PR reúne las cuatro órdenes, el empaquetado, cinco pruebas de demo, una prueba del ejecutable, el script de medición y sus pruebas. Los cambios de medición tienen una comprobación propia y pueden revisarse una vez disponible la orden.
  **Cambio:** Dejar en T-03 la orden, la instalación y las pruebas de CU-01 a CU-04. Crear una tarea de medición que dependa de T-03 y ejecute el último paso de la demo. **Estado:** resuelto
- **R-07** · `docs/specs/hito-1.md` § Orden — Se exige que todas las órdenes acepten `--viaje`, pero no se indica si va antes o después del subcomando. Con `argparse`, `reparto --viaje otro.json balance` y `reparto balance --viaje otro.json` pueden requerir configuraciones distintas.
  **Cambio:** Fijar las posiciones admitidas, mostrar una invocación válida y comprobar en T-03 cada posición prometida. **Estado:** resuelto
- **R-08** · `docs/specs/hito-1.md` § Pagos — T-02 comprueba el número de pagos, los saldos finales y el orden de la lista, pero esos controles pueden pasar con un emparejamiento distinto del que dicta el desempate. Por ejemplo, con saldos `+100, +100, -100, -100`, ambos emparejamientos de dos pagos saldan el viaje.
  **Cambio:** Añadir un caso que compruebe la lista exacta de pagos cuando hay varias particiones mínimas y otro que compruebe el desempate dentro de un grupo. **Estado:** descartado: decisión de Pedro en la revisión; bastan el número mínimo, los saldos a 0 y el orden de la lista
- **R-09** · `docs/specs/hito-1.md` § Validación funcional — La demo automatizada llama a `main` y el paso en el portátil pide aprobar la lista de pagos. El criterio de `docs/hitos.md` exige que las cuatro órdenes funcionen con la versión instalada, pero ese paso no pide ejecutar `balance` ni comprobar su salida con el viaje real.
  **Cambio:** Incluir `reparto balance` en el paso de la demo posterior a la instalación y pedir a Pedro que compruebe una fila conocida y que los saldos suman 0,00 €. **Estado:** descartado: decisión de Pedro en la revisión; el paso del viaje real se queda con reparto pagos

## Preguntas para Pedro

- **R-10** · `docs/specs/hito-1.md` § Almacén — La tabla de lectura remite al formato de `parse_amount`, que admite `45,5`. `docs/diseno.md` § Datos exige punto decimal en el JSON. T-01 puede aceptar o rechazar el mismo fichero editado a mano según qué documento siga.
  **Cambio:** Admitir coma y punto en la terminal, exigir punto en el JSON y añadir una prueba de rechazo de la coma al cargar. **Estado:** resuelto
- **R-11** · `docs/specs/hito-1.md` § Almacén — `parse_amount(text)` debe lanzar `TripError` ante un importe inválido y el mismo apartado exige que todo `TripError` indique la ruta. La función recibe solo el texto, de modo que no puede identificar `otro.json` cuando se usa `--viaje otro.json`.
  **Cambio:** Permitir que `parse_amount` produzca el motivo sin ruta y exigir que quien conoce la ruta la añada antes de devolver el error al usuario. **Estado:** resuelto
- **R-12** · `docs/specs/hito-1.md` § Orden — La sintaxis de `apunta` hace opcional el concepto y el ejemplo `reparto apunta Luis 12` debe funcionar. `docs/diseno.md` § cli lo presenta como `CONCEPTO…` obligatorio, lo que cambiaría también cuándo corresponde el código 2 por un argumento ausente.
  **Cambio:** Confirmar que el concepto es opcional, actualizar la sintaxis en diseño y comprobar que su ausencia guarda una cadena vacía. **Estado:** resuelto
- **R-13** · `docs/specs/hito-1.md` § Validación funcional — `test_broken_file` exige que cada orden diga qué falla y dónde con JSON roto, lo que incluye diagnosticar su contenido en `nuevo`. § Almacén solo exige que `create` rechace un destino existente y lo deje intacto. No queda fijado si `nuevo` debe leer ese fichero antes de rechazarlo.
  **Cambio:** Hacer que `nuevo` indique que el fichero ya existe y comprobar el diagnóstico del JSON roto con `apunta`, `balance` y `pagos`. Comprobar código 1 y contenido intacto en los cuatro casos. **Estado:** resuelto
- **R-14** · `docs/specs/hito-1.tareas.yaml` § T-03 — El criterio pide medir las cuatro órdenes con 12 personas y 500 gastos. `docs/specs/hito-1.md` § Medición ejecuta `nuevo` en otra ruta, donde crea un viaje vacío, y reutiliza el viaje grande para cinco llamadas a `apunta`, por lo que las siguientes muestras parten de más de 500 gastos.
  **Cambio:** Medir `nuevo` con 12 nombres y un destino inexistente. Dar a cada muestra de `apunta`, `balance` y `pagos` un fichero inicial de 500 gastos preparado fuera del intervalo medido. **Estado:** resuelto
- **R-15** · `docs/hitos.md` § Criterios de salida — El criterio exige menos de 0,5 s, pero la demo acepta que ningún tiempo pase de 0,5 s. Además, `docs/specs/hito-1.md` § Medición muestra tres decimales, de modo que `0,4996` y `0,5004` se mostrarían ambos como `0,500`.
  **Cambio:** Aplicar el límite estricto a las mediciones sin redondear y mostrar explícitamente si todas lo cumplen, conservando el código de salida para los fallos de ejecución. **Estado:** resuelto
- **R-16** · `docs/specs/hito-1.tareas.yaml` § T-02 — El YAML permite ejecutar la tarea en cualquier entorno, mientras que `docs/specs/hito-1.md` § Decisiones de Pedro la sitúa en la nube. Quien lance la tarea puede enviarla a destinos distintos según el documento que consulte.
  **Cambio:** Fijar el mismo destino en ambos documentos. Si la nube es la preferencia operativa y se permite trabajar en local, indicarlo expresamente en la decisión. **Estado:** resuelto

## Predicción de paradas

- **R-17** · `docs/specs/hito-1.tareas.yaml` § T-03 — Las pruebas miden un ejecutable simulado y excluyen el límite de tiempo. Los dos últimos pasos de `docs/specs/hito-1.md` § Validación funcional requieren el portátil de Pedro y un viaje real. El agente puede acabar el PR y quedarse esperando esas dos evidencias para cerrar el hito.
  **Cambio:** ¿En qué momento ejecutará Pedro la instalación, la prueba del viaje real y la medición, y dónde registrará su conformidad y los tiempos máximos para cerrar el hito? **Estado:** resuelto
- **R-18** · `docs/specs/hito-1.tareas.yaml` § T-03 — Se admite `--viaje RUTA`, pero el criterio de `.gitignore` solo cubre `viaje.json` y `viaje.json.tmp`. `docs/diseno.md` § Entornos dice que el repositorio es público y que los viajes reales no se suben. Quien prepare la demo real necesita saber dónde guardarla si elige, por ejemplo, `verano.json`.
  **Cambio:** ¿Confirmamos que la demo real usa una ruta fuera de la copia del repositorio y que el paso de validación muestra cómo pasarla con `--viaje`? **Estado:** resuelto
