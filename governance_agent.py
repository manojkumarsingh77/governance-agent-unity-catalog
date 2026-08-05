"""
Autonomous Data Governance Agent (Proof-of-Concept)
======================================================
Author: Manoj Kumar (DataHulk)
Status: Personal R&D / Proof-of-Concept — not a client deliverable.

WHAT THIS DEMONSTRATES
-----------------------
An agent that scans a catalog of tables against a governance policy (PII
tagging, access-control coverage, ownership, retention) and produces a
prioritized remediation report — the kind of continuous compliance check
that's normally a manual quarterly audit in Unity Catalog / Purview shops.

The agent doesn't change anything automatically here (governance actions
carry compliance risk, so this POC intentionally stops at
"detect + recommend", not "detect + auto-fix" — that's a deliberate scope
boundary, not a limitation of the pattern).
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class TableMetadata:
    name: str
    columns: list[str]
    owner: str | None
    has_row_access_policy: bool
    retention_days: int | None
    tags: list[str] = field(default_factory=list)


@dataclass
class Finding:
    table: str
    rule: str
    severity: Severity
    detail: str
    recommendation: str


# ---------------------------------------------------------------------------
# Policy rules — each is a small, testable, independently auditable check.
# In production these map 1:1 to your org's actual data governance policy
# document, which is exactly why this pattern works well for compliance:
# every finding traces back to a named, reviewable rule.
# ---------------------------------------------------------------------------

PII_COLUMN_PATTERNS = re.compile(
    r"(email|ssn|ssn_no|phone|dob|date_of_birth|address|passport|credit_card|customer_name)",
    re.IGNORECASE,
)


class GovernanceAgent:
    def __init__(self, policy_max_retention_days: int = 730):
        self.policy_max_retention_days = policy_max_retention_days

    def audit_table(self, table: TableMetadata) -> list[Finding]:
        findings = []
        findings += self._check_pii_tagging(table)
        findings += self._check_ownership(table)
        findings += self._check_access_control(table)
        findings += self._check_retention(table)
        return findings

    def _check_pii_tagging(self, table: TableMetadata) -> list[Finding]:
        findings = []
        pii_columns = [c for c in table.columns if PII_COLUMN_PATTERNS.search(c)]
        if pii_columns and "pii" not in [t.lower() for t in table.tags]:
            findings.append(Finding(
                table=table.name,
                rule="PII_TAGGING",
                severity=Severity.CRITICAL,
                detail=f"Columns {pii_columns} look like PII but table isn't tagged 'pii'",
                recommendation="Apply 'pii' tag and enable column masking policy for these columns",
            ))
        return findings

    def _check_ownership(self, table: TableMetadata) -> list[Finding]:
        if not table.owner:
            return [Finding(
                table=table.name,
                rule="OWNERSHIP",
                severity=Severity.HIGH,
                detail="Table has no registered owner",
                recommendation="Assign a data owner in Unity Catalog before next audit cycle",
            )]
        return []

    def _check_access_control(self, table: TableMetadata) -> list[Finding]:
        pii_columns = [c for c in table.columns if PII_COLUMN_PATTERNS.search(c)]
        if pii_columns and not table.has_row_access_policy:
            return [Finding(
                table=table.name,
                rule="ACCESS_CONTROL",
                severity=Severity.CRITICAL,
                detail="Table contains PII-like columns but has no row/column access policy",
                recommendation="Implement a Unity Catalog access policy scoped to the 'analyst' role or narrower",
            )]
        return []

    def _check_retention(self, table: TableMetadata) -> list[Finding]:
        if table.retention_days is None:
            return [Finding(
                table=table.name,
                rule="RETENTION",
                severity=Severity.MEDIUM,
                detail="No retention policy configured",
                recommendation=f"Set a retention policy (org default: {self.policy_max_retention_days} days)",
            )]
        if table.retention_days > self.policy_max_retention_days:
            return [Finding(
                table=table.name,
                rule="RETENTION",
                severity=Severity.LOW,
                detail=f"Retention of {table.retention_days} days exceeds policy max of {self.policy_max_retention_days}",
                recommendation="Review with compliance whether extended retention is justified",
            )]
        return []


def print_report(findings: list[Finding]) -> None:
    severity_order = {Severity.CRITICAL: 0, Severity.HIGH: 1, Severity.MEDIUM: 2, Severity.LOW: 3}
    findings_sorted = sorted(findings, key=lambda f: severity_order[f.severity])

    print(f"\n=== Governance Audit Report: {len(findings_sorted)} findings ===\n")
    for f in findings_sorted:
        icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "⚪"}[f.severity.value]
        print(f"{icon} [{f.severity.value.upper()}] {f.table} — {f.rule}")
        print(f"    Detail: {f.detail}")
        print(f"    Recommendation: {f.recommendation}\n")


if __name__ == "__main__":
    tables = [
        TableMetadata(
            name="silver.customer_profile",
            columns=["customer_id", "customer_name", "email", "region", "tier"],
            owner="data-eng-team",
            has_row_access_policy=False,
            retention_days=None,
        ),
        TableMetadata(
            name="gold.regional_revenue_summary",
            columns=["region", "revenue_usd", "txn_count", "report_date"],
            owner="finance-analytics",
            has_row_access_policy=True,
            retention_days=365,
        ),
        TableMetadata(
            name="bronze.raw_pos_events",
            columns=["event_id", "payload_json", "ingested_at"],
            owner=None,
            has_row_access_policy=False,
            retention_days=3650,
        ),
    ]

    agent = GovernanceAgent(policy_max_retention_days=730)
    all_findings = []
    for table in tables:
        all_findings.extend(agent.audit_table(table))

    print_report(all_findings)
