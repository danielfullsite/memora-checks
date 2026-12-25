# SPDX-License-Identifier: Apache-2.0
"""Run Memora Checks in a terminal or a CI job."""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from pathlib import Path

from . import Report, __version__, check, integrity, ranked
from .measurement import measure

_MAX_BYTES = 64 * 1024 * 1024


class _Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"Supply {option_string} only once.")
        setattr(namespace, self.dest, values)


def _integer(value: str) -> int:
    if not value.isascii() or not value.isdecimal():
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return int(value)


def _reject_constant(_):
    raise ValueError("Nonstandard JSON number.")


def _read(path: Path, label: str):
    try:
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > _MAX_BYTES:
            raise ValueError(f"The {label} must be a regular file up to 64 MiB.")
        with path.open("rb") as stream:
            raw = stream.read(_MAX_BYTES + 1)
    except OSError:
        raise ValueError(f"Cannot read the {label} file.") from None
    if len(raw) > _MAX_BYTES:
        raise ValueError(f"The {label} file exceeds 64 MiB.")
    try:
        return json.loads(raw.decode("utf-8-sig"), parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise ValueError(f"Invalid UTF-8 JSON in the {label} file.") from None


def _summary(r: Report) -> str:
    status = "PASS" if r.passed else "FAIL"
    return (
        f"## Memora Checks · {status}\n\n"
        f"{r.total} cases · {r.wins} improved · {r.losses} regressed · {r.unchanged} unchanged\n\n"
        "| Metric | Baseline | Candidate |\n"
        "| --- | ---: | ---: |\n"
        f"| Accuracy | {r.baseline_accuracy:.2%} | {r.accuracy:.2%} |\n"
        f"| Correct first notes | {r.baseline_hits} | {r.hits} |\n"
        f"| Correct abstentions | {r.baseline_rejected} | {r.rejected} |\n\n"
        f"Change {100 * r.delta:+.2f} pp · maximum regressions {r.max_regressions} "
        f"· minimum accuracy {r.min_accuracy}%\n\n"
    )


def _review_link(r: Report) -> str:
    # Keep the seven integers in the order expected by cloud/src/shareCheck.js.
    fragment = (
        f"{r.total}-{r.baseline_correct}-{r.correct}-{r.wins}-{r.losses}"
        f"-{r.max_regressions}-{r.min_accuracy}"
    )
    return (
        f"[Review counts in Memora](https://memora.services/report#{fragment})"
        " · Editable counts and thresholds only. CLI telemetry is off in 0.1.10.\n\n"
    )


def _check_question_order(baseline, candidate) -> None:
    left = baseline.get("cases") if isinstance(baseline, dict) else baseline
    right = candidate.get("cases") if isinstance(candidate, dict) else candidate
    if not isinstance(left, list) or not isinstance(right, list) or len(left) != len(right):
        return
    for index, (a, b) in enumerate(zip(left, right)):
        if not isinstance(a, dict) or not isinstance(b, dict):
            return
        qa, qb = a.get("question"), b.get("question")
        if not isinstance(qa, str) or not isinstance(qb, str):
            return
        qa, qb = qa.strip(), qb.strip()
        if qa != qb:
            raise ValueError(
                f'Index {index}: baseline question "{qa}" does not match candidate question "{qb}". '
                "Use the same question order in both files."
            )


def _append_summary(report: Report, baseline: Path, candidate: Path) -> None:
    destination = os.environ.get("GITHUB_STEP_SUMMARY")
    if not destination:
        raise ValueError("--github-summary requires GITHUB_STEP_SUMMARY.")
    path = Path(destination)
    try:
        if path.exists() and not path.is_file():
            raise ValueError("GITHUB_STEP_SUMMARY must be a regular file.")
        with path.open("a", encoding="utf-8") as stream:
            output = os.fstat(stream.fileno())
            if any(os.path.samestat(output, src.stat()) for src in (baseline, candidate)):
                raise ValueError("GITHUB_STEP_SUMMARY must be separate from both inputs.")
            stream.write(_summary(report) + _review_link(report))
    except OSError:
        raise ValueError("Cannot append to GITHUB_STEP_SUMMARY.") from None


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("init", "run"):
        from . import start

        return start.main(argv)
    # --k, --demo and --fields belong to the comparison of ranked results, which names each question that broke.
    if any(arg.partition("=")[0] in ("--k", "--demo", "--fields") for arg in argv):
        return ranked.main([arg for arg in argv if arg != "--no-telemetry"], "memora-checks")
    parser = argparse.ArgumentParser(
        description="Compare the first result of two retrieval runs in the same case order.",
        epilog="Ranked results: memora-checks before.jsonl after.jsonl --k 5 names each question that lost "
        "its source. Try it with: memora-checks --demo. Set it up in your own repository: memora-checks init",
        allow_abbrev=False,
    )
    parser.add_argument("--no-telemetry", action="store_true", help="disable CLI metrics (off in 0.1.10). MEMORA_TELEMETRY=0 also works.")
    parser.add_argument("--integrity", action="store_true", help="check one Integrity v1 file")
    parser.add_argument("baseline", type=Path, help="baseline JSON")
    parser.add_argument("candidate", nargs="?", type=Path, help="candidate JSON")
    parser.add_argument(
        "--max-regressions",
        type=_integer,
        action=_Once,
        help="allowed newly incorrect cases (0–100000, default 0)",
    )
    parser.add_argument(
        "--min-accuracy",
        type=_integer,
        action=_Once,
        help="required candidate percentage (0–100, default 0)",
    )
    parser.add_argument("--json", action="store_true", help="print aggregate JSON")
    parser.add_argument(
        "--github-summary",
        action="store_true",
        help="append aggregate Markdown to GITHUB_STEP_SUMMARY",
    )
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if not args.no_telemetry and os.environ.get("MEMORA_TELEMETRY") != "0":
        print("Memora Checks 0.1.10 · CLI telemetry is off. No check data is sent. Opt out: --no-telemetry or MEMORA_TELEMETRY=0. https://memora.services/privacy#check-usage", file=sys.stderr)
    if args.integrity:
        if args.candidate or args.github_summary or args.min_accuracy is not None or args.max_regressions is not None:
            parser.error("Use --integrity with one input file.")
        try:
            data = _read(args.baseline, "integrity")
        except ValueError:
            data = None
        result = integrity(data)
        code = {"PASS":0, "BLOCK":1, "HOLD":2}[result["decision"]]
        print(json.dumps(result))
        if result["rows"]:
            measure(__version__, code, len(result["rows"]), [data, data["cases"]], args.no_telemetry)
        return code
    if args.candidate is None:
        parser.error("Specify a baseline and candidate.")
    try:
        baseline = _read(args.baseline, "baseline")
        candidate = _read(args.candidate, "candidate")
        _check_question_order(baseline, candidate)
        report = check(
            baseline,
            candidate,
            max_regressions=args.max_regressions or 0,
            min_accuracy=args.min_accuracy or 0,
        )
        if args.github_summary:
            _append_summary(report, args.baseline, args.candidate)
    except ValueError as exc:
        hint = " For ranked results in JSON Lines, add --k." if args.baseline.suffix == ".jsonl" else ""
        parser.error(f"{exc}{hint}")
    print(json.dumps(report.to_dict()) if args.json else _summary(report).rstrip())
    code = 0 if report.passed else 1
    measure(__version__, code, report.total, [baseline, candidate], args.no_telemetry)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
