"""Offline dry-run validator for proposed BSA SQL migrations (Phase 3.1 hardened).

Strictly read-only / dry-run: never opens database connections or executes SQL/DDL.
Enforces conservative statement-level allowlist validation and fails closed on
parse errors, unsafe DDL, unexpected SQL, or missing idempotency/provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BASE_SQL_PATH = REPO_ROOT / "backend" / "sql" / "bsa_corpus_proposed.sql"
PHASE3_SQL_PATH = REPO_ROOT / "backend" / "sql" / "bsa_corpus_proposed_phase3.sql"
EXPECTED_BASE_SQL_SHA256 = "580cdb43800a8f450841056e41d43ef5c6131bb3d1f1c3b051e30032c434d5c4"

_FORBIDDEN_KEYWORDS_RE = re.compile(
    r"\b(?:DROP|TRUNCATE|DELETE|UPDATE|INSERT|MERGE|GRANT|REVOKE|CREATE|COPY|EXECUTE|CALL|REPLACE|VACUUM|REINDEX|CLUSTER)\b",
    re.IGNORECASE,
)

_FORBIDDEN_CHECK_KEYWORDS_RE = re.compile(
    r"\b(?:PERFORM|SELECT|RAISE|DO|BEGIN|END|IF|THEN|ELSE|ELSIF|LOOP|WHILE|FOR|RETURN|EXIT|CONTINUE|EXECUTE|DECLARE)\b",
    re.IGNORECASE,
)

_ADD_COLUMN_STMT_RE = re.compile(
    r"^ALTER\s+TABLE\s+statutory_corpus_chunks\s+ADD\s+COLUMN\s+IF\s+NOT\s+EXISTS\s+.+$",
    re.IGNORECASE | re.DOTALL,
)

_IDEMPOTENT_CONSTRAINT_DO_RE = re.compile(
    r"^DO\s+\$\$\s+BEGIN\s+IF\s+NOT\s+EXISTS\s*\(\s*"
    r"SELECT\s+1\s+FROM\s+pg_constraint\s+"
    r"WHERE\s+conname\s*=\s*'([a-zA-Z0-9_]+)'\s+"
    r"AND\s+conrelid\s*=\s*'statutory_corpus_chunks'::regclass\s*"
    r"\)\s+THEN\s+"
    r"ALTER\s+TABLE\s+statutory_corpus_chunks\s+"
    r"ADD\s+CONSTRAINT\s+([a-zA-Z0-9_]+)\s+CHECK\s*\((.+)\)\s*;\s*"
    r"END\s+IF\s*;\s*END\s+\$\$$",
    re.IGNORECASE | re.DOTALL,
)

_REQUIRED_CONSTRAINTS = (
    "chk_stat_verification_status_phase3",
    "chk_stat_reviewer_sign_off_provenance",
    "chk_stat_source_doc_hash_hex64",
    "chk_stat_provenance_anchors",
)


class SQLParseError(ValueError):
    """Raised when SQL cannot be conservatively parsed without ambiguity."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().lower()


