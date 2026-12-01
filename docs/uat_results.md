# UAT Execution Record

Test cases are defined in [uat_test_plan.md](uat_test_plan.md). Defects are in
[defect_log.md](defect_log.md).

- **Date:** 2026-12-01
- **Environment:** Windows 11, Python 3.12, Streamlit 1.67.0, pandas 3.1.2,
  Chromium 159, 1500 x 1150
- **Method:** scripted cases run with `tests/run_uat.py`; visual cases reviewed
  from screenshots
- **Business user sign-off:** not yet carried out

## Test cycles

| Cycle | Build | Scripted | Visual | Notes |
|-------|-------|----------|--------|-------|
| 1a | First build | 18 pass, 2 fail | Not run | Both failures were faults in the test script (see below). |
| 1b | First build, corrected script | 20 pass | 1 pass, 2 fail | DEF-001 and DEF-002 raised. |
| 2 | Fixed build | 20 pass | 3 pass | Full rerun after the fixes. |

## Results

| Case | Cycle 1b | Cycle 2 | Actual result in cycle 2 |
|------|----------|---------|--------------------------|
| TC-01 | Pass | Pass | Title and notice shown, no errors |
| TC-02 | Pass | Pass | 60 of 60, 95.2%, 49, 8 |
| TC-03 | Pass | Pass | 60 rows, 60 unique names |
| TC-04 | Pass | Pass | Planned 7, In Development 3, Production 41, Phasing Out 4, Retired 5 |
| TC-05 | Pass | Pass | On-Premises 18, Cloud 14, SaaS 22, Hybrid 4, Not recorded 2 |
| TC-06 | Pass | Pass | Public 5, Internal 22, Confidential 22, Strictly Confidential 4, Not recorded 7 |
| TC-07 | Pass | Pass | Tooltip shows Production, 41 |
| TC-08 | Pass | Pass | 41 of 60, all Production |
| TC-09 | Pass | Pass | 9 of 60, all match both filters |
| TC-10 | Pass | Pass | 18 of 60 |
| TC-11 | Pass | Pass | 7 of 60 |
| TC-12 | Pass | Pass | 1 of 60 |
| TC-13 | Pass | Pass | No-match message shown, no errors |
| TC-14 | Pass | Pass | 1 of 60, then 60 of 60 |
| TC-15 | Pass | Pass | 49 of 60 |
| TC-16 | Pass | Pass | 3 of 60 |
| TC-17 | Pass | Pass | 8 of 60; missing an owner 8 |
| TC-18 | Pass | Pass | All 60 scores correct; VisitorLog first at 70% |
| TC-19 | Pass | Pass | 49 rows, all with reasons, High first |
| TC-20 | Pass | Pass | 35 rows, all Production |
| TC-21 | **Fail** | Pass | Reasons wrap onto new lines and can be read in full |
| TC-22 | **Fail** | Pass | Completeness bars are blue |
| TC-23 | Pass | Pass | No overlaps or cut-off chart text; labels are small but readable |

## Test script faults found in cycle 1a

These were errors in the test script, not in the dashboard, so they are not in
the defect log. The dashboard was not changed between cycles 1a and 1b.

| Case | Symptom | Cause and correction |
|------|---------|----------------------|
| TC-16 | The slider value could not be read. | The script read the wrong attribute. It now reads the input's value. |
| TC-17 | The "Not recorded" owner option was not found. | Long dropdowns only draw visible options. The script now types to find the option, as a user can. |

## Outcome

The exit criteria are met for the scripted and visual cases: all 23 pass on the
fixed build and no defect is open. Acceptance by a business user is still
needed before this could count as full user acceptance.
