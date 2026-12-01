"""Application Portfolio Dashboard (all data is synthetic)."""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent / "data" / "processed"
MISSING = "Not recorded"
BAR_COLOUR = "#2a78d6"

# Dimension -> (label, category order used in filters and charts)
DIMENSIONS = {
    "lifecycle_status": ("Lifecycle status", [
        "Planned", "In Development", "Production", "Phasing Out", "Retired"]),
    "hosting": ("Hosting", ["On-Premises", "Cloud", "SaaS", "Hybrid"]),
    "data_classification": ("Data classification", [
        "Public", "Internal", "Confidential", "Strictly Confidential"]),
    "support_status": ("Support status", [
        "Supported", "Limited Support", "Unsupported"]),
}
CHART_DIMENSIONS = ["lifecycle_status", "hosting", "data_classification"]


@st.cache_data
def load_csv(path, modified):
    """Read a CSV. `modified` makes the cache refresh when the file changes."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def load_data():
    paths = [DATA_DIR / "application_inventory_clean.csv",
             DATA_DIR / "data_gaps_report.csv"]
    if not all(path.exists() for path in paths):
        st.error("Cleaned data not found. Run: python scripts/clean_inventory.py")
        st.stop()
    apps, gaps = (load_csv(path, path.stat().st_mtime) for path in paths)
    apps["completeness_score"] = apps["completeness_score"].astype(int)
    gaps["completeness_score"] = gaps["completeness_score"].astype(int)
    gaps["issue_count"] = gaps["issue_count"].astype(int)
    for column in apps.columns:
        if column != "completeness_score":
            apps[column] = apps[column].replace("", MISSING)
    gaps = gaps.replace({"owner": {"": MISSING}, "lifecycle_status": {"": MISSING}})
    return apps, gaps


def options_for(apps, column, order):
    """Categories present in the data: known order, then others, then missing."""
    present = set(apps[column])
    ordered = [value for value in order if value in present]
    ordered += sorted(present - set(order) - {MISSING})
    return ordered + ([MISSING] if MISSING in present else [])


def sidebar_filters(apps, gaps):
    """Draw the filters and return the matching applications."""
    st.sidebar.header("Filters")
    st.sidebar.caption("An empty filter includes everything.")
    keep = pd.Series(True, index=apps.index)

    search = st.sidebar.text_input("Search name or purpose", key="search").strip()
    if search:
        text = apps["name"] + " " + apps["purpose"]
        keep &= text.str.contains(search, case=False, regex=False)

    for column, (label, order) in DIMENSIONS.items():
        chosen = st.sidebar.multiselect(
            label, options_for(apps, column, order), key=column)
        if chosen:
            keep &= apps[column].isin(chosen)

    owners = st.sidebar.multiselect(
        "Owner", options_for(apps, "owner", []), key="owner")
    if owners:
        keep &= apps["owner"].isin(owners)

    low, high = st.sidebar.slider(
        "Completeness score (%)", 0, 100, (0, 100), step=10, key="completeness")
    keep &= apps["completeness_score"].between(low, high)

    if st.sidebar.checkbox("Only apps needing follow-up", key="follow_up"):
        keep &= apps["name"].isin(gaps["name"])

    return apps[keep]


def count_by(apps, column, order):
    counts = apps[column].value_counts()
    categories = options_for(apps, column, order)
    return pd.DataFrame({
        "Category": categories,
        "Applications": [int(counts[c]) for c in categories],
    })


def bar_chart(counts, label):
    base = alt.Chart(counts).encode(
        y=alt.Y("Category:N", sort=list(counts["Category"]), title=None,
                axis=alt.Axis(labelLimit=180, ticks=False, domain=False)),
        x=alt.X("Applications:Q", title=None, axis=None,
                scale=alt.Scale(domain=[0, counts["Applications"].max() * 1.15])),
        tooltip=[alt.Tooltip("Category:N", title=label),
                 alt.Tooltip("Applications:Q")],
    )
    bars = base.mark_bar(color=BAR_COLOUR, cornerRadiusEnd=4, size=20)
    values = base.mark_text(align="left", dx=6, color="gray").encode(
        text="Applications:Q")
    return (bars + values).properties(height=alt.Step(34))


def score_column(label="Completeness"):
    return st.column_config.ProgressColumn(
        label, min_value=0, max_value=100, format="%d%%", color="blue")


def show_charts(apps):
    for area, column in zip(st.columns(len(CHART_DIMENSIONS)), CHART_DIMENSIONS):
        label, order = DIMENSIONS[column]
        counts = count_by(apps, column, order)
        with area:
            st.subheader(label)
            st.altair_chart(bar_chart(counts, label), width="stretch")
            with st.expander("View as table"):
                st.dataframe(counts, hide_index=True, width="stretch")


def show_inventory(apps):
    st.caption("Completeness is the percentage of the 10 inventory fields "
               "that have a value. Lowest scores are listed first.")
    columns = ["name", "completeness_score", "owner", "lifecycle_status",
               "hosting", "data_classification", "support_status", "technology",
               "purpose", "integrations", "last_review_date"]
    table = apps.sort_values(["completeness_score", "name"])[columns]
    config = {c: c.replace("_", " ").capitalize() for c in columns}
    config["completeness_score"] = score_column()
    st.dataframe(table, hide_index=True, width="stretch", column_config=config)
    st.download_button("Download filtered inventory (CSV)",
                       table.to_csv(index=False), "filtered_inventory.csv",
                       "text/csv")


def show_gaps(apps, gaps):
    shown = gaps[gaps["name"].isin(apps["name"])]
    if shown.empty:
        st.success("No follow-up is needed for these applications.")
        return
    st.caption("High: a live app with no owner, no data classification, or no "
               "support. Medium: other gaps. Low: only the review is overdue.")
    columns = ["name", "priority", "follow_up_reasons", "owner",
               "lifecycle_status", "completeness_score", "issue_count"]
    labels = {c: c.replace("_", " ").capitalize() for c in columns}
    labels["completeness_score"] = "Completeness (%)"
    labels["follow_up_reasons"] = "Follow-up reasons"
    # st.table wraps long text, so every follow-up reason can be read in full.
    with st.container(height=600):
        st.table(shown[columns].rename(columns=labels), hide_index=True)
    st.download_button("Download follow-up list (CSV)",
                       shown[columns].to_csv(index=False), "follow_up.csv",
                       "text/csv")


def main():
    st.set_page_config(page_title="Application Portfolio Dashboard", layout="wide")
    st.title("Application Portfolio Dashboard")
    st.info("All applications, people and data shown here are synthetic.")

    apps, gaps = load_data()
    selected = sidebar_filters(apps, gaps)

    if selected.empty:
        st.warning("No applications match these filters. "
                   "Remove a filter to see results.")
        return

    follow_up = selected["name"].isin(gaps["name"]).sum()
    tiles = st.columns(4)
    tiles[0].metric("Applications", f"{len(selected)} of {len(apps)}", border=True)
    tiles[1].metric("Average completeness",
                    f"{selected['completeness_score'].mean():.1f}%", border=True)
    tiles[2].metric("Needing follow-up", int(follow_up), border=True)
    tiles[3].metric("Missing an owner",
                    int((selected["owner"] == MISSING).sum()), border=True)

    show_charts(selected)

    inventory_tab, gaps_tab = st.tabs(["Inventory and completeness", "Data gaps"])
    with inventory_tab:
        show_inventory(selected)
    with gaps_tab:
        show_gaps(selected, gaps)


if __name__ == "__main__":
    main()
