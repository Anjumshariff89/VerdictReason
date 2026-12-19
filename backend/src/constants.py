"""Canonical notice constants shared across statutory_resolver and auditor_gate."""

from __future__ import annotations

TRANSITION_NOTICE = (
    "The Bharatiya Nyaya Sanhita (BNS) and Bharatiya Nagarik Suraksha Sanhita (BNSS) "
    "came into force on 1 July 2024. The applicable law depends on the date of the "
    "offence or proceeding and transitional provisions; historical offences and pending "
    "proceedings do not automatically shift to the new laws."
)

RESEARCH_AID_NOTICE = (
    "This output is a research aid based solely on the retrieved cases "
    "and does not constitute legal advice."
)

# Centralized runtime & retry budgets (lean 512 MB hosting)
MAX_INITIAL_SUBQUERIES = 3
MAX_RETRIEVAL_RETRIES = 1
MAX_TOTAL_RETRIEVAL_CALLS = MAX_INITIAL_SUBQUERIES + MAX_RETRIEVAL_RETRIES  # 4
LLM_TIMEOUT_SECONDS = 15
DB_QUERY_TIMEOUT_SECONDS = 5
REQUEST_TIMEOUT_SECONDS = 25
RETRY_WALL_CLOCK_BUDGET_SECONDS = 8.0
