<h1 align="center">
  <img src="docs/brand/memora.svg" width="72" height="72" alt=""><br>
  Memora Checks
</h1>

<p align="center">
  <strong>Pruebas de regresión para RAG y buscadores de documentos.</strong>
</p>

<p align="center">
  Para quien desarrolla aplicaciones que buscan en documentos antes de que una IA responda. Después de cambiar el modelo de embeddings, la forma de partir los textos, el reranker o el índice, Memora Checks compara las dos versiones pregunta por pregunta y nombra las que perdieron su fuente.
</p>

<p align="center">
  <a href="https://github.com/danielfullsite/memora-checks/actions/workflows/ci.yml"><img alt="Estado de las pruebas" src="https://img.shields.io/github/actions/workflow/status/danielfullsite/memora-checks/ci.yml?branch=main&label=CI"></a>
  <a href="https://pypi.org/project/memora-checks/"><img alt="Versión en PyPI" src="https://img.shields.io/pypi/v/memora-checks?label=PyPI"></a>
  <a href="https://www.npmjs.com/package/memora-checks"><img alt="Versión en npm" src="https://img.shields.io/npm/v/memora-checks?label=npm"></a>
  <a href="LICENSE"><img alt="Licencia: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue"></a>
</p>

<p align="center">
  <a href="docs/README.es.md">Documentación</a> ·
  <a href="https://htmlpreview.github.io/?https://github.com/danielfullsite/memora-checks/blob/main/examples/lancedb-upgrade/demo.html">Demo en vivo (en inglés)</a> ·
  <a href="examples/README.md">Ejemplos</a> ·
  <a href="lab/README.md">Estudios</a>
</p>

<p align="center">
  <a href="README.md">English</a> · Español · <a href="README.pt-BR.md">Português</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="examples/lancedb-upgrade/README.md">
    <picture>
      <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/img/terminal-dark-narrow.svg">
      <source media="(max-width: 600px)" srcset="docs/img/terminal-light-narrow.svg">
      <source media="(prefers-color-scheme: dark)" srcset="docs/img/terminal-dark.svg">
      <img src="docs/img/terminal-light.svg" width="880" alt="Salida de memora-checks en la terminal con 300 preguntas. El acierto entre los cinco primeros resultados sube de 0.9267 a 0.94, pero 8 preguntas empeoran. Aparecen las tres primeras, con la fuente que perdieron y su puesto antes y después. El código de salida es 1.">
    </picture>
  </a>
</p>

<p align="center">
  <sub>Actualización de LanceDB, de la 0.17.0 a la 0.42.1, con 300 preguntas públicas. El promedio subió y ocho preguntas perdieron su fuente.<br>Salida real, con color añadido, líneas largas partidas y la lista abreviada.</sub>
</p>

<p align="center">
  <a href="https://danielfullsite.github.io/memora-checks/what-the-average-hides/#es-bge-3"><strong>Mira lo que el promedio esconde</strong></a>: diez cambios de búsqueda, 3,672 preguntas públicas, cada una antes y después.
</p>

