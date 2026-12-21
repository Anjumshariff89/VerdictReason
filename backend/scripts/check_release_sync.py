"""Automated release synchronization & protected-file integrity verifier."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

BASELINE_SHA256: dict[str, str] = {
    "backend/data/raw/bsa/a2023-47.pdf": "554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5",
    "backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl": "81400ba0eb929700b8d85a0397ecb3f39926c5a53b9dcbbc384291a9744cd0a9",
    "backend/src/statutory_resolver/data/mappings.v1.json": "1fb13e4c24c047c81c51d2fa62cacf7b201127de7679916fe33aba1c3b5146d9",
    "backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json": "8f7db018c99e71e2fbb116ae53479fc042c7e74e85ed975458c21f8b4e14715f",
    "backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json": "4e9b58c853839731fd210d9637a0780e70e762d36b3fac152cc037505e756df3",
    "backend/sql/bsa_corpus_proposed.sql": "580cdb43800a8f450841056e41d43ef5c6131bb3d1f1c3b051e30032c434d5c4",
}

_PASSED_RE = re.compile(r"\b(\d+)\s+passed\b", re.IGNORECASE)
_FRACTION_TEST_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\s+(?:backend\s+)?(?:pytest\s+)?tests?\b", re.IGNORECASE)


def find_repo_root(start: Path | None = None) -> Path:
    """Locate repository root reliably regardless of current working directory."""
    if start is not None:
        return start.resolve()
    return Path(__file__).resolve().parents[2]


def parse_junitxml(junit_path: Path) -> dict[str, int]:
    """Parse pytest JUnit XML into total, passed, failed, skipped counts."""
    tree = ET.parse(junit_path)
    root = tree.getroot()
    suites = root.findall(".//testsuite") if root.tag != "testsuite" else [root]
    total = sum(int(s.attrib.get("tests", 0)) for s in suites)
    failures = sum(int(s.attrib.get("failures", 0)) for s in suites)
    errors = sum(int(s.attrib.get("errors", 0)) for s in suites)
    skipped = sum(int(s.attrib.get("skipped", 0)) for s in suites)
    failed = failures + errors
    passed = max(0, total - failed - skipped)
    return {"total": total, "passed": passed, "failed": failed, "skipped": skipped}


def parse_counts_file(counts_path: Path) -> dict[str, int]:
    data = json.loads(counts_path.read_text(encoding="utf-8"))
    return {
        "total": int(data["total"]),
        "passed": int(data["passed"]),
        "failed": int(data.get("failed", 0)),
        "skipped": int(data.get("skipped", 0)),
    }


def run_pytest_counts(repo_root: Path) -> dict[str, int]:
    """Execute pytest only when explicitly requested via --run-pytest."""
    tmp_xml = repo_root / "backend" / ".pytest_cache" / "release_sync_junit.xml"
    tmp_xml.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", "-q", f"--junitxml={tmp_xml}"]
    proc = subprocess.run(cmd, cwd=str(repo_root / "backend"), capture_output=True, text=True)
    counts = parse_junitxml(tmp_xml)
    if proc.returncode != 0 and counts["failed"] == 0:
        counts["failed"] = 1
    return counts


def verify_protected_hashes(repo_root: Path) -> list[str]:
    """Return list of integrity error strings for missing or modified protected files."""
    errors: list[str] = []
    for rel_path, expected in sorted(BASELINE_SHA256.items()):
        target = repo_root / rel_path
        if not target.is_file():
            errors.append(f"MISSING_PROTECTED_FILE: {rel_path}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != expected:
            errors.append(
                f"SHA256_MISMATCH: {rel_path} expected={expected} actual={actual}"
            )
    return errors


def check_documented_counts(repo_root: Path, counts: dict[str, int]) -> list[str]:
    """Compare documented current test counts in README & completion report against actuals."""
    errors: list[str] = []
    docs_to_check = [
        repo_root / "README.md",
        repo_root / "docs" / "VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md",
    ]
    actual_passed = counts["passed"]
    actual_total = counts["total"]

    for doc in docs_to_check:
        if not doc.is_file():
            errors.append(f"MISSING_DOCUMENT: {doc.relative_to(repo_root).as_posix()}")
            continue
        rel = doc.relative_to(repo_root).as_posix()
        for lineno, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), start=1):
            lowered = line.lower()
            if "historical" in lowered or "baseline" in lowered:
                continue
            for m in _PASSED_RE.finditer(line):
                doc_passed = int(m.group(1))
                if doc_passed != actual_passed:
                    errors.append(
                        f"STALE_TEST_COUNT: {rel}:{lineno} reports '{m.group(0)}' (actual passed={actual_passed})"
                    )
            for m in _FRACTION_TEST_RE.finditer(line):
                doc_num, doc_den = int(m.group(1)), int(m.group(2))
                if doc_num != actual_passed or doc_den != actual_total:
                    errors.append(
                        f"STALE_TEST_COUNT: {rel}:{lineno} reports '{m.group(0)}' (actual={actual_passed}/{actual_total})"
                    )
    return errors


def run_check(
    *,
    repo_root: Path,
    junitxml: Path | None = None,
    counts_file: Path | None = None,
    run_pytest: bool = False,
) -> tuple[int, list[str]]:
    errors: list[str] = []
    errors.extend(verify_protected_hashes(repo_root))

    counts: dict[str, int] | None = None
    if junitxml is not None:
        counts = parse_junitxml(junitxml)
    elif counts_file is not None:
        counts = parse_counts_file(counts_file)
    elif run_pytest:
        counts = run_pytest_counts(repo_root)
    else:
        errors.append("MISSING_PYTEST_INPUT: pass --junitxml, --counts-file, or --run-pytest")

    if counts is not None:
        if counts["failed"] > 0:
            errors.append(f"PYTEST_FAILURES_PRESENT: failed={counts['failed']}")
        errors.extend(check_documented_counts(repo_root, counts))

    return (0 if not errors else 1), errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify release sync and protected BSA hashes.")
    parser.add_argument("--repo-root", type=Path, default=None)
    parser.add_argument("--junitxml", type=Path, default=None)
    parser.add_argument("--counts-file", type=Path, default=None)
    parser.add_argument("--run-pytest", action="store_true")
    args = parser.parse_args(argv)

    root = find_repo_root(args.repo_root)
    code, errors = run_check(
        repo_root=root,
        junitxml=args.junitxml,
        counts_file=args.counts_file,
        run_pytest=args.run_pytest,
    )
    if code == 0:
        print("RELEASE_SYNC_OK: all 6 protected hashes and documented test counts match.")
    else:
        for err in errors:
            print(err)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
