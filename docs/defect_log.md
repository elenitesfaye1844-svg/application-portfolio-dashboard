# Defect Log

**Severity:** High means wrong data or a blocked task. Medium means a key task
is hard to complete. Low means a cosmetic or clarity problem.

| ID | Test case | Severity | Summary | Status |
|----|-----------|----------|---------|--------|
| DEF-001 | TC-21 | Medium | Follow-up reasons are cut off in the Data gaps view | Closed |
| DEF-002 | TC-22 | Low | Completeness bars are red, even for complete records | Closed |

## DEF-001: Follow-up reasons are cut off

- **Found:** 2026-12-01, first build
- **Steps:** Open the dashboard at 1500 px wide and select the Data gaps tab.
- **Expected:** The reasons for each application can be read without extra clicks.
- **Actual:** Long reasons are clipped at the column edge. VisitorLog's text
  stops part way through its third reason.
- **Impact:** A user cannot see why an application needs follow-up, which is the
  main purpose of the view.
- **Cause:** The interactive grid (`st.dataframe`) showed each value on one line.
- **Fix:** The view now uses `st.table`, which wraps text, inside a scrolling
  container.
- **Trade-off:** This view can no longer be sorted by clicking a column. It is
  already ordered by priority, and the CSV download can be sorted elsewhere.
- **Retest:** 2026-12-01, passed. All scripted cases were rerun and passed.

## DEF-002: Completeness bars are red

- **Found:** 2026-12-01, first build
- **Steps:** Open the dashboard and view the Inventory and completeness tab.
- **Expected:** The bar colour does not suggest that every score is a problem.
- **Actual:** All bars are red, including 90% and 100% scores.
- **Impact:** Users could think that complete records have errors.
- **Cause:** The progress column used the theme's default accent colour, red.
- **Fix:** The progress column colour is now set to blue.
- **Retest:** 2026-12-01, passed. All scripted cases were rerun and passed.
