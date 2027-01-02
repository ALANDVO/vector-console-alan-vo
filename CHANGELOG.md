# Changelog

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.3.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.2.0 — eval JSON output for CI/CD

- Added `--json-only` and `-o/--output` CLI options to benchmark runner for machine-readable JSON output
- JSON output includes all metrics: pass rates, scores, category breakdown, baseline comparison, timestamp
- Enables CI/CD integration, automated reporting, and historical benchmark tracking

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.1.0 — linter PaaS detection fix

- Fixed linter SVG PaaS-in-subnet detection: regex matched only "subnet" in zone IDs but zone IDs use "snet" abbreviation, causing zero matches.
- Extended linter to check all PAAS_SERVICES (azure_sql, key_vault, storage_account, cosmos_db, event_hub), not just azure_sql and key_vault.
- Added machine-verifiable data-azure-zone-tier attribute to rendered node elements for robust tier lookup.
- Added per-category baseline pass rate and average score to benchmark output.
- Fixed README benchmark table to reflect actual measured values (baseline 0.0%, not fabricated 20.0%).

## 1.0.0 — work-in-progress checkpoint

- Initial release of Vector Console: editorial diagram design and AI coding agent evaluation.
- Implemented deterministic editorial vector engine supporting cloud architecture containment, dataviz, and neural pipeline grammars.
- Added static linting suite enforcing honest-data rules, no-shadow styling, and machine-verifiable attributes.
- Implemented reproducible AI/ML diagram evaluation benchmark suite.
- Integrated Keycloak OIDC authentication architecture with local demo mode and opt-in multi-provider LLM adapters.

---

Alan Vo · [alanvo.net](https://alanvo.net) · [X: @alanvoasi](https://x.com/alanvoasi)
