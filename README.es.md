# Memora Checks

**¿Qué preguntas dejaron de encontrar su fuente después de actualizar tu buscador?**

Tu aplicación busca en documentos antes de que una IA responda. Cambias el modelo, la forma de partir los textos o el índice, y algunas preguntas pueden dejar de encontrar el documento correcto aunque el promedio se vea bien. Memora Checks te dice cuáles.

**[Abre la demo: funciona en el teléfono, sin instalar nada](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html)** (en inglés). En tu computadora:

```sh
uvx memora-checks --demo    # Python 3.10 o superior
npx memora-checks --demo    # Node.js 20 o superior
```

¿No usas `uv`? Instala con `pip install memora-checks` y ejecuta `memora-checks --demo`.

[English](README.md) · [Python](python/README.es.md) · [Node.js](javascript/README.es.md) · [Skills](skills/README.es.md)

En una [prueba con LanceDB](reports/2026-12-two-year-upgrade/), el número de preguntas que recuperaron la fuente esperada entre los cinco primeros resultados subió de **278 a 282 sobre 300**. La mejora neta de cuatro oculta dos grupos.

| Qué pasó con la fuente esperada | Preguntas |
| --- | ---: |
| Apareció entre los cinco primeros resultados | 12 |
| Salió de los cinco primeros resultados | 8 |
| Siguió dentro o siguió fuera | 280 |

Por ejemplo, para una pregunta sobre presidentes de EE. UU., el párrafo de Harvard pasó del puesto 2 al 8. Si solo envías cinco pasajes al modelo, ese párrafo ya no llega al contexto. La prueba mide la recuperación de evidencia. Para saber si cambió la respuesta final hay que evaluarla por separado.

En la [demo](https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html), pasa de 5 a 10 resultados y mira qué fuentes vuelven.

**[Probar en Google Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/compare.ipynb)** · Elige seis pasajes. Ambas versiones logran 284 aciertos de 300, pero siete preguntas pierden su fuente y otras siete la ganan. Cambia el límite para ver cuáles son. No necesitas instalar nada ni usar claves.

## Reproduce el resultado

Con Git y Python 3.10 o superior puedes comparar los archivos guardados sin instalar dependencias ni usar claves.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks
cd memora-checks/examples/lancedb-upgrade
python ../ranked/ranked_diff.py before.jsonl after.jsonl --k 5
```

El código de salida 1 indica que hay pérdidas. Busca la primera línea con WORSE y repite la comparación con diez pasajes.

```sh
python ../ranked/ranked_diff.py before.jsonl after.jsonl --k 10 --report-only
```

El párrafo del puesto 8 vuelve a entrar. Ahora hay seis pérdidas respecto a la búsqueda anterior al cambio con el mismo límite de diez. [Compara las preguntas para cada límite](examples/lancedb-upgrade/eight-losses.md).

## ¿Qué olvida tu agente cuando cambias de modelo?

[Lab 06 · El reto del relevo](lab/06-agent-handoff/#en-español) sigue una decisión en un hilo público. Dos listas conservaron siete motivos para pedir revisión humana, pero cambió quién podía resolver un desacuerdo. ¿Qué pasa cuando Claude, ChatGPT o Gemini reciben solo una nota de 160 caracteres a mitad de una tarea?

[Descargar el reto de relevo](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip) · [Guardar el avance y compartir resultados](lab/06-agent-handoff/RESULTS.md#en-español) · [Ver los pasajes originales](lab/06-agent-handoff/TRAIL.md)

[Lab 05](lab/05-memory-regression/#en-español) contiene 36 escenarios originales con dos variantes en inglés y español. El agente programa un envío para las 11:00 y a esa hora le retiran el permiso. ¿Qué cambia si lo retiran a las 11:01? Compara las decisiones de dos modelos con el mismo historial o después de un relevo.

[Descargar el reto bilingüe](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip) · [Comparar dos agentes](lab/05-memory-regression/CHECK.md#en-español)

## ¿Lo publicarías?

Dos agentes intentan resolver las mismas 50 tareas de vuelos. El porcentaje de aciertos sube del 50 % al 59 %. [Toma la decisión en Lab 04](lab/04-would-you-ship/) o [descarga el reto en español](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip). Puedes guardar una tarjeta en PNG para preguntarle a tu equipo antes de revelar el resultado.

## Misma fuente, respuesta incorrecta

En [Benchmark Lab 03](lab/03-same-source/#en-español), cinco cambios de vuelo simulados obtuvieron la puntuación máxima. Cuatro respuestas indicaron mal el reembolso de 414 USD. [Prueba el caso de la tienda en español](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) y decide cuál de dos agentes tenía permiso para cancelar un pedido.

## Prueba tu aplicación

1. Elige cinco preguntas importantes y marca la fuente esperada de cada una.
2. Guarda los identificadores de los pasajes en orden antes y después del cambio. Usa identificadores estables y el límite real de tu aplicación.
3. Revisa cada fuente perdida antes de decidir si aceptas la actualización.

[Comparar archivos propios](python/README.md#your-own-result-file) · [Ejemplo de reindexación](examples/stale-rag/) · [Capturar resultados de Dify](examples/dify-capture/) · [Calcular el tamaño de la muestra](lab/02-smoke-tests/) · [Comparar dos archivos de Ragas](examples/ragas/)

Si la comparación te sirvió, puedes guardar el proyecto con **Star** en GitHub. Para compartir un caso reproducible, consulta la [guía de contribución](CONTRIBUTING.md) y usa datos sintéticos.
