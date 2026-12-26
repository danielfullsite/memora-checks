[In English](README.md)

# Memora Checks: pruebas de regresión RAG para Python

Cambiaste el modelo de embeddings, el chunking, el reranker o un documento. El promedio parece igual, pero algunas preguntas que ayer funcionaban ahora pierden su fuente. Memora Checks compara ambas ejecuciones pregunta por pregunta y señala las que fallaron.

Python 3.10 o superior, sin dependencias en tiempo de ejecución, sin cuenta ni clave de modelo. Tus datos permanecen en tu máquina.

## Pruébalo en funcionamiento

```sh
python -m pip install memora-checks==0.1.16
memora-checks --demo
```

```text
recall@2: 0.5 before, 0.5 after (2 questions)
1 worse, 1 better, 0 mixed, 0 lower
  WORSE refund window?: lost returns-v2 (rank 1 -> rank 3)
```

## Configúralo en tu propio repositorio

Ejecuta esto una vez, desde la carpeta donde se ejecuta tu aplicación y en el mismo entorno, para que pueda importar tu código:

```sh
python -m pip install memora-checks==0.1.16
memora-checks init
```

Con uv: `uv run --with memora-checks==0.1.16 memora-checks init`

Lee tu código sin ejecutarlo, lista las funciones que parecen ser tu búsqueda y pregunta cuál responde a tus usuarios. Sin terminal se detiene ahí: nómbrala con `--search module:function`. Luego llama a esa función, hasta 70 veces para las 12 preguntas por defecto, y escribe cuatro archivos. Nunca reemplaza uno que ya exista:

- `retrieval-check/search.py`: cómo la verificación llama a tu búsqueda. Puedes editarlo.
- `retrieval-check/questions.json`: preguntas **borrador** (`draft`), tomadas de un archivo de evaluación que ya tengas, de los encabezados de tus documentos o de las que indiques con `--ask`. Nadie las ha revisado. Lee cada una y elimina su línea `"draft"` cuando sea correcta.
- `retrieval-check/baseline.jsonl`: lo que tu búsqueda encuentra hoy.
- `.github/workflows/retrieval-check.yml`: ejecuta `memora-checks run` en cada cambio. Se escribe solo después de que la verificación funciona en una copia limpia con únicamente los archivos que git conserva.

A partir de entonces, cada pull request nombra las preguntas que perdieron su fuente. Un borrador se nombra y no falla la verificación. Una pregunta que ya revisaste sí. Cuando el cambio sea intencional, guarda los nuevos resultados con `memora-checks run --accept`.

