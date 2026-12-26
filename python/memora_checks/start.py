# SPDX-License-Identifier: Apache-2.0
"""Set up a retrieval check in your own repository, and run it. Standard library only, no network of its own.

memora-checks init finds your search function, writes draft questions and a workflow. It never replaces a file.
memora-checks run asks every question again and names the ones that lost their source since the saved run.
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import importlib.util
import inspect
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import traceback
from collections import Counter
from pathlib import Path

from . import __version__, ranked

FOLDER = "retrieval-check"
WORKFLOW = ".github/workflows/retrieval-check.yml"
SKIP = {"node_modules", "venv", ".venv", "env", "site-packages", "dist", "build", "__pycache__", ".git", FOLDER}
ASIDE = {"test", "tests", "testing", "eval", "evals", "evaluation", "benchmark", "benchmarks", "examples", "migrations"}
NOT_THE_APP = ASIDE | {"docs", "notebooks"}  # Folders whose code is not what answers people.
VERBS = (("retriev", 5), ("search", 4), ("similar", 4), ("lookup", 2), ("query", 2), ("rank", 2), ("recommend", 2), ("find", 1),
         ("context", 1))
OTHER_JOBS = re.compile(
    r"web|google|tavily|rewrite|expand|build|make|creat|embed|log|format|parse|valid|cache|config|route|index_|stat|count"
    r"|augment|extract|compile|token|normali|classif|detect|terms|title|url|plugin|stream|multimodal|answer|rerank|^_?(is|has)_"
)
# Names that change something, or that search somewhere else. They are never proposed.
CHANGES = re.compile(
    r"(?:^|_)(delete|remove|drop|clear|purge|reset|insert|update|upsert|save|store|add|set|write|send|post|submit|publish|run|exec"
    r"|execute|sql|crawl|download|scrape|train|sync|mark|record|track|cancel|approve)(?:_|$)"
)
ELSEWHERE = re.compile(r"web|google|bing|tavily|serp|duckduckgo|brave|arxiv|pubmed|wikipedia|youtube|github|jira|slack|libgen|gmail", re.I)
ORDINARY = re.compile(r"(HOME|PATH|USER|LOGNAME|SHELL|TERM|LANG|LC_.*|TMP|TEMP|TMPDIR|PWD|TZ|CI|EDITOR|DISPLAY|HOSTNAME"
                      r"|PYTHON.*|VIRTUAL_ENV|CONDA.*|XDG_.*|GITHUB_.*|RUNNER_.*|MEMORA_.*|UV_.*|PIP_.*|SSL_.*|.*_PROXY)")
LOGS = re.compile(r"log|history|session|feedback|trace|transcript|conversation|user|customer|cache", re.I)
GOLD = ("relevant", "relevant_ids", "relevant_docs", "relevant_doc_ids", "expected", "expected_sources", "expected_source",
        "expected_ids", "gold", "gold_ids", "gold_sources", "sources", "source")
PLAIN = {"str", "bool", "int", "float", "None", "bytes", "set", "Path"}  # What a search does not return.
ASKED = {"query", "question", "q", "text", "prompt", "query_text", "search_query", "user_query", "query_str", "user_question"}
LIMITS = ("k", "top_k", "topk", "top_n", "topn", "n_results", "limit", "num_results", "max_results", "n", "top", "size")
LISTS = ("results", "hits", "matches", "documents", "docs", "source_documents", "sources", "chunks", "contexts", "nodes",
         "points", "items", "passages", "citations", "data")
INSIDE = ("metadata", "payload", "meta", "node", "document", "chunk", "passage", "entity", "_source")
NAMES = ("source", "file_path", "filepath", "source_file", "path", "file_name", "filename", "file", "url", "source_url",
         "link", "source_id", "doc_id", "document_id", "doc", "title", "heading", "section", "slug", "key", "item_id",
         "article_id", "page_id", "id", "_id", "chunk_id", "name")
NOT_DOCS = {"AGENTS", "CLAUDE", "GEMINI", "CHANGELOG", "CONTRIBUTING", "CODE_OF_CONDUCT", "SECURITY", "LICENSE", "NOTICE"}
PLAIN_HEADINGS = {"introduction", "overview", "installation", "table of contents", "contents", "license", "references",
                  "summary", "conclusion", "getting started", "usage", "requirements", "contributing", "changelog"}


STORES = {"Chroma", "FAISS", "Qdrant", "QdrantVectorStore", "PineconeVectorStore", "Pinecone", "PGVector", "InMemoryVectorStore",
          "Weaviate", "WeaviateVectorStore", "Milvus", "LanceDB", "ElasticsearchStore", "MongoDBAtlasVectorSearch",
          "SupabaseVectorStore", "RedisVectorStore", "OpenSearchVectorSearch"}


class Stop(Exception):
    """A message for the person, not a crash."""


def _safe(text: object) -> str:
    """Text from the project or an error, fit to print: without keys and without control characters."""
    said = re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", " ", str(text))
    for name, value in os.environ.items():
        if len(value) >= 8 and re.search(r"KEY|TOKEN|SECRET|PASS|PWD|URL|URI|DSN|CREDENTIAL|AUTH", name) and not ORDINARY.fullmatch(name):
            said = said.replace(value, f"[{name}]")
    said = re.sub(r"(://[^/\s:@]*:)[^@\s]+@", r"\1[hidden]@", said)
    said = re.sub(r"""(?i)((?:key|token|secret|password)\w*["']?\s*[=:]\s*["'])[^"']{6,}""", r"\1[hidden]", said)
    return re.sub(r"\b(?:sk|pk|rk|ghp|gho|ghs|hf|gsk|xox[abps]|AIza|eyJ|pcsk|github_pat)[-_]?[\w-]{12,}(?:\.[\w-]+)*", "[hidden]", said)


# --- Reading the repository -------------------------------------------------------------------------------------------


def _git(folder: Path, *args: str) -> str | None:
    try:
        done = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf8")
    except OSError:
        return None
    return done.stdout if done.returncode == 0 else None


def _files(root: Path, links: bool = False) -> list[Path]:
    """What git would commit, or everything outside the usual build folders."""
    listed = _git(root, "ls-files", "-co", "--exclude-standard", "-z")
    if listed is None:
        found = [path for path in root.rglob("*") if path.is_file()]
    else:
        found = [root / name for name in listed.split("\0") if name]
    return sorted(path for path in found if not SKIP & set(path.relative_to(root).parts)
                  and (path.is_file() or links and path.is_symlink()))


def _parsed(path: Path) -> ast.Module | None:
    try:
        return ast.parse(path.read_text(encoding="utf8"))
    except (SyntaxError, ValueError, OSError):
        return None


def _module(path: Path, root: Path, imported: Counter) -> tuple[str, Path]:
    """How the repository itself imports this file, and the folder that has to be on the path for that."""
    parts = path.relative_to(root).with_suffix("").parts
    if parts[-1] == "__init__":
        parts = parts[:-1]
    names = [(imported[".".join(parts[at:])], at) for at in range(len(parts))]
    used = [(count, -at) for count, at in names if count and (at < len(parts) - 1 or len(parts) == 1 or count > 1)]
    if used:
        at = -max(used)[1]
    else:
        at = len(parts) - 1
        while at and (root.joinpath(*parts[:at]) / "__init__.py").exists():
            at -= 1
        # Folders without __init__.py are imported from the first one that other files import from.
        tops = [i for i in range(at) if any(name.split(".")[0] == parts[i] for name in imported)]
        at = tops[0] if tops else at
    while at < len(parts) - 1 and not all(part.isidentifier() for part in parts[at:]):
        at += 1
    return ".".join(parts[at:]), root.joinpath(*parts[:at])


def _signature(function: ast.FunctionDef | ast.AsyncFunctionDef, method: bool) -> tuple[str | None, list[str], str | None]:
    """The parameter that takes the question, what else has no default, and the one that limits the results."""
    spec = function.args
    names = [arg.arg for arg in [*spec.posonlyargs, *spec.args]]
    free = names[: len(names) - len(spec.defaults)]
    free += [arg.arg for arg, default in zip(spec.kwonlyargs, spec.kw_defaults) if default is None]
    names += [arg.arg for arg in spec.kwonlyargs]
    if method:
        names, free = names[1:], free[1:]
    asked = next((name for name in names if name in ASKED), None)
    limit = next((name for name in names if name in LIMITS), None)
    return asked, [name for name in free if name not in (asked, limit)], limit


def _is_sql(function: ast.AST, asked: str) -> bool:
    """Whether the question itself would be run as a command by a database."""
    return any(
        isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("execute", "executescript", "executemany", "raw", "read_sql")
        and node.args and getattr(node.args[0], "id", "") == asked
        for node in ast.walk(function)
    )


def _framework(value: ast.AST | None, llama: bool) -> tuple[str, str] | None:
    """The method to ask, and its limit, if this code makes a LangChain or LlamaIndex retriever or a vector store."""
    if not isinstance(value, ast.Call):
        return None
    name = getattr(value.func, "attr", getattr(value.func, "id", ""))
    if name == "as_retriever" or name.endswith("Retriever") and name != "BaseRetriever":
        return ("retrieve" if llama else "invoke"), ""
    if name == "as_query_engine":
        return "query", ""
    of = getattr(getattr(value.func, "value", None), "id", "")
    if name in STORES or of in STORES and name.startswith(("from_", "load_")):
        return "similarity_search", "k"
    return None


def _own(function: ast.AST):
    """What a function does itself, without the functions defined inside it."""
    for node in ast.iter_child_nodes(function):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            yield node
            yield from _own(node)


def _made(tree: ast.Module, llama: bool, theirs: set[str]) -> list[tuple]:
    """Module variables, and functions without arguments, that hold or return a retriever or a vector store."""
    found = []

    def kind_of(value: ast.AST | None) -> tuple[str, str] | None:
        """A class that the project defines itself is not one of the framework, whatever its name."""
        return None if getattr(getattr(value, "func", None), "id", "") in theirs else _framework(value, llama)

    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            kind = kind_of(node.value)
            if kind:
                found.append((node.targets[0].id, False, kind, node.lineno))
        elif isinstance(node, ast.FunctionDef) and node.name != "main" and not any(_signature(node, False)[:2]):
            names = {part.targets[0].id: part.value for part in _own(node)
                     if isinstance(part, ast.Assign) and isinstance(part.targets[0], ast.Name)}
            for part in _own(node):
                if isinstance(part, ast.Return):
                    kind = kind_of(names.get(getattr(part.value, "id", ""), part.value))
                    if kind:
                        found.append((node.name, True, kind, node.lineno))
                        break
    return found


def find_searches(root: Path, files: list[Path]) -> list[dict]:
    """Functions that look like a search, the best one first. Nothing is imported or run."""
    trees = {path: tree for path in files if path.suffix == ".py" and path.stem.isidentifier() and (tree := _parsed(path))}
    imported: Counter = Counter()
    for tree in trees.values():
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                imported[node.module] += 1
                imported.update(f"{node.module}.{name.name}" for name in node.names)
            elif isinstance(node, ast.Import):
                imported.update(name.name for name in node.names)
    theirs = {node.name for tree in trees.values() for node in tree.body if isinstance(node, ast.ClassDef)}
    called: dict[str, set] = {}  # Who calls each name, and where each class is built.
    built_at: dict[str, list[str]] = {}
    makers: dict[str, tuple] = {}
    heirs: dict[str, list[tuple]] = {}
    for path, tree in trees.items():
        if NOT_THE_APP & {part.lower() for part in path.relative_to(root).parts[:-1]} or path.stem.startswith("test_"):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(getattr(node.func, "value", None), "id", "") != "re":
                name = getattr(node.func, "id", getattr(node.func, "attr", ""))
                called.setdefault(name, set()).add(path)
                if name[:1].isupper():
                    built_at.setdefault(name, []).append(f"{path.relative_to(root).as_posix()}:{node.lineno}")
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    heirs.setdefault(getattr(base, "id", getattr(base, "attr", "")), []).append((node, path))
            if {"docs", "scripts", "tools"} & {part.lower() for part in path.relative_to(root).parts[:-1]}:
                continue
            if isinstance(node, ast.FunctionDef) and not _signature(node, False)[1] and not node.args.args[:1]:
                gives = {getattr(node.returns, "id", getattr(node.returns, "value", None))}
                gives |= {getattr(part.value.func, "id", None) for part in _own(node)
                          if isinstance(part, ast.Return) and isinstance(part.value, ast.Call)}
                for name in gives:
                    if isinstance(name, str) and name[:1].isupper():
                        makers.setdefault(name, (path, node.name))
    found = []
    for path, tree in trees.items():
        place = path.relative_to(root)
        if NOT_THE_APP & {part.lower() for part in place.parts[:-1]} or re.match(r"test_|conftest|setup$|.*_test$", path.stem):
            continue
        for name, call, (method, limit), line in _made(tree, any(key.startswith("llama_index") for key in imported), theirs):
            module, base = _module(path, root, imported)
            found.append({
                "score": 8 + 2 * (method != "similarity_search") + ("ensemble" in name.lower() or "hybrid" in name.lower()),
                "module": module, "base": base, "owner": None, "ready": None, "build": [], "name": name, "asked": "", "needs": [],
                "limit": limit or None, "maker": None, "fills": [], "seen": [], "wait": False, "method": method, "call": call,
                "where": f"{place.as_posix()}:{line}",
            })
        built = {
            node.value.func.id: node.targets[0].id
            for node in tree.body
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
            and isinstance(node.targets[0], ast.Name)
        }
        for owner in [None, *(node for node in tree.body if isinstance(node, ast.ClassDef))]:
            for node in (tree if owner is None else owner).body:
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                name = node.name.lower()
                asked, needs, limit = _signature(node, owner is not None)
                points = max((value for verb, value in VERBS if verb in name), default=0)
                if not points or not asked or OTHER_JOBS.search(name) or name.startswith("__"):
                    continue
                if CHANGES.search(name) or _is_sql(node, asked):
                    continue
                gives = ast.unparse(node.returns).strip("'\"") if node.returns else ""
                if gives in PLAIN or re.match(r"(list|set|dict|tuple|List|Set)\[str\b", gives) and "query" in name:
                    continue
                ready, build, maker, lives = None, [], None, path
                if owner is not None and owner.name not in built_at:
                    # A base class nobody builds: the class that inherits it is the one the app uses.
                    heir = next((pair for pair in heirs.get(owner.name, []) if pair[0].name in built_at), None)
                    if heir:
                        whole, (owner, lives) = owner, heir
                if owner is not None:
                    ready = built.get(owner.name)
                    start = next((item for item in owner.body if getattr(item, "name", "") == "__init__"), None)
                    build = [] if ready or start is None else _signature(start, True)[1]
                    if not ready and start is not None:
                        first = _signature(start, True)[0]
                        build += [first] if first and not start.args.defaults else []
                    maker = None if ready else makers.get(owner.name)
                    build = [] if maker else build
                    if any(getattr(base, "id", getattr(base, "attr", "")) in ("ABC", "Protocol") for base in owner.bases):
                        continue
                score = points + (3 if not needs else -2 * len(needs)) + (2 if not build else -2 * len(build))
                score -= 2 * name.startswith("_") + 3 * bool(node.decorator_list)
                score += any(re.search(r"rag|search|retriev", part.lower()) for part in place.parts)
                score += 2 * bool(called.get(node.name, set()) - {path}) + 2 * bool(ready or maker)
                score -= 2 * (owner is not None and not ready and not maker)  # An index somebody has to fill first.
                # One part of a search, or a store of something else, rather than what answers people.
                score -= 2 * bool(re.search(r"bm25|tf_?idf|sparse|dense|colpali|cache|keyword|parquet", f"{owner.name if owner else name}".lower()))
                score -= 3 * (asked in ("text", "prompt"))
                score -= 6 * bool(ELSEWHERE.search(f"{path.stem} {owner.name if owner else ''} {name}"))
                score += "hybrid" in f"{place} {owner.name if owner else ''}".lower()
                module, base = _module(lives, root, imported)
                found.append({
                    "score": score, "module": module, "base": base, "owner": owner.name if owner else None, "ready": ready,
                    "build": build, "name": node.name, "asked": asked, "needs": needs, "limit": limit,
                    "maker": maker and (_module(maker[0], root, imported)[0], maker[1]),
                    "fills": [part.name for part in owner.body if isinstance(part, ast.FunctionDef) and re.match(
                        r"add|index|fit|build|load|ingest|upsert|insert|update|from_", part.name)][:4] if owner else [],
                    "seen": built_at.get(owner.name, [])[:3] if owner else [],
                    "wait": isinstance(node, ast.AsyncFunctionDef), "where": f"{place.as_posix()}:{node.lineno}",
                })
                if lives is not path:
                    owner = whole
    return sorted(found, key=lambda item: (-item["score"], item["where"]))


def _label(item: dict) -> str:
    return f"{item['module']}:{item['owner'] + '.' if item['owner'] else ''}{item['name']}"


# --- What a search returns --------------------------------------------------------------------------------------------


def _get(value: object, name: str) -> object:
    if isinstance(value, dict):
        return value.get(name)
    if isinstance(value, (str, int, float, list, tuple)) or value is None:
        return None
    found = getattr(value, name, None)
    return None if callable(found) else found


def _step(value: object, name: str) -> str:
    # A key can hold any text, also from a document, so it goes in as a quoted literal and never as code.
    return f"[{json.dumps(name) if isinstance(name, str) else repr(name)}]" if isinstance(value, dict) else f".{name}"


def _is_id(value: object) -> bool:
    return isinstance(value, (str, Path)) and bool(str(value).strip()) or type(value) is int


def read_ids(found: object, varied: int = 3) -> tuple[str, str, str] | None:
    """The code that turns this answer into IDs: the list, the ID of each hit, and what that ID is."""
    at, hits = "found", found
    if isinstance(hits, tuple) and len(hits) == 2 and isinstance(hits[0], list):
        at, hits = "found[0]", hits[0]
    if not isinstance(hits, (list, tuple)):
        if not isinstance(hits, (dict, str, bytes)) and hasattr(hits, "__iter__") and not hasattr(hits, "model_fields"):
            at, hits = "list(found)", list(hits)
        else:
            both = [(name, _get(hits, name)) for name in ("metadatas", "ids")]  # Chroma: one list per question.
            for name, value in both:
                if isinstance(value, list) and value and isinstance(value[0], list) and all(value[0]):
                    reading = read_ids(value[0], varied)
                    if reading and (name == "ids" or reading[2] != "id"):
                        return f'found["{name}"][0]', reading[1], "id" if name == "ids" else reading[2]
            inner = [(name, _get(hits, name)) for name in LISTS]
            name = next((name for name, value in inner if isinstance(value, (list, tuple)) and value), None)
            if name is None and isinstance(hits, dict):
                name = next((key for key, value in hits.items() if type(key) in (str, int) and isinstance(value, list) and value), None)
            if name is None:
                return None
            at, hits = "found" + _step(hits, name), _get(hits, name)
            if isinstance(hits[0], list):  # One list per question, as Chroma answers.
                at, hits = at + "[0]", hits[0]
    if not hits:
        return None
    hit, pick = "hit", list(hits)
    if isinstance(pick[0], (tuple, list)) and pick[0]:
        spot = next((i for i, part in enumerate(pick[0]) if not isinstance(part, float) and _reads(part)), None)
        if spot is None:
            return None
        hit, pick = f"hit[{spot}]", [part[spot] for part in pick]
    if all(isinstance(value, str) for value in pick):
        if max(map(len, pick)) > 200 or any("\n" in value for value in pick):
            return at, f'" ".join({hit}.split())[:80]', "the first words of each passage"
        return at, hit, "the text it returns"
    if all(type(value) is int for value in pick):
        return at, f"str({hit})", "a number"
    options = []
    for outer in ("", *INSIDE):
        inner = [_get(value, outer) if outer else value for value in pick]
        if any(value is None or isinstance(value, str) for value in inner):
            continue
        for deep in ("", "metadata") if outer in ("node", "document", "chunk") else ("",):
            last = [_get(value, deep) if deep else value for value in inner]
            for name in NAMES:
                values = [_get(value, name) for value in last]
                if all(map(_is_id, values)):
                    code = hit + (_step(pick[0], outer) if outer else "") + (_step(inner[0], deep) if deep else "")
                    code += _step(last[0], name)
                    rank = (NAMES.index(name), INSIDE.index(outer) if outer else -1)
                    options.append((varied and len(set(map(str, values))) == 1 and len(values) >= varied, rank, code, values, name))
    if options:
        _, _, code, values, name = min(options, key=lambda option: option[:2])
        return at, code if isinstance(values[0], str) else f"str({code})", name
    texts = [name for name in ("page_content", "text", "content", "chunk_text", "body") if isinstance(_get(pick[0], name), str)]
    if texts:
        return at, f'" ".join({hit}{_step(pick[0], texts[0])}.split())[:80]', "the first words of each passage"
    return None


def _shape(value: object, deep: int = 3) -> str:
    """What a value is made of, without its contents."""
    if isinstance(value, dict):
        inner = ", ".join(f"{name}: {_shape(part, deep - 1)}" for name, part in list(value.items())[:8]) if deep else "..."
        return "{" + inner + "}"
    if isinstance(value, (list, tuple)):
        return f"{len(value)} x {_shape(value[0], deep - 1)}" if value and deep else "an empty list" if not value else "a list"
    names = [name for name in getattr(value, "__dict__", {}) if not name.startswith("_")][:8]
    return type(value).__name__ + (f"({', '.join(names)})" if names else "")


_seen: list = []


def read_sources(found: object) -> list[str]:
    """The source of each result, for a search whose answers were not seen when the file was written."""
    lists = [value for value in found.values() if isinstance(value, list)] if isinstance(found, dict) else []
    if hasattr(found, "__len__") and not len(found) or lists and not any(lists):  # type: ignore[arg-type]
        return []
    reading = read_ids(found, varied=0)
    if reading is None:
        raise ValueError(f"I could not tell which part names the source. It returned {_shape(found)}. Say it on the last line of search.py")
    _seen.append(found)
    hits = eval(reading[0], {"found": found})  # noqa: S307  Code from read_ids above, never from a file.
    return list(dict.fromkeys(eval(reading[1], {"hit": hit}) for hit in hits))  # noqa: S307


def _reads(part: object) -> bool:
    return isinstance(part, (str, int, dict)) or hasattr(part, "__dict__") or hasattr(part, "__slots__")


# --- The files it writes ----------------------------------------------------------------------------------------------

ADAPTER = '''"""How memora-checks asks your search a question. Yours to edit: init never writes it again."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT{base}))
{extra}
{imports}

K = {k}  # how many results reach your model
{setup}

def search(question):
    """Return the source of each result, best first. Use names that survive a rebuild of the index."""
    found = {call}
    return {ids}
'''


def adapter(item: dict, root: Path, k: int, reading: tuple[str, str, str] | None, fill: bool = False) -> str:
    base = "".join(f" / {json.dumps(part)}" for part in item["base"].relative_to(root).parts)
    owner, name = item["owner"], item["name"]
    slots = lambda names: "".join(f", {need}=..." for need in names)  # noqa: E731
    setup = ""
    if item.get("method"):
        imports, target = f"from {item['module']} import {name}", f"{'searcher' if item['call'] else name}.{item['method']}"
        setup = f"searcher = {name}()\n" if item["call"] else ""
    elif owner is None:
        imports, target = f"from {item['module']} import {name} as your_search", "your_search"
    elif item["ready"]:
        imports, target = f"from {item['module']} import {item['ready']} as searcher", f"searcher.{name}"
    elif item["maker"]:
        imports, target = f"from {item['maker'][0]} import {item['maker'][1]}", f"searcher.{name}"
        setup = f"searcher = {item['maker'][1]}()\n"
    else:
        imports, target = f"from {item['module']} import {owner}", f"searcher.{name}"
        setup = f"searcher = {owner}({slots(item['build'])[2:]})\n"
        if fill:
            setup += f"...  # fill it here, for example searcher.{(item['fills'] or ['add'])[0]}(your documents)\n"
    limit = f", {item['limit']}=max(K, 10)" if item["limit"] else ""
    asked = f"{item['asked']}=" if item["asked"] else ""
    call = f"{target}({asked}question{limit}{slots(item['needs'])})"
    extra = ""
    if item["wait"]:
        extra, call = "import asyncio\n", f"asyncio.run({call})"
    if reading:
        at, hit, _ = reading
        ids = f"list(dict.fromkeys({hit} for hit in {at}))"
    else:
        extra += "\nfrom memora_checks.start import read_sources\n"
        ids = "read_sources(found)  # or say it yourself: [hit[\"source\"] for hit in found]"
    return ADAPTER.format(base=base, extra=extra, imports=imports, k=k, setup=setup, call=call, ids=ids)


def _unfinished(path: Path) -> list[int]:
    """Lines of the adapter where a value is still written as three dots."""
    tree = ast.parse(path.read_text(encoding="utf8"))
    return sorted({node.lineno for node in ast.walk(tree) if isinstance(node, ast.Constant) and node.value is Ellipsis})


def _load(folder: Path):
    path = folder / "search.py"
    if not path.exists():
        raise Stop(f"There is no {FOLDER}/search.py here. Run memora-checks init first, from the same folder.")
    dots = _unfinished(path)
    if dots:
        raise Stop(f"{FOLDER}/search.py still has ... on line {', '.join(map(str, dots))}. Put your own values there, "
                   "then run memora-checks init again.")
    spec = importlib.util.spec_from_file_location("memora_retrieval_check", path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except (Exception, SystemExit) as error:
        raise Stop(_failure(f"{FOLDER}/search.py could not start", error)) from error
    return module


def _failure(what: str, error: BaseException) -> str:
    frames = traceback.extract_tb(error.__traceback__)
    where = next((f" ({Path(f.filename).name}:{f.lineno})" for f in reversed(frames) if "site-packages" not in f.filename), "")
    lines = str(error).strip().splitlines() or [""]
    text = f"{what}: {type(error).__name__}: {_safe(lines[0])[:300]}{where}"
    if isinstance(error, ModuleNotFoundError) and error.name:
        text += ("\nInstall memora-checks in the same environment as your app, so it can import it: "
                 "pip install memora-checks, or uv run --with memora-checks memora-checks init")
    return text


def _name(source: str) -> str:
    """One line per source, and no signed links: they hold a key and change every time."""
    if re.match(r"https?://", source) and re.search(r"[?&][\w-]*(sig|signature|token|key|expires|credential)[\w-]*=", source, re.I):
        source = source.partition("?")[0]
    return " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", source).split())


def _ask(module, question: str) -> list[str]:
    try:
        ids = module.search(question)
        ids = asyncio.run(ids) if inspect.isawaitable(ids) else ids
        # A path on this machine means nothing on another one.
        here = f"{getattr(module, 'ROOT', Path.cwd())}{os.sep}"
        ids = [_name(str(value).replace(here, "")) for value in ids]
    except (Exception, SystemExit) as error:
        raise Stop(_failure(f"Your search failed on {question!r}", error)) from error
    if not all(ids):
        raise Stop(f"Your search returned a result with no name on {question!r}. See {FOLDER}/search.py.")
    return ids


def _headings(path: Path) -> tuple[str, list[str]]:
    try:
        text = path.read_text(encoding="utf8")
    except (OSError, ValueError):
        return "", []
    text = re.sub(r"^(```|~~~).*?^\1", "", text, flags=re.S | re.M)
    found = re.findall(r"^(#{1,4})\s+(.+?)\s*#*$", text, flags=re.M)
    clean = [(len(marks), re.sub(r"\[([^\]]*)\]\([^)]*\)|[`*_]|[\x00-\x1f\x7f-\x9f]|^[\W\d]+(?=\w)", r"\1", title).strip()) for marks, title in found]
    top = next((title for level, title in clean if level == 1), "")
    rest = [title for level, title in clean if title != top and len(title) > 5 and title.lower() not in PLAIN_HEADINGS]
    return top, rest


def _belongs(source: str, path: Path, root: Path, top: str) -> bool:
    """Whether an ID the search returned names this file, by its path, its name or its title."""
    source, place = source.replace("\\", "/").strip().lower(), path.relative_to(root).as_posix().lower()
    if top and source == top.lower():
        return True
    file = re.split(r"[#?|]|:+(?=[\w ]*$)", source)[0].strip()  # Without the part that says where in the file.
    if file.endswith(path.suffix.lower()):
        return file == place or file.endswith("/" + place) or place.endswith("/" + file) or file == path.name.lower()
    stem = place.removesuffix(path.suffix.lower())
    return len(file) > 3 and (file == stem or stem.endswith("/" + file))


def drafts_from_docs(root: Path, files: list[Path], ask, wanted: int) -> list[dict]:
    """Headings of your own documents as questions. Kept only where the search proves that it reads those files."""
    docs = []
    for path in files:
        parts = {part.lower() for part in path.relative_to(root).parts[:-1]}
        if path.suffix.lower() in (".md", ".mdx", ".markdown") and path.stem.upper() not in NOT_DOCS and not parts & (ASIDE | {".github", ".claude", ".cursor"}):
            top, rest = _headings(path)
            asks = [f"{top}: {title}" if top and len(title.split()) < 4 else title for title in rest] or ([top] if top else [])
            if asks:
                docs.append((path, top, asks))
    often = Counter(title for _, _, asks in docs for title in {ask.rpartition(": ")[2] for ask in asks})
    docs = [(path, top, [ask for ask in asks if often[ask.rpartition(": ")[2]] < 3]) for path, top, asks in docs]
    questions, known, tries = [], set(), 0
    for turn in range(4):
        for path, top, asks in docs:
            if turn >= len(asks) or len(questions) >= wanted or tries >= wanted * 2 or asks[turn] in known:
                continue
            tries += 1
            known.add(asks[turn])
            source = next((source for source in ask(asks[turn]) if _belongs(source, path, root, top)), None)
            if source is not None:
                place = path.relative_to(root).as_posix()
                questions.append({"question": asks[turn], "expected": [source], "draft": True, "from": f"a heading in {place}"})
            elif tries >= 12 and not questions:
                return []
    return questions


def questions_in_data(files: list[Path], root: Path) -> list[tuple[str, str, list[str]]]:
    """Questions that already sit in a JSON or JSON Lines file, such as an evaluation set, with their sources if named."""
    for path in files:
        if path.suffix not in (".json", ".jsonl") or path.stat().st_size > 2_000_000 or path.name.startswith("package") or LOGS.search(
                path.relative_to(root).as_posix()):  # What people really typed is not ours to copy.
            continue
        try:
            rows = ranked._document(path, {})[0]
        except (ValueError, OSError):
            try:
                whole = json.loads(path.read_text(encoding="utf8"))
            except (ValueError, OSError):
                continue
            rows = next(([(0, row) for row in value] for value in whole.values() if isinstance(value, list)), []) if isinstance(whole, dict) else []
        if len(rows) == 1 and isinstance(rows[0][1], dict):
            rows = next(([(0, row) for row in value] for value in rows[0][1].values() if isinstance(value, list)), rows)
        found: dict[str, list[str]] = {}
        for _, row in rows:
            text = (row.get("question") or row.get("query")) if isinstance(row, dict) else None
            if isinstance(text, str) and 5 < len(text) < 300 and text not in found:
                gold = next((row[name] for name in GOLD if row.get(name)), [])
                gold = gold if isinstance(gold, list) else [gold]
                found[" ".join(text.split())] = [str(value) for value in gold] if all(map(_is_id, gold)) else []
        if len(found) >= 3:
            return [(text, path.relative_to(root).as_posix(), gold) for text, gold in found.items()]
    return []


NOTE = ("Drafts by memora-checks init. Nobody has checked them. Read each one: is it something people ask, and is that the "
        "source it should find? Fix or delete it, then remove its \"draft\" line. A draft that loses its source is named "
        "and never fails the check. A checked question does fail it.")


def _write(path: Path, content: str, root: Path) -> bool:
    """Create a file. One that already exists is left as it is."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf8") as file:
            file.write(content)
    except FileExistsError:
        print(f"  kept    {path.relative_to(root).as_posix()} (already there)")
        return False
    print(f"  wrote   {path.relative_to(root).as_posix()}")
    return True


def _rows(module, questions: list[dict], known: dict[str, list[str]] | None = None) -> list[dict]:
    known = known or {}
    return [
        {"id": item["question"], "relevant": item["expected"], "retrieved": known.get(item["question"]) or _ask(module, item["question"]),
         **({"group": "draft"} if item.get("draft") else {})}
        for item in questions
    ]


def _lines(rows: list[dict]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def _questions(folder: Path) -> list[dict]:
    path = folder / "questions.json"
    try:
        items = json.loads(path.read_text(encoding="utf8"))["questions"]
        good = isinstance(items, list) and items and all(
            isinstance(item[name], kind) and item[name] for item in items for name, kind in (("question", str), ("expected", list)))
        if not good:
            raise ValueError
    except FileNotFoundError:
        raise Stop(f"There is no {FOLDER}/questions.json here. Run memora-checks init first, from the same folder.") from None
    except (ValueError, KeyError, TypeError):
        raise Stop(f'{FOLDER}/questions.json needs a list of {{"question": "...", "expected": ["source"]}}.') from None
    return items


# --- The workflow -----------------------------------------------------------------------------------------------------


def _install(root: Path, top: Path) -> tuple[str, str, str]:
    """The step that installs the app, how to run Python in it, and the file it was read from."""
    here = root
    while True:
        up = "" if here == root else os.path.relpath(here, root) + "/"
        if (here / "uv.lock").exists():
            return "pip install uv\nuv sync --frozen --all-extras", f"uv run --with memora-checks=={__version__} ", f"{up}uv.lock"
        if (here / "poetry.lock").exists():
            return f"pip install poetry\npoetry install\npoetry run pip install memora-checks=={__version__}", "poetry run ", f"{up}poetry.lock"
        for name in ("requirements.txt", "requirements/base.txt"):
            if (here / name).exists():
                return f"pip install -r {shlex.quote(up + name)} memora-checks=={__version__}", "", f"{up}{name}"
        if (here / "pyproject.toml").exists() or (here / "setup.py").exists():
            return f"pip install -e {shlex.quote(up or '.')} memora-checks=={__version__}", "", f"{up}pyproject.toml"
        if here == top or here == here.parent:
            return f"pip install memora-checks=={__version__}", "", ""
        here = here.parent


def _secrets(root: Path) -> list[str]:
    """Settings that the code this run loaded reads from the environment, and that are set here."""
    names = set()
    for module in list(sys.modules.values()):
        path = Path(getattr(module, "__file__", None) or "/")
        if path.suffix == ".py" and path.is_relative_to(root) and not SKIP - {FOLDER} & set(path.relative_to(root).parts):
            text = path.read_text(encoding="utf8", errors="ignore")
            names |= set(re.findall(r"""(?:environ(?:\.get)?|getenv)\s*[\[(]\s*["']([A-Z][A-Z0-9_]+)["']""", text))
    return sorted(name for name in names if os.environ.get(name) and not ORDINARY.fullmatch(name))


_reached: set[str] = set()


def _watch() -> None:
    """Note the services on this machine that the search talks to. GitHub will not have them."""
    real = socket.socket.connect

    def connect(self, address):
        if isinstance(address, tuple) and re.match(r"localhost|127\.|::1|0\.0\.0\.0", str(address[0])):
            name = f"port {address[1]} on this machine"
            try:
                real(self, address)
            except BlockingIOError:  # Connecting in the background, as asyncio does.
                _reached.add(name)
                raise
            _reached.add(name)
            return None
        return real(self, address)

    socket.socket.connect = connect  # type: ignore[method-assign]


def _only_here(secrets: list[str]) -> list[str]:
    local = [name for name in secrets if re.search(r"localhost|127\.0\.0\.1|host\.docker|0\.0\.0\.0", os.environ[name])]
    return [f"{name}, which points at this machine" for name in local] or sorted(_reached)


def _main_branch(top: Path) -> str:
    """The branch that changes are merged into, which is not always the one the person is on."""
    far = (_git(top, "symbolic-ref", "--short", "refs/remotes/origin/HEAD") or "").strip().partition("/")[2]
    names = (_git(top, "branch", "--format=%(refname:short)") or "").split()
    return far or next((name for name in ("main", "master") if name in names), "") or (
        _git(top, "symbolic-ref", "--short", "HEAD") or "main").strip()


def workflow(root: Path, top: Path, build: str | None, secrets: list[str]) -> str:
    install, run, source = _install(root, top)
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    folder = root.relative_to(top).as_posix()
    where = "" if folder == "." else f"\n    defaults:\n      run:\n        working-directory: {json.dumps(folder)}"
    env = "".join(f"\n      {name}: ${{{{ secrets.{name} }}}}" for name in secrets)
    env = f"\n    env:  # add each one in Settings, Secrets and variables, Actions{env}" if env else ""
    steps = "\n".join(f"          {line}" for line in install.splitlines())
    if build and run and re.search(r"[&|;<>$`]", build):
        build = f"sh -c {shlex.quote(build)}"
    index = f"\n      - name: Build the index\n        run: |\n          {run}{build}" if build else ""
    return f"""# Written by memora-checks init. It asks your questions on every change and names the ones that lost their source.
name: Retrieval check

on:
  pull_request:
  push:
    branches: [{json.dumps(_main_branch(top))}]

permissions:
  contents: read

jobs:
  retrieval:
    runs-on: ubuntu-latest
    timeout-minutes: 20{where}{env}
    steps:
      - uses: actions/checkout@v6
        with:
          persist-credentials: false
      - uses: actions/setup-python@v6
        with:
          python-version: "{version}"
      - name: Install the app{f" from {source}" if source else ""}
        run: |
{steps}{index}
      - name: Name the questions that lost their source
        run: {run}memora-checks run --github-summary
"""


def _clean_copy(root: Path, top: Path, build: str | None, secrets: list[str]) -> str | None:
    """Run the check where only the files that git keeps exist, as a build machine would. Returns what went wrong."""
    with tempfile.TemporaryDirectory(prefix="memora-") as place:
        for path in _files(top, links=True) + [root / FOLDER / name for name in ("search.py", "questions.json", "baseline.jsonl")]:
            to = Path(place) / path.relative_to(top)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, to, follow_symlinks=False)
        here = Path(place) / root.relative_to(top)
        if build:
            env = {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"}
            done = subprocess.run(build, shell=True, cwd=here, env=env, capture_output=True, text=True, encoding="utf8")
            if done.returncode:
                said = (done.stderr or done.stdout).strip().splitlines()
                return f"{build!r} failed there: {_safe(said[-1]) if said else done.returncode}"
        done = subprocess.run([sys.executable, "-m", "memora_checks", "run"], cwd=here, capture_output=True, text=True,
                              encoding="utf8", env={**os.environ, "MEMORA_STRICT": "1"})
        if done.returncode:
            said = (done.stdout if done.returncode == 1 and done.stdout else done.stderr).strip().splitlines()
            return "\n".join(map(_safe, said[:4])) if said else f"exit code {done.returncode}"
    return None


# --- Commands ---------------------------------------------------------------------------------------------------------


def _line(root: Path, place: str) -> str:
    name, _, number = place.rpartition(":")
    return _safe((root / name).read_text(encoding="utf8").splitlines()[int(number) - 1].strip())[:160]


def _show(root: Path, item: dict) -> None:
    if item["seen"]:
        print(f"Your app builds {item['owner']} here:")
        for place in item["seen"]:
            print(f"  {place}   {_line(root, place)}")


def _calls(root: Path, files: list[Path]) -> list[str]:
    """Places that search through a framework inside other code, to point at when there is no function to call."""
    places = []
    for path in files:
        if path.suffix == ".py" and not NOT_THE_APP & {part.lower() for part in path.relative_to(root).parts[:-1]}:
            for number, line in enumerate(path.read_text(encoding="utf8", errors="ignore").splitlines(), 1):
                if re.search(r"\.(similarity_search\w*|as_retriever|as_query_engine|get_relevant_documents|query_points)\(", line):
                    places.append(f"{path.relative_to(root).as_posix()}:{number}   {_safe(line.strip())[:100]}")
    return places


def _choose(found: list[dict], wanted: str | None, calls: list[str], most: int) -> dict:
    if wanted:
        exact = [item for item in found if wanted in (_label(item), item["name"], _label(item).partition(":")[2], item["where"])]
        if exact:
            return exact[0]
        known = "\n".join(f"  {_label(item)}   {item['where']}" for item in found[:8])
        raise Stop(f"No function that takes a question matches --search {wanted}." + (f" These do:\n{known}" if known else ""))
    good = [item for item in found if item["score"] > 0]
    if not good:
        places = "".join(f"\n  {place}" for place in calls[:4])
        raise Stop("I did not find a function that takes a question and returns results.\n"
                   + (f"Your app searches here, inside other code:{places}\n" if places else "") + "Write one, for example search(question), and run memora-checks init --search module:function.\n"
                   "Nothing was written.")
    print("Functions that look like your search:")
    for number, item in enumerate(good[:5], 1):
        print(f"  {number}. {_label(item)}   {item['where']}")
    print(f"Nothing has been run yet. I will call the one you choose up to {most} times. If it uses a paid model, each call is billed.")
    if not sys.stdin.isatty():
        raise Stop(f"Say which one answers your users: memora-checks init --search {_label(good[0])}")
    answer = input("Which one answers your users? A number, Enter for 1, or n to stop: ").strip() or "1"
    if not answer.isdecimal() or not 1 <= int(answer) <= len(good[:5]):
        raise Stop("Nothing was written.")
    return good[int(answer) - 1]


def _probe(item: dict, root: Path, k: int, asks: list[str]) -> tuple[str, str, str] | None:
    """Call the search with a few questions until one answer shows where the source is."""
    code = adapter(item, root, k, ("found", "hit", ""))
    code = re.sub(r"return list\(dict.*", "return found", code)
    place: dict = {"__file__": str(root / FOLDER / "search.py"), "__name__": "memora_retrieval_check"}
    try:
        exec(compile(code, str(root / FOLDER / "search.py"), "exec"), place)
    except (Exception, SystemExit) as error:
        raise Stop(_failure(f"{_label(item)} could not be loaded", error)) from error
    last = None
    for question in asks:
        try:
            last = place["search"](question)
        except (Exception, SystemExit) as error:
            raise Stop(_failure(f"{_label(item)} failed on {question!r}", error)) from error
        reading = read_ids(last)
        if reading:
            return reading
    if hasattr(last, "__len__") and not len(last):
        raise Stop(f"{_label(item)} found nothing for {len(asks)} questions. Is your index built? Try a question you know "
                   "it answers: memora-checks init --ask \"...\"\nNothing was written.")
    print(f"It returned {_shape(last)}, and I could not tell where the source is.")
    return None


def init(args: argparse.Namespace) -> int:
    root = Path.cwd()
    top = Path((_git(root, "rev-parse", "--show-toplevel") or str(root)).strip())
    folder = root / FOLDER
    files = _files(root)
    asks = list(args.ask or [])
    if args.questions:
        asks += [line.strip() for line in Path(args.questions).read_text(encoding="utf8").splitlines() if line.strip()]
    data = questions_in_data(files, root)
    if not (folder / "search.py").exists():
        item = _choose(find_searches(root, files), args.search, _calls(root, files), 10 + 5 * args.count)
        k = args.k or 5
        if item["needs"] or item["build"]:
            missing = [*item["build"], *item["needs"]]
            _write(folder / "search.py", adapter(item, root, k, None), root)
            print(f"\nOne step is yours: {_label(item)} also needs {', '.join(missing)}.\nOpen {FOLDER}/search.py, replace each "
                  "... with what your app uses, and run memora-checks init again.")
            _show(root, item)
            return 1
        print(f"\nRunning your own code: {_label(item)}, with a few questions.")
        sys.path.insert(0, str(root))
        heads = [title for path in files if path.suffix.lower() in (".md", ".mdx") for title in _headings(path)[1][:1]]
        try:
            reading = _probe(item, root, k, [*asks, *(text for text, _, _ in data[:3]), *heads[:6], "How do I get started?"])
        except Stop as stop:
            if item["owner"] and not item["ready"] and not item["maker"]:
                print(f"  {str(stop).splitlines()[0]}")
                _write(folder / "search.py", adapter(item, root, k, None, fill=True), root)
                print(f"\nOne step is yours: build {item['owner']} the way your app does, with its settings and its documents.\n"
                      f"Open {FOLDER}/search.py, do it where it says ..., and run memora-checks init again.")
                _show(root, item)
                return 1
            raise Stop(f"{stop}\nTo use another function: memora-checks init --search module:function") from None
        _write(folder / "search.py", adapter(item, root, k, reading), root)
        if reading is None:
            print(f"\nOne step is yours: on the last line of {FOLDER}/search.py, say which part of each result names its "
                  "source. Then run memora-checks init again.")
            return 1
        print(f"  each result is named by {reading[2]}")
        if reading[2] in ("id", "_id", "chunk_id", "a number"):
            print("  if a rebuild of your index gives new ids, name the file or the title instead, in search.py")
        if "first words" in reading[2]:
            print("  your search does not say where a passage comes from, so a new chunk size will look like a loss,\n"
                  "  and those first words of your documents are saved in baseline.jsonl")
    elif args.search:
        raise Stop(f"{FOLDER}/search.py is already there, so --search was not used. Delete that file to choose another function.")
    else:
        print(f"Running your own code through {FOLDER}/search.py, which is already there.")
    sys.path.insert(0, str(root))
    _watch()
    module = _load(folder)
    seen: dict[str, list[str]] = {}
    if not (folder / "questions.json").exists():

        def ask(question: str) -> list[str]:
            if question not in seen:
                seen[question] = _ask(module, question)
            return seen[question]

        said = [(question, "you typed it") for question in asks]
        docs = [] if said else drafts_from_docs(root, files, ask, args.count)
        if not said and data:
            found = [{"question": text, "expected": gold, "draft": True, "from": f"{place}, sources included"}
                     for text, place, gold in data[: args.count] if gold]
            # Only when that file and the search name things the same way.
            if len(found) >= 3 and sum(bool(set(ask(row["question"])) & set(row["expected"])) for row in found) * 2 >= len(found):
                docs = found
            elif len(docs) < 3:
                said = [(text, f"a question in {place}") for text, place, _ in data[: args.count]]
        if not said and len(docs) < 3 and sys.stdin.isatty():
            print("\nType a few questions people ask your app, one per line. An empty line ends.")
            while line := input("  > ").strip():
                said.append((line, "you typed it"))
        items = docs if not said else [
            {"question": text, "expected": ask(text)[:1], "draft": True, "from": f"{origin}; the source is what your search finds first today"}
            for text, origin in said if ask(text)
        ]
        silent = [text for text, _ in said if not ask(text)]
        if silent:
            print(f"  left out {len(silent)} questions your search finds nothing for, such as {silent[0]!r}")
        if len(items) < 1:
            raise Stop("I could not draft questions: your documents are not in this repository, or your search does not name "
                       'its files.\nGive a few yourself: memora-checks init --ask "How do refunds work?" --ask "..."')
        _write(folder / "questions.json", json.dumps({"note": NOTE, "questions": items}, ensure_ascii=False, indent=2) + "\n", root)
    questions = _questions(folder)
    if not (folder / "baseline.jsonl").exists():
        first, again = _rows(module, questions, seen), _rows(module, questions)
        moved = [a["id"] for a, b in zip(first, again) if a["retrieved"][: module.K] != b["retrieved"][: module.K]]
        _write(folder / "baseline.jsonl", _lines(first), root)
        named = {name for row in first for name in row["retrieved"]}
        if len(named) == 1 and len(first) > 1:
            print(f"  careful: every answer names the same source, {named.pop()!r}. Name something finer in {FOLDER}/search.py")
            finer = read_ids(_seen[-1], varied=2) if _seen else None
            if finer and finer[2] != read_ids(_seen[-1], varied=0)[2]:
                print(f"    such as: return [{finer[1]} for hit in {finer[0]}]\n"
                      f"    then delete questions.json and baseline.jsonl there and run memora-checks init again")
        part = next((name for name in sorted(named) if re.search(r"\.\w{2,5}(#|::?)\w*\d+$", name)), None)
        if part:
            print(f"  your results carry a chunk number, such as {part}. If a new chunk size should not count as a loss, return only "
                  f"the file name in {FOLDER}/search.py")
        if moved:
            print(f"  careful: {len(moved)} of {len(first)} answers changed between two runs in a row, such as {moved[0]!r}")
    secrets = _secrets(root)
    print("\nTrying it in a clean copy, with only what git keeps, as GitHub will.")
    if args.build:
        print(f"  first, there: {args.build}")
    loose = [name for name in (_git(top, "ls-files", "-o", "--exclude-standard", "-z") or "").split("\0")
             if name and FOLDER not in Path(name).parts and name != WORKFLOW]
    if loose:
        print(f"  this counts {len(loose)} files you have not committed yet, such as {_safe(loose[0])}")
    wrong = _clean_copy(root, top, args.build, secrets)
    if wrong:
        print("  it does not work there yet:\n    " + wrong.replace("\n", "\n    "))
        print("\nYour index is probably not in git. Say which command builds it, and I will write the workflow:\n"
              '  memora-checks init --build "python ingest.py"\n'
              "Until then you can already run memora-checks run on this machine.")
        return 1
    print("  it works there")
    here = _only_here(secrets)
    if here:
        print(f"\nOne thing is missing before I can write the workflow. Your search uses {'; '.join(here)}.\nGitHub cannot reach "
              "it. Point the check at a small hosted copy, or start the service in the workflow.\n"
              "On this machine the check already works: memora-checks run")
        return 1
    if _git(root, "rev-parse", "--show-toplevel") is None:
        print("This folder is not a git repository, so there is no workflow. In your own build, run: memora-checks run")
    else:
        wrote = _write(top / WORKFLOW, workflow(root, top, args.build, secrets), top)
        if not wrote and "memora-checks run" not in (top / WORKFLOW).read_text(encoding="utf8", errors="ignore"):
            print("  that workflow is yours and does not run this check. Add a step to it: memora-checks run")
    drafts = [item for item in questions if item.get("draft")]
    print(f"\n{len(questions)} questions, {len(drafts)} of them drafts that nobody has checked:")
    for item in questions[:5]:
        print(f"  {_safe(item['question'])}  ->  {_safe(item['expected'][0])}")
    print(f"\nNext:\n  1. Read {FOLDER}/questions.json. Fix or delete each draft and remove its \"draft\" line.\n"
          "  2. Commit these files. Every pull request then names the questions that lost their source.\n"
          "  3. When a change is meant: memora-checks run --accept saves the new results.\n"
          f"  {FOLDER}/ holds your questions and the names of your sources. In a public repository anyone can read them.")
    if secrets:
        print(f"  Before that, add these as repository secrets: {', '.join(secrets)}. Pull requests from forks do not get them.")
    return 0


def run(args: argparse.Namespace) -> int:
    folder = Path.cwd() / FOLDER
    sys.path.insert(0, str(Path.cwd()))
    module = _load(folder)
    questions, k = _questions(folder), args.k or getattr(module, "K", 5)
    rows = _rows(module, questions)
    baseline = folder / "baseline.jsonl"
    if args.accept:
        baseline.write_text(_lines(rows), encoding="utf8")
        print(f"Saved what your search finds today for {len(rows)} questions in {FOLDER}/baseline.jsonl")
        return 0
    if not baseline.exists():
        raise Stop(f"There is no {FOLDER}/baseline.jsonl to compare with. Save one: memora-checks run --accept")
    # The questions file decides what is expected and what is a draft, also for the saved run.
    labels = {row["id"]: row for row in rows}
    saved = [json.loads(line) for line in baseline.read_text(encoding="utf8").splitlines() if line.strip()]
    saved = [{**row, **{name: labels[row["id"]].get(name) for name in ("relevant", "group")}} if row["id"] in labels else row for row in saved]
    with tempfile.TemporaryDirectory() as place:
        pair = Path(place) / "before.jsonl", Path(place) / "after.jsonl"
        for path, side in zip(pair, (saved, rows)):
            path.write_text(_lines(side), encoding="utf8")
        before, after, extra = ranked.shared(*([ranked.load(path)] for path in pair))
    result = {**ranked.compare_runs(before, after, k), **extra}
    lost = [case for kind in ("worse", "mixed") for case in result[kind]]
    drafts = [case for case in lost if case["group"] == "draft"]
    report = ranked.text(result)
    if drafts:
        report += f"\n{len(drafts)} of the questions that got worse are drafts nobody has checked: named, not counted as a failure"
    print(report)
    if args.github_summary and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
            summary.write(f"## Questions that lost their source\n\n````text\n{report}\n````\n")
    if os.environ.get("GITHUB_ACTIONS") and lost:
        names = "; ".join(case["id"] for case in lost[:5]).replace("%", "%25").replace("\n", " ")
        print(f"::{'warning' if len(drafts) == len(lost) else 'error'}::Lost their source: {names}")
    strict = os.environ.get("MEMORA_STRICT")
    return int(len(lost) > (0 if strict else args.max_lost + len(drafts)))


def seed(args: argparse.Namespace) -> int:
    from . import seed as picker
    queries = picker.read(args.log, args.field)
    picked = picker.pick(queries, args.count, args.min_asked)
    kept = len(picker.pick(queries, 100_000, args.min_asked))
    print(picker.summary(len(queries), kept, picked), file=sys.stderr)
    if not picked:
        raise Stop(f"Nothing usable in {args.log}. Each row needs a text under one of: {', '.join(picker.ASKED[:4])}, or pass "
                   "--field. A question asked only once is left out unless you pass --min-asked 1.")
    lines = "".join(item["question"] + "\n" for item in picked)
    if args.out:
        Path(args.out).write_text(lines, encoding="utf8")
        print(f"wrote {args.out}. Read it, then: memora-checks init --questions {args.out}", file=sys.stderr)
    else:
        print(lines, end="")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="memora-checks", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("init", help="set up the check in this repository")
    one.add_argument("--search", metavar="MODULE:FUNCTION", help="your own search function, if I pick the wrong one")
    one.add_argument("--ask", action="append", metavar="QUESTION", help="a question people ask your app; repeat it")
    one.add_argument("--questions", metavar="FILE", help="a text file with one question per line")
    one.add_argument("--build", metavar="COMMAND", help="the command that builds your index on a new machine")
    one.add_argument("--k", type=int, help="how many results reach your model (default 5)")
    one.add_argument("--count", type=int, default=12, help="how many questions to draft (default 12)")
    two = commands.add_parser("run", help="ask the questions again and name the ones that lost their source")
    two.add_argument("--accept", action="store_true", help="save the results of now as the ones to compare with")
    two.add_argument("--k", type=int, help="look at this many results instead of K in search.py")
    two.add_argument("--max-lost", type=int, default=0, help="checked questions allowed to lose their source (default 0)")
    two.add_argument("--github-summary", action="store_true", help="also write the report to the job summary")
    three = commands.add_parser("seed", help="pick the questions to check from a log of what people asked")
    three.add_argument("log", help="JSON Lines, a JSON list, CSV with a header, or one question per line")
    three.add_argument("--count", type=int, default=10, help="how many questions to pick (default 10)")
    three.add_argument("--field", help="the key or column that holds the text, if it is not question, query or text")
    three.add_argument("--min-asked", type=int, default=2, help="keep only questions asked this many times (default 2)")
    three.add_argument("--out", help="write one question per line here (default: print them)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)  # type: ignore[union-attr]  What it says comes before what it runs.
    sys.dont_write_bytecode = True
    try:
        return {"init": init, "run": run, "seed": seed}[args.command](args)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.", file=sys.stderr)
        return 2
    except Stop as stop:
        print(stop, file=sys.stderr)
        return 2
    except (ValueError, OSError) as error:
        print(f"Cannot continue: {_safe(error)}", file=sys.stderr)
        return 2
