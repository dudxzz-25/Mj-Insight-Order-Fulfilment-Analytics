# Metric contract — blank template

**Client / engagement:** ____________________  
**Business process / report:** ____________________  
**Contract version / date / status:** ____________________  
**Business owner / technical owner / approver:** ____________________  
**Data classification / authorized environment:** ____________________  
**Source snapshot / cutoff / timezone / reporting currency:** ____________________

## Metric inventory
Repeat one record per agreed measure. The business owner approves definitions before build.

| Field | To complete |
|---|---|
| Metric ID and display name | |
| Decision or business question | |
| Business definition and intended unit | |
| Grain / business key / aggregation method | |
| Source system, tables, columns, joins and authoritative event | |
| Numerator / denominator / zero and blank behavior | |
| Include / exclude status, cancellations, returns, invalid rows | |
| Date role, closed period and time zone / cutoff | |
| Currency conversion / precision / display rounding | |
| Dimension, slicer and RLS behavior | |
| Targets / comparability grain, partial periods | |
| SQL reference / DAX implementation and version | |
| Positive, negative and boundary cases | |
| Expected results and numerical tolerance | |
| Data completeness or known limitations | |
| Metric owner and sign-off date | |

## Source-to-model mapping

| Source field | Model field | Type / grain | Transformation / null rule | Owner | Verified evidence |
|---|---|---|---|---|---|
| | | | | | |

## Contract approval

| Role | Name | Decision | Date | Notes / outstanding questions |
|---|---|---|---|---|
| Business metric owner | | | | |
| Technical owner | | | | |
| Security/data owner, if applicable | | | | |

Any changed definition, grain, source, scope or acceptance tolerance requires written change control and updated tests.
