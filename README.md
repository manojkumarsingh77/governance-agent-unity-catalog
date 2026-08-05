# 🛡️ Autonomous Data Governance Agent

**Status:** Personal R&D / Proof-of-Concept
**Author:** Manoj Kumar ([DataHulk](https://www.datahulk.in))

An agent that continuously audits a data catalog against governance policy (PII tagging, access control, ownership, retention) and produces a severity-ranked remediation report — replacing the manual quarterly spreadsheet audit.

## Why I built this

Governance audits in most Unity Catalog / Purview environments are quarterly, manual, and always behind reality — new tables get created weekly, policy drifts silently. This POC explores continuous, automated policy-conformance checking, with **every finding traced back to a named, reviewable rule** — a requirement in regulated environments where "the AI flagged it" isn't an acceptable audit trail on its own.

## Deliberate scope boundary: detect + recommend, not auto-fix

Unlike the self-healing ETL agent in this portfolio, this agent **does not take autonomous action.** Governance changes (masking policies, access grants) carry compliance and legal risk, so this agent's job ends at producing a prioritized, evidence-backed report for a human to action. Knowing which agentic tasks deserve full autonomy vs. recommend-only is itself part of the architecture decision — not every agent should have the same amount of authority.

## Architecture

```
Catalog metadata (per table)
        │
        ▼
┌─────────────────────────┐
│    GovernanceAgent         │
│  ┌───────────────────┐  │
│  │ PII tagging check   │  │
│  │ Ownership check      │  │
│  │ Access control check │  │
│  │ Retention check       │  │
│  └───────────────────┘  │
└───────────┬─────────────┘
            ▼
  Severity-ranked findings report
```

## What's real vs. simulated in this POC

| Component | Status |
|---|---|
| Rule engine, severity ranking, findings report | ✅ Real, runnable |
| PII column detection | ✅ Real (regex-based) — production version would also use Unity Catalog's built-in classification tags as an additional signal |
| Table metadata | 🔶 Sample data here — swap for a live `information_schema` / Unity Catalog REST API query |

## Run it

```bash
python governance_agent.py
```

Sample run flags 5 real findings across 3 sample tables — including a table with unmasked PII columns and no access policy (correctly ranked CRITICAL).

## Roadmap toward production

- [ ] Live Unity Catalog metadata ingestion
- [ ] Slack/Jira integration to auto-file remediation tickets (still human-approved, not auto-executed)
- [ ] Scheduled runs (daily/weekly) with drift tracking — "3 new PII findings since last week"
- [ ] Configurable policy rules loaded from a YAML file matching your org's actual governance doc

---
*This is a personal proof-of-concept exploring agentic patterns for continuous data governance — not a client case study. Open to discussing how this applies to your compliance requirements: [manojkumar@datahulk.in](mailto:manojkumar@datahulk.in)*
