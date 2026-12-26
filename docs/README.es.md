# Documentación

[Memora Checks](../README.es.md) compara dos corridas de un buscador, pregunta por pregunta. Aquí están la puesta en marcha, las referencias y los estudios. [In English](README.md)

## Primeros pasos

**¿Usas Claude o Dify?** [Descarga First Check](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/docs/first-check.html) y abre el archivo localmente. La fuente aprobada es D2. Si antes aparecía D2 en primer lugar y ahora aparece D1, Claude debería mostrar HOLD y Dify, BLOCK. Pulsa **Try a corrected result** y vuelve a copiar los datos para comprobar que el resultado cambia a PASS.

Para repetir la prueba, [consulta el ejemplo en Jupyter](https://nbviewer.org/github/danielfullsite/memora-action/blob/main/examples/first-check.ipynb) o [abre el notebook en Colab](https://colab.research.google.com/github/danielfullsite/memora-action/blob/main/examples/first-check.ipynb). Usa solo identificadores ficticios en Colab, que puede guardar lo que escribas. El notebook genera los datos y predice el resultado. Ejecuta el comando indicado en tu equipo para verificarlo.

| Tarea | Página |
| --- | --- |
| Instalar, guardar dos corridas y compararlas | [Uso](../README.es.md#uso) |
| Dejar que `init` escriba las preguntas, la referencia y el flujo de trabajo | [Python](../python/README.es.md#configúralo-en-tu-propio-repositorio) · [Node.js](../javascript/README.es.md#configura-tu-proyecto) |
| Comparar archivos que ya tienes | [Indicar tus campos](../python/README.es.md#tu-propio-archivo-de-resultados) |
| Decidir cuántas preguntas usar | [Estudio del tamaño de la muestra](../lab/02-smoke-tests/README.md) |
| Revisar una reindexación | [Ejemplo](../examples/stale-rag/README.md) |

## Integraciones

- [LangChain](../python/README.es.md#langchain)
- [Ragas: comparar dos archivos](../examples/ragas/README.md)
- [Promptfoo y DeepEval: aprovechar tus evaluaciones](../examples/README.md#promptfoo-and-deepeval-reuse-your-existing-evaluations)
- [Dify: capturar resultados](../examples/dify-capture/README.md)
- [Habilidades para Claude Code, Codex y Cursor](../skills/README.es.md)

## Referencia

- [Paquete y línea de comandos de Python](../python/README.es.md)
- [Paquete y línea de comandos de Node.js](../javascript/README.es.md)

## Reproducir el ejemplo de LanceDB

Con Git y Python 3.10 o posterior puedes comparar los archivos guardados sin instalar dependencias ni usar claves.

```sh
git clone --depth 1 https://github.com/danielfullsite/memora-checks
cd memora-checks/examples/lancedb-upgrade
python ../ranked/ranked_diff.py before.jsonl after.jsonl --k 5
```

El código de salida 1 es el esperado. Las preguntas con su fuente entre los cinco primeros resultados suben de 278 a 282, de 300. Doce la ganan y ocho la pierden. En una pregunta sobre presidentes de EE. UU., el párrafo de Harvard pasa del puesto 2 al 8.

```sh
python ../ranked/ranked_diff.py before.jsonl after.jsonl --k 10 --report-only
```

Con diez resultados ese párrafo vuelve a entrar, y quedan seis pérdidas respecto a la versión anterior con el mismo límite. [Compara las preguntas para cada límite](../examples/lancedb-upgrade/eight-losses.md) o [abre el cuaderno en Colab](https://colab.research.google.com/github/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/compare.ipynb). Con un límite de seis, ambas versiones logran 284 aciertos de 300, pero siete preguntas pierden su fuente y otras siete la ganan.

La prueba mide la recuperación de fuentes. Para saber si cambió la respuesta final hay que evaluarla por separado.

## Estudios

| Estudio | Qué contiene |
| --- | --- |
| [Seis bibliotecas de RAG, con dos años de diferencia](../reports/2026-12-two-year-upgrade/README.md) | En tres no cambió ninguna pregunta. En las otras tres, 68 preguntas ganaron su fuente y 31 la perdieron. |
| [Cuatro cambios en 3,672 consultas](../research/rank-v4/README.md) | Un cross-encoder dejó igual el Recall@10 y sacó 214 consultas de los tres primeros resultados. |
| [Lab 01: profundidad de búsqueda](../lab/01-retrieval-depth/README.md) | Al pasar de MiniLM-L6 a MPNet, 367 consultas ganaron un acierto entre los tres primeros y 318 lo perdieron. |
| [Lab 02: tamaño de la muestra](../lab/02-smoke-tests/README.md) | Una muestra al azar de 20 de las 300 preguntas de LanceDB no detecta ninguna de las ocho pérdidas el 57 % de las veces. |
| [Lab 03: misma fuente, respuesta incorrecta](../lab/03-same-source/README.md#en-español) | Cinco cambios de vuelo simulados obtuvieron la puntuación máxima. Cuatro respuestas indicaron mal el reembolso de 414 USD. [Descargar el caso de la tienda](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/03-same-source/memora-lab-03.zip) |
| [Lab 04: decidir una actualización](../lab/04-would-you-ship/README.md#en-español) | Dos agentes intentan las mismas 50 tareas de vuelos y el acierto sube del 50 % al 59 %. [Descargar el ejercicio](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/04-would-you-ship/memora-lab-04.zip) |
| [Lab 05: memoria del agente](../lab/05-memory-regression/README.md#en-español) | 36 escenarios con dos variantes, en inglés y en español. Un permiso que termina a las 11:00 o a las 11:01 cambia la decisión correcta. [Descargar](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/05-memory-regression/memora-lab-05.zip) · [Comparar dos agentes](../lab/05-memory-regression/CHECK.md#en-español) |
| [Lab 06: relevo entre agentes](../lab/06-agent-handoff/README.md#en-español) | Siete motivos para pedir revisión humana pasaron de una lista a otra, pero cambió quién resuelve un desacuerdo. La prueba pide a otro agente decidir con una nota de 160 caracteres. [Descargar](https://github.com/danielfullsite/memora-checks/raw/refs/heads/main/lab/06-agent-handoff/memora-lab-06.zip) · [Resultados](../lab/06-agent-handoff/RESULTS.md#en-español) · [Pasajes originales](../lab/06-agent-handoff/TRAIL.md) |

**Corrección, 26 de diciembre de 2026:** en uno de los cinco conjuntos, ArguAna, casi todas las consultas encuentran su propio texto, que ocupa uno de los tres lugares. Sin él, el reranker pierde **182** de 1,500 aciertos y gana 386, y el cambio de embeddings pierde **323** de 1,799 y gana 376. Gracias a John6666, que [lo encontró](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Detalles, en inglés](../research/rank-v4/README.md#correction-december-26-2026)

Si compartes un caso, usa datos sintéticos y sólo totales. La [guía para contribuir](../CONTRIBUTING.md) explica cómo.
