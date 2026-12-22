# Cutover decision record | template
Scope, legacy report/model version, replacement version, source snapshot position, business date and timezone, data owner, technical owner, approved change window and incident channel: complete before cutover.

| Gate | Evidence | Owner | Decision |
|---|---|---|---|
| Business definitions / mappings | Signed metric and field contracts | Business owner | Pending |
| Keys, grain, amounts, time and ratios | Per-key exports and independent parity results | Data lead | Pending |
| Semantic model / security | Both Desktop/service exports, roles and visual checks | BI owner | Pending |
| Refresh and performance | Refresh durations, partition checks and comparison workload | Platform owner | Pending |
| Recovery | Known-good version/binding, access, tested recovery runbook | Operations owner | Pending |
| Go/no-go | Signed approval and change window | Release owner | Pending |

The executed local migration rehearsal passes 4,708 checks and six integration tests; it does not sign these client-specific gates.

**Go** only if all required gates pass and every variance is explained and approved. **No-go** on any unexplained KPI discrepancy, missing/duplicate key, RLS exposure, unavailable refresh, or failed rollback rehearsal. Document approved exception with owner, scope, expiry and mitigation.

During the window: freeze agreed source snapshot, record old bindings/refresh settings, deploy reviewed change, refresh, re-run smoke tests and access checks, monitor. If an agreed trigger trips, stop the rollout, revert version/binding to known-good state, restore scheduled refresh with owner approval, validate restored state and notify stakeholders. Upstream schema/data changes require their own recovery plan. Capture actual restoration time and evidence. Do not treat this template as executed approval.
