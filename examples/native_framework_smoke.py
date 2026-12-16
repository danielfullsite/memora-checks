# SPDX-License-Identifier: Apache-2.0
"""Native synthetic compatibility smoke tests, no model API or account."""
import json
import os
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

from paired_framework_exports import (
    compare, from_deepeval_cases, from_promptfoo_jsonl, read_promptfoo_jsonl,
)

LABELS = [
    {"question": "returns", "expected": "returns:v2"},
    {"question": "billing", "expected": "billing:v1"},
    {"question": "unknown", "expected": None},
]
VERSIONS = {
    "baseline": ("returns:v2", "billing:old", None),
    "regression": ("returns:v1", "billing:v1", None),
    "fixed": ("returns:v2", "billing:v1", None),
}


def verify(observations):
    base = observations["baseline"]
    for name, expected in [
        ("regression", (2, 2, 1, 1, False)),
        ("fixed", (2, 3, 1, 0, True)),
    ]:
        report = compare(base, observations[name], min_accuracy=66)
        actual = (report.baseline_correct, report.correct, report.wins, report.losses, report.passed)
        assert actual == expected, (name, actual)
        print(name, json.dumps(report.to_dict(), sort_keys=True))


def promptfoo(binary):
    with tempfile.TemporaryDirectory(prefix="memora-native-") as directory:
        root = Path(directory)
        provider = root / "provider.cjs"
        provider.write_text(
            "const fs = require('node:fs');\n"
            "const lookup = JSON.parse(fs.readFileSync(process.env.MEMORA_FIXTURE, 'utf8'));\n"
            "const question = process.argv[2];\n"
            "if (!Object.hasOwn(lookup, question)) process.exit(2);\n"
            "console.log(JSON.stringify({question, knowledge_id: lookup[question]}));\n",
            encoding="utf-8",
        )
        config = root / "promptfooconfig.json"
        config.write_text(json.dumps({
            "prompts": ["{{question}}"],
            "providers": [f"exec: node {provider}"],
            "tests": [{"vars": {"question": row["question"]}, "assert": [{"type": "is-json"}]}
                      for row in LABELS],
        }), encoding="utf-8")
        # Intentionally pass a minimal environment; no API keys or GitHub token.
        env = {
            "PATH": os.environ["PATH"],
            "HOME": str(root),
            "PROMPTFOO_DISABLE_TELEMETRY": "1",
            "PROMPTFOO_DISABLE_UPDATE": "1",
            "PROMPTFOO_DISABLE_SHARING": "true",
            "PROMPTFOO_DISABLE_REMOTE_GENERATION": "true",
        }
        subprocess.run([binary, "--version"], env=env, check=True)
        result = {}
        for name, values in VERSIONS.items():
            fixture = root / f"{name}.json"
            fixture.write_text(json.dumps(dict(zip((r["question"] for r in LABELS), values))), encoding="utf-8")
            output = root / f"{name}.jsonl"
            env["MEMORA_FIXTURE"] = str(fixture)
            subprocess.run([binary, "eval", "--config", str(config), "--no-cache", "--no-write",
                            "--output", str(output)], cwd=root, env=env, check=True, timeout=120)
            rows = read_promptfoo_jsonl(output)
            assert len(rows) == 3 and all(r.get("success") is True for r in rows)
            result[name] = from_promptfoo_jsonl(LABELS, rows)
        verify(result)
        print("Promptfoo native JSONL: PASS")


def deepeval():
    from deepeval.test_case import LLMTestCase
    from deepeval.test_case.llm_test_case import RetrievedContextData
    result = {}
    for name, values in VERSIONS.items():
        tests = [
            LLMTestCase(input=row["question"], actual_output="synthetic",
                        retrieval_context=[] if value is None else [
                            RetrievedContextData(context="synthetic", source=value)])
            for row, value in zip(LABELS, values)
        ]
        result[name] = from_deepeval_cases(LABELS, tests)
    verify(result)
    print("DeepEval native", version("deepeval"), "PASS (test case objects, no grading model)")


if __name__ == "__main__":
    print("Memora Checks", version("memora-checks"))
    if len(sys.argv) == 3 and sys.argv[1] == "promptfoo":
        promptfoo(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "deepeval":
        deepeval()
    else:
        raise SystemExit("Usage: native_framework_smoke.py promptfoo /path/to/promptfoo | deepeval")
