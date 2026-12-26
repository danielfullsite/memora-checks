# SPDX-License-Identifier: Apache-2.0
"""pytest plugin: fail a test when a question lost its source between two retrieval runs.

Registered automatically when memora-checks is installed (entry point ``pytest11``). Two fixtures:

    def test_reindex(retrieval_check):
        retrieval_check("before.jsonl", "after.jsonl", k=5)          # files in the ranked format

    def test_new_model(retrieval_compare):
        retrieval_compare(old_search, new_search, QUESTIONS, k=5)    # two callables, run here

Options: ``--memora-k`` (default for k) and ``--memora-max-lost`` (questions allowed to get worse,
default 0). A failure message is the same text the ``memora-checks`` command prints.
"""

from __future__ import annotations

import tempfile
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

import pytest

from .ranked import _files, compare, compare_runs, load, record, text


def pytest_addoption(parser):
    group = parser.getgroup("memora", "retrieval regression checks")
    group.addoption("--memora-k", type=int, default=None, help="results that reach your model (default for k)")
    group.addoption("--memora-max-lost", type=int, default=0, help="questions allowed to get worse (default 0)")


def _settings(request, k, max_lost):
    k = request.config.getoption("--memora-k") if k is None else k
    max_lost = request.config.getoption("--memora-max-lost") if max_lost is None else max_lost
    if k is None:
        raise pytest.UsageError("pass k= or run pytest with --memora-k")
    if k < 1 or max_lost < 0:
        raise pytest.UsageError("k must be at least 1 and max_lost at least 0")
    return k, max_lost


def _judge(result: dict, max_lost: int) -> dict:
    report = text(result)
    print(report)
    worse = len(result["worse"]) + len(result["mixed"])
    if worse > max_lost:
        pytest.fail(f"{worse} question(s) got worse (allowed {max_lost})\n{report}", pytrace=False)
    return result


@pytest.fixture
def retrieval_check(request):
    """Compare ranked-result files or folders of runs and fail when retrieval gets worse."""

    def run(before: str | Path, after: str | Path, *, k: int | None = None, max_lost: int | None = None,
            fields: Mapping[str, str] | None = None) -> dict:
        k, max_lost = _settings(request, k, max_lost)
        old_runs = [load(path, fields) for path in _files(before)]
        new_runs = [load(path, fields) for path in _files(after)]
        return _judge(compare_runs(old_runs, new_runs, k), max_lost)

    return run


@pytest.fixture
def retrieval_compare(request, tmp_path):
    """Ask two retrievers the same questions here, then compare them. Each callable takes a question and
    returns its ranked source IDs. ``questions`` is {question: [expected source, ...]} or just the questions."""

    def run(before: Callable[[str], Iterable[str]], after: Callable[[str], Iterable[str]],
            questions: Mapping[str, Iterable[str]] | Iterable[str], *, k: int | None = None,
            max_lost: int | None = None) -> dict:
        k, max_lost = _settings(request, k, max_lost)
        paths = [tmp_path / name for name in ("before.jsonl", "after.jsonl")]
        for retrieve, path in zip((before, after), paths):
            record(path, questions, retrieve)
        return _judge(compare(load(paths[0]), load(paths[1]), k), max_lost)

    return run