def _strip_single_quoted_literals(sql_fragment: str) -> str:
    out: list[str] = []
    i = 0
    n = len(sql_fragment)
    while i < n:
        if sql_fragment[i] == "'":
            out.append("''")
            i += 1
            while i < n:
                if sql_fragment[i] == "'":
                    if i + 1 < n and sql_fragment[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
        else:
            out.append(sql_fragment[i])
            i += 1
    return "".join(out)


def strip_comments_and_split_statements(sql: str) -> list[str]:
    """Strip SQL comments safely and split top-level statements by ';' (fail-closed)."""
    statements: list[str] = []
    buf: list[str] = []
    i = 0
    n = len(sql)
    in_single_quote = False
    in_dollar_quote = False

    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""

        if in_single_quote:
            buf.append(ch)
            if ch == "'":
                if nxt == "'":
                    buf.append(nxt)
                    i += 2
                    continue
                in_single_quote = False
            i += 1
            continue

        if in_dollar_quote:
            if ch == "$" and nxt == "$":
                buf.append("$$")
                in_dollar_quote = False
                i += 2
                continue
            buf.append(ch)
            i += 1
            continue

        # Outside quotes: handle comments
        if ch == "-" and nxt == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            buf.append(" ")
            continue

        if ch == "/" and nxt == "*":
            i += 2
            closed = False
            while i < n - 1:
                if sql[i] == "*" and sql[i + 1] == "/":
                    i += 2
                    closed = True
                    break
                i += 1
            if not closed:
                raise SQLParseError("Unclosed block comment /* ... */")
            buf.append(" ")
            continue

        if ch == "'":
            in_single_quote = True
            buf.append(ch)
            i += 1
            continue

        if ch == "$" and nxt == "$":
            in_dollar_quote = True
            buf.append("$$")
            i += 2
            continue

        if ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += 1
            continue

        buf.append(ch)
        i += 1

    if in_single_quote:
        raise SQLParseError("Unclosed single-quoted string literal")
    if in_dollar_quote:
        raise SQLParseError("Unclosed $$ dollar-quoted block")

    trailing = "".join(buf).strip()
    if trailing:
        raise SQLParseError("Trailing SQL statement missing terminating semicolon ';'")

    return statements


def _validate_check_expression(check_expr: str) -> str | None:
    """Validate that a CHECK (...) body is a single balanced expression without breakout statements."""
    depth = 1
    i = 0
    n = len(check_expr)
    while i < n:
        ch = check_expr[i]
        if ch == "'":
            i += 1
            closed = False
            while i < n:
                if check_expr[i] == "'":
                    if i + 1 < n and check_expr[i + 1] == "'":
                        i += 2
                        continue
                    closed = True
                    i += 1
                    break
                i += 1
            if not closed:
                return "Unclosed string literal inside CHECK expression"
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth <= 0:
                return "CHECK expression closed prematurely (possible statement breakout)"
        i += 1

    if depth != 1:
        return "Unbalanced parentheses inside CHECK expression"

    unquoted = _strip_single_quoted_literals(check_expr)
    if ";" in unquoted:
        return "CHECK expression must not contain statement separator ';'"
    bad_kw = _FORBIDDEN_CHECK_KEYWORDS_RE.findall(unquoted)
    if bad_kw:
        return f"CHECK expression contains forbidden PL/pgSQL keyword(s): {sorted(set(k.upper() for k in bad_kw))}"
    return None


def _validate_phase3_statements(statements: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Validate every statement against the strict Phase 3 allowlist.

    Returns (add_column_stmts, constraint_names, errors).
    """
    add_col_stmts: list[str] = []
    constraint_names: list[str] = []
    errors: list[str] = []

    if not statements:
        errors.append("Phase 3 SQL migration contains no executable statements.")
        return add_col_stmts, constraint_names, errors

    for idx, stmt in enumerate(statements, start=1):
        unquoted = _strip_single_quoted_literals(stmt)
        forbidden = _FORBIDDEN_KEYWORDS_RE.findall(unquoted)
        if forbidden:
            errors.append(f"Statement {idx} contains forbidden SQL keyword(s): {sorted(set(f.upper() for f in forbidden))}")
            continue

        if _ADD_COLUMN_STMT_RE.match(stmt):
            # Reject disallowed ALTER actions inside ADD COLUMN statement
            if re.search(r"\b(?:ALTER\s+COLUMN|DROP\s+COLUMN|RENAME)\b", unquoted, re.IGNORECASE):
                errors.append(f"Statement {idx} contains disallowed ALTER action.")
                continue
            add_col_stmts.append(stmt)
            continue

        do_match = _IDEMPOTENT_CONSTRAINT_DO_RE.match(stmt)
        if do_match:
            con_check_name, con_add_name, check_expr = do_match.group(1), do_match.group(2), do_match.group(3)
            if con_check_name != con_add_name:
                errors.append(
                    f"Statement {idx} mismatched pg_constraint check ({con_check_name!r}) vs ADD CONSTRAINT ({con_add_name!r})."
                )
                continue
            check_err = _validate_check_expression(check_expr)
            if check_err is not None:
                errors.append(f"Statement {idx} ({con_add_name}): {check_err}")
                continue
            constraint_names.append(con_add_name)
            continue

        errors.append(f"Statement {idx} is not in the permitted Phase 3 migration allowlist.")

    return add_col_stmts, constraint_names, errors


def validate_bsa_migrations(
    *,
    base_sql_path: Path = BASE_SQL_PATH,
    phase3_sql_path: Path = PHASE3_SQL_PATH,
) -> dict[str, Any]:
    """Validate base + Phase 3 additive SQL files offline without DB connections."""
    checks: list[dict[str, str]] = []

    if not base_sql_path.is_file():
        checks.append({"name": "base_sql_exists", "status": "FAIL", "detail": f"Missing {base_sql_path}"})
        return {"deployment_status": "NOT_DEPLOYED", "overall_status": "FAIL", "checks": checks}

    if not phase3_sql_path.is_file():
        checks.append({"name": "phase3_sql_exists", "status": "FAIL", "detail": f"Missing {phase3_sql_path}"})
        return {"deployment_status": "NOT_DEPLOYED", "overall_status": "FAIL", "checks": checks}

    base_hash = _sha256(base_sql_path)
    checks.append(
        {
            "name": "base_sql_protected_sha256",
            "status": "PASS" if base_hash == EXPECTED_BASE_SQL_SHA256 else "FAIL",
            "detail": f"sha256={base_hash}",
        }
    )

    base_sql = base_sql_path.read_text(encoding="utf-8")
    p3_sql = phase3_sql_path.read_text(encoding="utf-8")

    try:
        statements = strip_comments_and_split_statements(p3_sql)
    except SQLParseError as exc:
        checks.append({"name": "sql_parse_safety", "status": "FAIL", "detail": str(exc)})
        return {"deployment_status": "NOT_DEPLOYED", "overall_status": "FAIL", "checks": checks}

    add_col_stmts, constraint_names, allowlist_errors = _validate_phase3_statements(statements)
    checks.append(
        {
            "name": "statement_allowlist_and_safety",
            "status": "PASS" if not allowlist_errors else "FAIL",
            "detail": (
                f"Validated {len(statements)} allowlisted statement(s)"
                if not allowlist_errors
                else "; ".join(allowlist_errors)
            ),
        }
    )

    # Schema compatibility against base table
    has_base_table = "CREATE TABLE IF NOT EXISTS statutory_corpus_chunks" in base_sql
    refs_compatible = all(
        col in base_sql
        for col in ("verification_status", "source_hash", "source_url", "source_authority", "document_id")
    )
    checks.append(
        {
            "name": "schema_compatibility",
            "status": "PASS" if (has_base_table and refs_compatible and len(add_col_stmts) == 1) else "FAIL",
            "detail": "Targets statutory_corpus_chunks with single additive ADD COLUMN statement",
        }
    )

    # Duplicate constraint check
    dup_names = [c for c in set(constraint_names) if constraint_names.count(c) > 1]
    checks.append(
        {
            "name": "duplicate_constraint_check",
            "status": "PASS" if not dup_names else "FAIL",
            "detail": "No duplicate constraint names" if not dup_names else f"Duplicates: {dup_names}",
        }
    )

    # Required constraint & semantic checks (using parsed statements, not comments)
    joined_parsed = "\n".join(statements)
    has_verif_chk = (
        "chk_stat_verification_status_phase3" in constraint_names
        and "human_verified" in joined_parsed
        and "pending_review" in joined_parsed
    )
    has_bool_signoff = (
        "reviewer_sign_off BOOLEAN NOT NULL DEFAULT FALSE" in joined_parsed
        and "chk_stat_reviewer_sign_off_provenance" in constraint_names
    )
    has_hex64_hash = (
        "chk_stat_source_doc_hash_hex64" in constraint_names
        and "^[0-9a-fA-F]{64}$" in joined_parsed
    )
    has_provenance = (
        "chk_stat_provenance_anchors" in constraint_names
        and "reviewer_identity" in joined_parsed
        and "review_timestamp" in joined_parsed
    )
    has_all_idempotent = all(req in constraint_names for req in _REQUIRED_CONSTRAINTS)

    checks.append({"name": "constraint_verification_status", "status": "PASS" if has_verif_chk else "FAIL", "detail": "Explicit status allowlist check"})
    checks.append({"name": "constraint_reviewer_sign_off_boolean", "status": "PASS" if has_bool_signoff else "FAIL", "detail": "Boolean reviewer_sign_off + provenance check"})
    checks.append({"name": "constraint_source_doc_hash_hex64", "status": "PASS" if has_hex64_hash else "FAIL", "detail": "64-hex SHA-256 regex check"})
    checks.append({"name": "constraint_provenance_anchors", "status": "PASS" if has_provenance else "FAIL", "detail": "Source URL, authority, page anchors, reviewer provenance"})
    checks.append({"name": "idempotent_constraint_guards", "status": "PASS" if has_all_idempotent else "FAIL", "detail": "All 4 constraints guarded by pg_constraint IF NOT EXISTS"})

    # Deployment state marker
    not_deployed = "DEPLOYMENT_STATUS: NOT_DEPLOYED" in p3_sql and "NOT EXECUTED ON LIVE SUPABASE" in base_sql
    checks.append(
        {
            "name": "deployment_state_guard",
            "status": "PASS" if not_deployed else "FAIL",
            "detail": "DEPLOYMENT_STATUS: NOT_DEPLOYED",
        }
    )

    checks.append(
        {
            "name": "live_database_execution",
            "status": "NOT_VERIFIED",
            "detail": "Dry-run mode only; no database connection or DDL execution performed",
        }
    )

    overall = "FAIL" if any(c["status"] == "FAIL" for c in checks) else "PASS"
    return {
        "deployment_status": "NOT_DEPLOYED",
        "overall_status": overall,
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dry-run validator for proposed BSA SQL migrations")
    parser.add_argument("--dry-run", action="store_true", default=True, help="Validate SQL files without DB access")
    args = parser.parse_args(argv)
    _ = args.dry_run
    report = validate_bsa_migrations()
    print(f"DEPLOYMENT_STATUS: {report['deployment_status']}")
    print(f"OVERALL_STATUS: {report['overall_status']}")
    for c in report["checks"]:
        print(f"- [{c['status']}] {c['name']}: {c['detail']}")
    return 0 if report["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
