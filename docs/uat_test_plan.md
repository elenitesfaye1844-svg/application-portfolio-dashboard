# UAT Test Plan: Application Portfolio Dashboard

## Purpose

Confirm that a portfolio manager can use the dashboard to see the shape of the
application portfolio and find the applications that need follow-up.

## Scope

**In scope:** headline figures, charts, filters, completeness scores, the data
gaps view and CSV download.

**Out of scope:** performance and load testing, security testing, mobile
layouts, dark theme, and browsers other than Chromium.

## Test environment and data

- Python 3.12, dashboard running locally, Chromium at 1500 x 1150
- `data/processed/` as produced by `scripts/clean_inventory.py` with the default
  reporting date of 2026-12-01
- All data is synthetic

Expected numbers below apply to this data only. Each test starts from a freshly
loaded page with no filters.

## How tests are run

- **Scripted:** `tests/run_uat.py` operates the dashboard in a browser and
  compares what it finds with the expected result.
- **Visual:** a person or reviewer inspects the screen. These check
  readability, which a script cannot judge reliably.

## Entry and exit criteria

- **Entry:** the cleaning script runs without errors and the dashboard starts.
- **Exit:** every test case has passed, and no High or Medium defect is open.

## Scenarios

| ID | Scenario |
|----|----------|
| S1 | As a manager, I want a trustworthy overview of the portfolio |
| S2 | As a manager, I want to see how applications are distributed |
| S3 | As an analyst, I want to narrow the list to the applications I care about |
| S4 | As an analyst, I want to find incomplete records |
| S5 | As an analyst, I want to know which applications need follow-up and why |

## Test cases

| ID | Scenario | Type | Steps | Expected result |
|----|----------|------|-------|-----------------|
| TC-01 | S1 | Scripted | Open the dashboard. | Title and synthetic data notice are shown. No errors. |
| TC-02 | S1 | Scripted | Read the four headline figures. | 60 of 60 applications; 95.2% average completeness; 49 needing follow-up; 8 missing an owner. |
| TC-03 | S1 | Scripted | Download the inventory and check the names. | 60 rows, with no duplicate names when case and spacing are ignored. |
| TC-04 | S2 | Scripted | Open "View as table" under Lifecycle status. | Planned 7, In Development 3, Production 41, Phasing Out 4, Retired 5. |
| TC-05 | S2 | Scripted | Open "View as table" under Hosting. | On-Premises 18, Cloud 14, SaaS 22, Hybrid 4, Not recorded 2. |
| TC-06 | S2 | Scripted | Open "View as table" under Data classification. | Public 5, Internal 22, Confidential 22, Strictly Confidential 4, Not recorded 7. |
| TC-07 | S2 | Scripted | Point at the Production bar. | A tooltip shows Production and 41. |
| TC-08 | S3 | Scripted | Set Lifecycle status to Production. | 41 of 60. Every downloaded row is Production. |
| TC-09 | S3 | Scripted | Also set Support status to Unsupported. | 9 of 60. Every row matches both filters. |
| TC-10 | S3 | Scripted | Set Hosting to Cloud and Hybrid. | 18 of 60 (either value matches). |
| TC-11 | S3 | Scripted | Set Data classification to Not recorded. | 7 of 60. |
| TC-12 | S3 | Scripted | Search for `PAYCALC`. | 1 of 60. Search ignores case. |
| TC-13 | S3 | Scripted | Search for `(`. | A "no applications match" message. No error. |
| TC-14 | S3 | Scripted | Search for `payroll`, then clear the search. | 1 of 60, then 60 of 60. |
| TC-15 | S3 | Scripted | Tick "Only apps needing follow-up". | 49 of 60. |
| TC-16 | S3 | Scripted | Set the completeness maximum to 80. | 3 of 60. |
| TC-17 | S3 | Scripted | Set Owner to Not recorded. | 8 of 60, and "Missing an owner" shows 8. |
| TC-18 | S4 | Scripted | Download the inventory. Recalculate each score. | Each score is the percentage of 10 fields with a value. VisitorLog is first at 70%. |
| TC-19 | S5 | Scripted | Open Data gaps and download the follow-up list. | 49 applications, each with at least one reason. High priority is listed first. |
| TC-20 | S5 | Scripted | Filter to Production, then download the follow-up list. | Only Production applications are listed. |
| TC-21 | S5 | Visual | Open Data gaps at 1500 px wide. Read why VisitorLog needs follow-up. | All reasons can be read without extra clicks. |
| TC-22 | S4 | Visual | Look at the completeness bars. | The colour does not suggest that every score is an error or warning. |
| TC-23 | S2 | Visual | Look at the three charts. | Labels and values are easy to read, with no overlaps or cut-off text. |
