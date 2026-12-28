# Acceptance criteria and UAT record — blank template

**Client / project:** ____________________  
**Release ID / model version / commit:** ____________________  
**Approved metric contract version:** ____________________  
**Snapshot / test environment / roles:** ____________________  
**Reviewer / review date:** ____________________

## Test case register

| Test ID | Contract metric / gate | Business key / context / role | Input and expected result | Tolerance / exact blank rule | Actual result / evidence link | Pass/fail/blocked | Owner |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
| | | | | | | | |

## Release gate register
Populate each applicable control. Specify objective thresholds and acceptance authority before execution.

| Gate | Agreed acceptance threshold | Test evidence location | Result | Reviewer |
|---|---|---|---|---|
| Source access, schema, keys and data completeness | | | | |
| Independent SQL vs model metric reconciliation | | | | |
| Report filters and edge cases | | | | |
| RLS positive and negative access, if in scope | | | | |
| Refresh/folding, migration/rollback, if in scope | | | | |
| Performance and cost ceiling, if in scope | | | | |
| Handover completeness and reproducibility | | | | |

## Exceptions and change control

| Defect ID | Impact/severity | Expected vs actual | Remediation or approved exception | Owner / due date / expiry | Re-test evidence |
|---|---|---|---|---|---|
| | | | | | |

## Decision

**Checks planned:** ____ **Executed:** ____ **Passed:** ____ **Failed:** ____ **Blocked:** ____  
**Unexplained differences / security exposure:** ____________________  
**Recommendation (accept / accept with approved exceptions / reject):** ____________________  
**Business reviewer / date:** ____________________  
**Technical reviewer / date:** ____________________  
**Release authority / date:** ____________________

Record explicitly any required test that did not execute. Block release on unresolved critical defects, unauthorized data exposure or required evidence gaps. Pilot approval does not by itself authorize a production release.