- **Resultados por pregunta.** Cada fuente perdida o ganada, con su puesto antes y después.
- **Hecho para integración continua y pre-commit.** Código de salida 1 cuando una pregunta pierde su fuente. [Cómo configurarlo](docs/guide.md#make-the-check-part-of-your-next-release) (en inglés).
- **Python y Node.js.** La misma comparación desde cualquiera de las dos líneas de comandos, o como biblioteca.
- **Texto, JSON, CSV o HTML.** El reporte HTML es un solo archivo que puedes abrir y compartir.
- **Corre en tu computadora.** Sin dependencias, sin cuenta y sin clave de API.

## Instalación

```sh
pip install memora-checks                  # Python 3.10 o posterior
npm install --save-dev memora-checks       # Node.js 20 o posterior
```

Para probarlo con un ejemplo pequeño e inventado antes de agregarlo a un proyecto:

```sh
uvx memora-checks --demo
npx memora-checks --demo
```

<a id="prueba-tu-aplicación"></a>

## Uso

**1. Guarda lo que tu buscador devuelve hoy.** Escribe algunas preguntas con la fuente que cada una debe encontrar y pasa tu propia función de búsqueda. Cinco preguntas bastan para empezar.

```python
# record_search.py
import sys

from memora_checks import record
from my_app import search  # tu función de búsqueda

questions = {
    "What is the refund window?": ["returns-v2"],
    "Where do I download an invoice?": ["billing"],
}

record(sys.argv[1], questions, lambda q: [hit.id for hit in search(q)])
```

```sh
python record_search.py before.jsonl
```

**2. Haz tu cambio y guarda otra vez.**

```sh
python record_search.py after.jsonl
```

**3. Compara.** En `--k` pon cuántos resultados recibe tu modelo.

```sh
memora-checks before.jsonl after.jsonl --k 5
```

```text
recall@5: 1.0 before, 0.5 after (2 questions)
1 worse, 0 better, 0 mixed, 0 lower
  WORSE What is the refund window?: lost returns-v2 (rank 1 -> not returned)
```

Para obtener un reporte que se abre en el navegador, agrega `--format html --output report.html`. Contiene tus preguntas y los identificadores de tus fuentes, así que revísalo antes de compartirlo.

<details>
<summary>Los mismos pasos en Node.js</summary>

```js
// record-search.mjs
import { record } from "memora-checks/ranked";
import { search } from "./my-app.js"; // tu función de búsqueda

const questions = {
  "What is the refund window?": ["returns-v2"],
  "Where do I download an invoice?": ["billing"],
};

await record(process.argv[2], questions, async (q) => (await search(q)).map((hit) => hit.id));
```

```sh
node record-search.mjs before.jsonl
# haz tu cambio
node record-search.mjs after.jsonl
npx memora-checks before.jsonl after.jsonl --k 5
```

</details>

¿Ya tienes archivos de resultados? [Indica los nombres de tus campos JSON o JSONL](python/README.es.md#tu-propio-archivo-de-resultados) en lugar de guardar otra vez.

## Integración continua

Guarda `before.jsonl` en el repositorio y compáralo en cada pull request. El trabajo falla cuando una pregunta pierde su fuente. Usa un índice de prueba que el trabajo pueda construir o alcanzar.

```yaml
# .github/workflows/retrieval.yml
name: Retrieval
on: pull_request
permissions:
  contents: read
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt memora-checks
      - run: python record_search.py after.jsonl
      - run: memora-checks before.jsonl after.jsonl --k 5 --github-summary
```

| Código de salida | Significado |
| ---: | --- |
| 0 | Ninguna pregunta empeoró, o no más de las que permite `--max-lost` |
| 1 | Al menos una pregunta perdió su fuente |
| 2 | No se pueden comparar los archivos |

`memora-checks init` puede escribir por ti las preguntas, la referencia y el flujo de trabajo, en [Python](python/README.es.md#configúralo-en-tu-propio-repositorio) o en [Node.js](javascript/README.es.md#configura-tu-proyecto). Si prefieres no guardar un archivo de referencia, usa el [flujo que corre las dos versiones](examples/github-actions/README.md) (en inglés).

## Integraciones

| Herramienta | Guía |
| --- | --- |
| LangChain | [Comparar dos buscadores](docs/guides/langchain-retriever.md) · [Registrar una cadena](python/README.es.md#langchain) · [`langchain-memora-checks`](integrations/langchain/README.md) |
| LlamaIndex | [Revisar una reindexación](examples/stale-rag/README.md) |
| pytest | [Dos fixtures](python/README.md#inside-pytest) |
| Bases vectoriales | [Adaptadores](examples/adapters/README.md) para Qdrant, Chroma y otras |
| Ragas, Promptfoo, DeepEval | [Aprovechar tus exportaciones](docs/README.es.md#integraciones) |
| Haystack, Dify | [Ejemplo con Haystack](examples/haystack/README.md) · [Captura de Dify](examples/dify-capture/README.md) |

## Resultados medidos

Tres cambios que subieron el total de aciertos, y lo que pasó con cada pregunta. Hay acierto cuando una fuente esperada está entre los primeros 5 o 3 resultados.

| Cambio | Preguntas | Aciertos | Perdidas | Ganadas |
| --- | ---: | ---: | ---: | ---: |
| [LanceDB, de 0.17.0 a 0.42.1](reports/2026-12-two-year-upgrade/README.md), primeros 5 | 300 | 278 a 282 | **8** | 12 |
| [Embeddings, de MiniLM-L6 a MPNet](lab/01-retrieval-depth/README.md), primeros 3 | 3,672 | 1,682 a 1,731 | **318** | 367 |
| [Agregar un reranker cross-encoder](research/rank-v4/README.md), primeros 3 | 3,672 | 1,388 a 1,579 | **214** | 405 |

La primera fila usa preguntas de SQuAD y las otras dos, cinco conjuntos de datos de BEIR. Cada estudio incluye sus datos, su código y sus límites. [Todos los estudios](docs/README.es.md#estudios)

**Corrección, 26 de diciembre de 2026:** en uno de los cinco conjuntos, ArguAna, casi todas las consultas encuentran su propio texto, que ocupa uno de los tres lugares. Sin él, el reranker pierde **182** de 1,500 aciertos y gana 386, y el cambio de embeddings pierde **323** de 1,799 y gana 376. Gracias a John6666, que [lo encontró](https://discuss.huggingface.co/t/a-reranker-left-recall-10-identical-and-214-of-1-388-queries-lost-their-evidence/194610/4). [Detalles, en inglés](research/rank-v4/README.md#correction-december-26-2026)

## Límites

- Revisa qué fuentes se recuperaron, no si la respuesta generada es correcta.
- Tú decides qué fuente debe encontrar cada pregunta. Una etiqueta equivocada da un resultado equivocado.
- Los identificadores de las fuentes deben ser los mismos en las dos corridas. Si cambian al reconstruir el índice, asócialos primero.
- Una muestra pequeña puede no detectar una regresión. [Calcula cuántas preguntas necesitas](lab/02-smoke-tests/README.md).

## Documentación

- [Índice de la documentación](docs/README.es.md)
- Guías según el cambio (en inglés): [modelo de embeddings](docs/guides/embedding-model-change.md), [índice](docs/guides/reindex.md), [partición de textos](docs/guides/chunking-change.md), [reranker](docs/guides/reranker-change.md), [entorno de ejecución](docs/guides/runtime-change.md)
- Referencia: [Python](python/README.es.md), [Node.js](javascript/README.es.md)

## Contribuir

Los reportes de fallos, los adaptadores y los ejemplos son bienvenidos. Empieza por la [guía para contribuir](CONTRIBUTING.md) o por una [tarea para principiantes](https://github.com/danielfullsite/memora-checks/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22). Para pedir ayuda, usa [Discussions](https://github.com/danielfullsite/memora-checks/discussions). Las vulnerabilidades se reportan según la [política de seguridad](SECURITY.md).

## Licencia

[Apache-2.0](LICENSE). Memora Core y Cloud son productos aparte, de código cerrado, y no hacen falta.
