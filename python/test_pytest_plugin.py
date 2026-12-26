"""The pytest plugin, run through pytest itself in a temporary project. Skipped when pytest is not installed."""
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

try:
    import pytest  # noqa: F401
except ImportError as exc:
    raise unittest.SkipTest("pytest is not installed") from exc

BEFORE = [{"id": "refund?", "relevant": ["returns.md"], "retrieved": ["returns.md", "faq.md"]},
          {"id": "invoice?", "relevant": ["billing.md"], "retrieved": ["faq.md", "home.md"]}]
AFTER = [{"id": "refund?", "relevant": ["returns.md"], "retrieved": ["old.md", "faq.md"]},
         {"id": "invoice?", "relevant": ["billing.md"], "retrieved": ["billing.md", "faq.md"]}]

TESTS = textwrap.dedent('''
    import pytest

    QUESTIONS = {"refund?": ["returns.md"], "invoice?": ["billing.md"]}
    OLD = {"refund?": ["returns.md", "faq.md"], "invoice?": ["faq.md", "home.md"]}
    NEW = {"refund?": ["old.md", "faq.md"], "invoice?": ["billing.md", "faq.md"]}

    def test_files_fail(retrieval_check):
        retrieval_check("before.jsonl", "after.jsonl", k=2)

    def test_files_allowed(retrieval_check):
        result = retrieval_check("before.jsonl", "after.jsonl", k=2, max_lost=1)
        assert [case["id"] for case in result["worse"]] == ["refund?"]

    def test_same_file_passes(retrieval_check):
        assert retrieval_check("before.jsonl", "before.jsonl", k=2)["worse"] == []

    def test_folder_runs_detect_consistent_regression(retrieval_check):
        result = retrieval_check("before-runs", "after-runs", k=2, max_lost=1)
        assert result["runs"] == [2, 2]
        assert [case["id"] for case in result["worse"]] == ["refund?"]

    def test_folder_run_variance_is_unstable(retrieval_check):
        result = retrieval_check("before-runs", "after-variable", k=2)
        assert result["worse"] == []
        assert "refund?" in result["unstable"]

    def test_empty_folder_raises(retrieval_check):
        with pytest.raises(ValueError, match="holds no .jsonl or .json files"):
            retrieval_check("empty", "after.jsonl", k=2)

    def test_callables_fail(retrieval_compare):
        retrieval_compare(OLD.__getitem__, NEW.__getitem__, QUESTIONS, k=2)

    def test_option_k(retrieval_check):
        retrieval_check("before.jsonl", "before.jsonl")
''')


def write(folder: Path) -> None:
    for name, rows in (("before.jsonl", BEFORE), ("after.jsonl", AFTER)):
        (folder / name).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    for directory, runs in (
        ("before-runs", (BEFORE, BEFORE)),
        ("after-runs", (AFTER, AFTER)),
        ("after-variable", (AFTER, BEFORE)),
    ):
        target = folder / directory
        target.mkdir()
        for index, rows in enumerate(runs, 1):
            suffix = ".jsonl" if index == 1 else ".json"
            content = ("".join(json.dumps(r) + "\n" for r in rows)
                       if suffix == ".jsonl" else json.dumps(rows))
            (target / f"run-{index}{suffix}").write_text(content, encoding="utf-8")
    (folder / "empty").mkdir()
    (folder / "test_retrieval.py").write_text(TESTS, encoding="utf-8")


def run(folder: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args],
                          cwd=folder, capture_output=True, text=True)


class PluginTest(unittest.TestCase):
    def test_plugin_fails_passes_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write(folder)
            r = run(folder, "--memora-k", "2")
            self.assertIn("2 failed, 6 passed", r.stdout, r.stdout + r.stderr)
            self.assertIn("1 question(s) got worse (allowed 0)", r.stdout)
            self.assertIn("WORSE refund?: lost returns.md (rank 1 -> not returned)", r.stdout)
            self.assertNotIn("Traceback", r.stdout)

    def test_missing_k_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write(folder)
            r = run(folder, "-k", "test_option_k")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("pass k= or run pytest with --memora-k", r.stdout)

    def test_plugin_is_registered_by_entry_point(self):
        from importlib.metadata import entry_points
        names = {ep.name for ep in entry_points(group="pytest11")}
        self.assertIn("memora_checks", names)


if __name__ == "__main__":
    unittest.main()