- **¿Tu proyecto es TypeScript o JavaScript?** Usa el [mismo comando en npm](https://github.com/danielfullsite/memora-checks/tree/main/javascript).
- **Eligió la función equivocada, o ninguna:** elige otra de la lista, o indica la tuya con `memora-checks init --search my_app.rag:search`
- **Tu índice no está en git:** `memora-checks init --build "python ingest.py"`
- **Tu búsqueda necesita una clave:** el flujo de trabajo lista los nombres a añadir como secretos del repositorio. Nunca escribe los valores. Cada ejecución hace cada pregunta una vez, por lo que un modelo de pago se factura por esa cantidad de llamadas. Las claves se ocultan de los mensajes que imprime, en la medida en que puede reconocerlas.
- **Qué se confirma en git:** tus preguntas y los nombres de tus fuentes, que cualquiera puede leer en un repositorio público. Si tu búsqueda devuelve texto sin una fuente, también se guardan sus primeras palabras.
- **Tu índice vive en una base de datos en tu máquina:** `memora-checks run` funciona allí, pero GitHub no puede alcanzarlo. Apunta la verificación a una copia pequeña alojada.

## Compara dos versiones de tu recuperador

```python
from memora_checks import record

questions = {
    "What is the refund window?": ["returns-v2"],
    "Where do I download an invoice?": ["billing"],
}
record("before.jsonl", questions, lambda q: [hit.id for hit in my_index.search(q, limit=10)])
```

Haz tu cambio, guarda `after.jsonl` de la misma manera y compara. Establece `--k` en la cantidad de resultados que llegan a tu modelo.

```sh
memora-checks before.jsonl after.jsonl --k 5
```

¿Tu archivo de resultados ya está en git? Compáralo consigo mismo en otro commit, sin guardar un segundo archivo:

```sh
memora-checks --baseline-from-git HEAD~1 results.jsonl --k 5
```

¿Aún no tienes fuentes esperadas? Pasa una lista de preguntas en lugar del diccionario. Verás qué preguntas cambiaron sus resultados, sin un veredicto.

### Tu propio archivo de resultados

¿Ya guardas resultados por pregunta? Indica tus campos y omite la conversión. Funcionan tanto archivos JSON Lines como JSON, y los puntos acceden a campos anidados.

```sh
memora-checks before.json after.json --k 5 \
  --fields rows=results,id=query_id,relevant=gold,retrieved=hits.ids \
  --same dataset,index
```

`--same` se detiene con salida 2 cuando los dos archivos indican que usaron distintos datos, índice o configuración. En JSON Lines, escríbelos una vez en una línea como `{"event": "run", "index": "2026-12"}`.

Si solo guardas si cada pregunta fue un acierto, usa `hit` y omite `--k`: `--fields rows=per_query,id=query_id,hit=hit_at_5`.

### Una búsqueda que no siempre devuelve lo mismo

Coloca varias ejecuciones de cada versión en dos carpetas:

```sh
memora-checks runs/before runs/after --k 5
```

Una pregunta cuenta como peor solo cuando todas las ejecuciones anteriores tenían su fuente y ninguna ejecución posterior la tiene. Lo que cambia entre ejecuciones de la misma versión se lista aparte.

### Informar sin bloquear

`--report-only` siempre sale con 0 a menos que los archivos no puedan compararse. `--github-summary` también escribe la lista en la página de resumen de un trabajo de GitHub Actions.

## LangChain

Registra lo que tu cadena recupera, sin modificarla:

```sh
python -m pip install "memora-checks[langchain]"
```

```python
from memora_checks.langchain import RetrievalRecorder

recorder = RetrievalRecorder("before.jsonl", relevant=questions)
for question in questions:
    chain.invoke(question, config={"callbacks": [recorder]})
```

- `relevant` es opcional, como arriba.
- Un documento se nombra por `metadata["source"]`, y por su `id` cuando no hay fuente. Pasa `source_id=lambda doc: ...` para usar otro campo. Elige uno que permanezca igual al reconstruir el índice.
- ¿Tu aplicación reescribe la pregunta primero? Añade `"metadata": {"question_id": "refund"}` a `config` y usa ese nombre en `relevant`.
- Una recuperación por pregunta. Un agente que busca varias veces para una pregunta necesita `record` y tu propia lista de IDs.
- Cuando un recuperador llama a otros, solo se guarda la lista final. Las llamadas que omiten el recuperador, como `similarity_search`, no son vistas por los callbacks de LangChain.

## Detén un mal cambio en CI

Guarda `before.jsonl` una vez. En cada compilación, crea `after.jsonl` y ejecuta el mismo comando. Sale con 1 cuando una pregunta pierde su fuente, 0 cuando ninguna lo hace y 2 cuando los archivos no pueden compararse. Permite algunas con `--max-lost`, o añade `--json`. La salida imprime tus preguntas e IDs de fuentes, así que mantén el registro privado si son sensibles.

[Lado a lado en el navegador](https://memora.services/rag-regression-checker?utm_source=pypi&utm_medium=referral) · [Encuentra documentos desactualizados que siguen posicionando](https://memora.services/rag-stale-documents?utm_source=pypi&utm_medium=referral&utm_campaign=stale_rag) · [En español](https://memora.services/es/detector-regresiones-rag?utm_source=pypi&utm_medium=referral) · [GitHub Action](https://github.com/danielfullsite/memora-action)

¿Encontró una pregunta rota o te atascaste? [Cuéntanoslo en cuatro líneas](https://github.com/danielfullsite/memora-checks/issues/new?title=I%20tried%20memora-checks&body=Framework%20or%20vector%20store%3A%0ANumber%20of%20questions%3A%0ADid%20it%20name%20a%20question%20that%20broke%3F%20%28yes%20/%20no%20/%20could%20not%20run%20it%29%3A%0AWhat%20got%20in%20the%20way%2C%20or%20what%20was%20missing%3A%0A%0APlease%20leave%20out%20private%20questions%2C%20documents%20and%20source%20IDs.).

El resto de esta página cubre la verificación de primer resultado, que también puntúa preguntas que no deberían devolver nada.

## Verifica solo el primer resultado

```python
from memora_checks import check, collect

baseline = [
    {"question": "Where do I live?", "expected": "home", "actual": "home"},
    {"question": "What is my pet's name?", "expected": None, "actual": "guess"},
]

# Replace the dictionary lookup with your synchronous retrieval function.
first_notes = {"Where do I live?": "home"}
candidate = collect(baseline, first_notes.get)
report = check(baseline, candidate, max_regressions=0, min_accuracy=75)
print(report.passed, report.wins, report.losses)  # True 1 0
```

`collect(cases, callback)` valida cada etiqueta antes de empezar. Llama a `callback(question)` una vez por fila, en orden, pasando solo la pregunta sin espacios externos. Devuelve el primer ID de nota o `None` para abstención. Una excepción en el callback se propaga al llamador. El callback puede contactar a tu proveedor si lo configuras para hacerlo. Cada fila devuelta incluye la pregunta, categoría opcional, ID esperado y nuevo ID real. Trata estos datos como sensibles.

## Formato de entrada

Pasa un arreglo JSON o un objeto que contenga un arreglo `cases`. Usa los valores Python analizados correspondientes en el SDK. Ambas ejecuciones deben contener 1–100,000 casos en el mismo orden.

```json
[
  {"question": "Where do I live?", "category": "profile", "expected": "home", "actual": "home"},
  {"question": "Who is my manager?", "category": "work", "expected": null, "actual": null}
]
```

- Cada pregunta debe ser no vacía y única dentro de su categoría opcional. Ambas ejecuciones deben coincidir en pregunta, categoría e ID esperado. Los espacios circundantes se recortan y se conservan las mayúsculas y minúsculas.
- `expected` es el ID de nota correcto. `actual` es el primer ID devuelto. Cada uno puede ser una cadena no vacía, un entero seguro desde −(2⁵³−1) hasta 2⁵³−1, o JSON `null`. El entero 7 coincide con la cadena `"7"`. La cadena `"07"` sigue siendo distinta.
- Ambos campos de ID son requeridos por `check`. Para `collect`, `actual` es opcional y se ignora. Usa IDs estables entre proveedores o mapéalos a etiquetas compartidas antes de ejecutar la comparación.

## Línea de comandos y CI

```sh
python -m memora_checks baseline.json candidate.json --max-regressions 0 --min-accuracy 75 --json
```

Usa archivos JSON UTF-8 regulares de hasta 64 MiB cada uno. Proporciona cada umbral como máximo una vez. Para resúmenes de GitHub, usa un archivo escribible separado de ambas entradas.

El código de salida **0** significa que ambos umbrales se cumplieron, **1** significa que al menos uno falló y **2** indica entrada inválida, argumentos incorrectos o error de acceso a archivos. El CLI imprime un resumen agregado al pasar o fallar. `--json` escribe conteos y métricas legibles por máquina. `--github-summary` también añade Markdown a la ruta en `GITHUB_STEP_SUMMARY`, que proporciona GitHub Actions.

El resumen de GitHub incluye un enlace **Review counts in Memora**. Su fragmento de URL contiene solo el total, los conteos correctos de referencia y candidato, mejoras, regresiones y ambos umbrales. Cualquiera puede editar estos números, así que usa el resultado del trabajo de CI para verificar el resultado. El CLI no realiza solicitudes de red. Abrir el enlace carga la aplicación web en tu navegador.

Para CI, usa la fuente local revisada en el runner y genera tu propio candidato. Ejecuta el comando anterior con el paquete en la ruta de importación de Python.

## Interpreta el resultado

`report.passed` requiere ambos límites enteros inclusivos. `max_regressions` va de 0 a 100,000 y su valor por defecto es 0. `min_accuracy` va de 0 a 100 por ciento y su valor por defecto es 0. Las pruebas comparan conteos exactos antes de redondear.

- `wins` cuenta filas recién acertadas. `losses` cuenta filas recién falladas. `unchanged` incluye casos donde ambas ejecuciones devolvieron distintos IDs incorrectos.
- `hits` cuenta notas recuperadas correctamente, `rejected` cuenta abstenciones correctas y `correct` suma ambos. Los mismos conteos para la ejecución anterior usan el prefijo `baseline_`. Los denominadores son `answerable` y `total - answerable`.
- `accuracy`, `baseline_accuracy` y `delta` son fracciones. Multiplica `delta` por 100 para obtener el cambio en puntos porcentuales.
- `p_value` es la probabilidad exacta bilateral de McNemar calculada sobre pares discordantes. Es 1 sin cambios. Las colas extremas pueden subdesbordar a cero. Interprétala con cautela para casos relacionados. No afecta a los umbrales.

`report.to_dict()`, stdout y el resumen de GitHub omiten preguntas, categorías e IDs de notas. Un ID correcto prueba solo la recuperación. Evaluar el texto de una respuesta generada requiere una verificación aparte.

## Desarrollar

Ejecuta el [ejemplo sintético raíz](https://github.com/danielfullsite/memora-checks#readme) con el CLI instalado. Para compilar desde el código fuente, ejecuta `python -m pip wheel . --no-deps --wheel-dir dist` desde el directorio `python` del repositorio.

## Licencia

Esta distribución independiente está bajo licencia Apache-2.0; consulta LICENSE y NOTICE. Los servicios alojados de Memora y los módulos propietarios no están incluidos.

## Privacidad del CLI / CLI privacy

Checks 0.1.16 no transmite datos de uso ni crea un identificador incluso con MEMORA_TELEMETRY_URL configurada. Usa `--no-telemetry` o `MEMORA_TELEMETRY=0` para desactivar la medición. El aviso aparece en stderr. El SDK sigue siendo local.

Checks 0.1.16 does not transmit usage data or create an installation ID, even with MEMORA_TELEMETRY_URL set. Use `--no-telemetry` or `MEMORA_TELEMETRY=0` to opt out. The notice goes to stderr. SDK calls remain local.
