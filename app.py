from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

#==========================
# CONFIGURE THE DASHBOARD
#===========================

st.set_page_config(
    page_title="Medi-Cal Pending Work Dashboard",
    page_icon="📊",
    layout="wide",
)

#====================================
# CREATE THE WORKBOOK PATH
#================================

PROJECT_FOLDER = Path(__file__).resolve().parent
DATA_FOLDER = PROJECT_FOLDER / "data"
WORKBOOK_PATH = DATA_FOLDER / "Synthetic_Pending_MC_Application_Report.xlsx"

#DEFINE WORKSHEET NAMES

EXPECTED_SHEETS = [
    "Pending MC Apps",
    "Pending MC Adds",
    "Pending MC Rescinds",
]

#CREATE THE DATA-LOADING FUNCTION

@st.cache_data(show_spinner="Loading synthetic Medi-Cal data...")
def load_workbook(workbook_path: str) -> dict[str, pd.DataFrame]:
    return pd.read_excel(
        workbook_path,
        sheet_name=None,
    )

# VERIFY THE WORKBOOK EXISTS

if not WORKBOOK_PATH.exists():
    st.error(
        "The synthetic workbook could not be found. "
        f"Expected location: {WORKBOOK_PATH}"
    )
    st.stop()

#LOAD THE WORK BOOK

try:
    workbook = load_workbook(str(WORKBOOK_PATH))
except Exception as error:
    st.error(f"The workbook could not be loaded: {error}")
    st.stop()

# VERIFY WORKSHEET NAMES

missing_sheets = [
    sheet_name
    for sheet_name in EXPECTED_SHEETS
    if sheet_name not in workbook
]

if missing_sheets:
    st.error(
        "The workbook is missing these required worksheets: "
        + ", ".join(missing_sheets)
    )
    st.stop()

# CREATE SEPERATE DATA FRAMES

apps = workbook["Pending MC Apps"].copy()
adds = workbook["Pending MC Adds"].copy()
rescinds = workbook["Pending MC Rescinds"].copy()

# CREATE FUNCTION TO CLEAN IDENTIFIERS

def clean_identifier(series: pd.Series) -> pd.Series:
    return (
        series.astype("string")
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
    )

# CLEAN THE WORKER & QLIK IDS

for dataframe in [apps, adds, rescinds]:
    dataframe["Worker ID"] = clean_identifier(
        dataframe["Worker ID"]
    )
    dataframe["Qlik ID"] = clean_identifier(
        dataframe["Qlik ID"]
    )

# CONVERT THE DATE COLUMNS

    application_date_columns = [
        "Application Date",
        "Date Pended",
    ]
    add_date_columns = [
        "Application Date",
        "Date Person Pended",
    ]

    rescind_date_columns = [
        "Application Date",
        "Rescind Date",
    ]

    for column in application_date_columns:
        apps[column] = pd.to_datetime(
            apps[column],
            errors="coerce",
        )
    
    for column in add_date_columns:
        adds[column] = pd.to_datetime(
            adds[column],
            errors="coerce",
        )

    for column in rescind_date_columns:
        rescinds[column] = pd.to_datetime(
            rescinds[column],
            errors="coerce",
        )

# CREATE ONE COMMON AGING FIELD

    apps["Age Days"] = pd.to_numeric(
        apps["Days Elapsed From Application Date"],
        errors="coerce",
    )

    adds["Age Days"] = pd.to_numeric(
        adds['Days Elapsed From Date Pended'],
        errors="coerce",
    )

    rescinds["Age Days"] = pd.to_numeric(
        rescinds["Days Elapsed From Rescind Date"],
        errors="coerce",
    )
        
apps["Work Type"] = "Pending Applications"
apps["Anchor Date"] = apps["Application Date"]

adds["Work Type"] = "Pending Adds"
adds["Anchor Date"] = adds["Date Person Pended"]

rescinds["Work Type"] = "Pending Rescinds"
rescinds["Anchor Date"] = rescinds["Rescind Date"]

# DEFINE AGING CATEGORIES

RISK_ORDER = [
    "On Track (0-30)",
    "Due Soon (31-44)",
    "Day 45",
    "Past 45 Days (46-89)",
    "90+ Day Review",
    "Unknown",
]

def classify_age(age_days) -> str:
    if pd.isna(age_days):
        return "unknown"

    if age_days <= 30:
        return "On Track (0-30)"
    
    if age_days <= 44:
        return "Due Soon"
    
    if age_days == 45:
        return "Day 45"
    
    if age_days <= 89:
        return "Past 45 Days 46-89"
    
    return "90+ Day Review"

# APPLY THE CATEGORIES

for dataframe in [apps, adds, rescinds]:
    dataframe ["Risk Tier"] = dataframe["Age Days"].apply(
        classify_age
    )

# COMBINE THE WORKSHEETS

common_columns = [
    "Work Type",
    "Worker ID",
    "Qlik ID",
    "Anchor Date",
    "Age Days",
    "Risk Tier",
]

combined = pd.concat(
    [
        apps[common_columns],
        adds[common_columns],
        rescinds[common_columns],
    ],
    ignore_index=True
)

# ADD THE DASHBOARD HEADINGS

st.title("Medi-Cal Pending Work Dashboard")

st.caption(
    "Interactive analysis of synthetic pending Medi-Cal "
    "applications, adds, and rescinds."
)

st.info(
    "This dashboard uses pending inventory aging as an "
    "operational risk indicator. It does not represent an "
    "official completed-application compliance rate"
)

# CREATE THE FIRST SIDEBAR FILTER

st.sidebar.header("Dashboard Filters")

work_type_options = combined["Work Type"].unique().tolist()

selected_work_types = st.sidebar.multiselect(
    "Work type",
    options=work_type_options,
    default=work_type_options,
)

# APPLY FILTER

if not selected_work_types:
    st.warning("Select at least one work type.")
    st.stop()

filtered_data = combined[
    combined["Work Type"].isin(selected_work_types)
    ].copy()

# CALCULATE LEADERSHIP METRICS

total_open = len(filtered_data)

due_soon = filtered_data["Age Days"].between(
    31,
    44,
    inclusive="both",
).sum()

past_45 = (
    filtered_data["Age Days"] > 45
).sum()

review_90_plus = (
    filtered_data["Age Days"] >= 90
).sum()

median_age = filtered_data["Age Days"].median()

if pd.isna(median_age):
    median_age_display = "N/A"
else:
    median_age_display = f"{median_age:,.0f} days"

metric_columns = st.columns(5)

#=============================
# DISPLAY THE FIVE KPI CARDS
#==============================

# these appear at the top of the dashboard

with metric_columns[0]:
    st.metric(
        label="Open Inventory",
        value=f"{total_open:,}",
    )

with metric_columns[1]:
    st.metric(
        label="Due Soon 31-44 Days",
        value=f"{due_soon:,}"
    )

with metric_columns[2]:
    st.metric(
        label="Past 45 Days",
        value=f"{past_45:,}"
    )

with metric_columns[3]:
    st.metric(
        label="90+ Day Review",
        value=f"{review_90_plus:,}"
    )

with metric_columns[4]:
    st.metric(
        label="Median Inventor Age",
        value=median_age_display,
    )

#===============================
# CREATE THE WORK TYPE SUMMARY
#===============================

#groups the records by work type and counts the number in each group

work_type_summary = (
    filtered_data.groupby(
        "Work Type",
        as_index=False,
    )
    .size()
    .rename(columns={"size": "Open Records"})
)

#============================
# CREATE THE AGING SUMMARY
#=============================

# The reindex() step forces the aging categories to appear in the intended logical order rather than alphabetical

risk_summary = (
    filtered_data["Risk Tier"]
    .value_counts()
    .reindex(RISK_ORDER, fill_value=0)
    .rename_axis("Risk Tier")
    .reset_index(name="Open Records")
)

#=========================
# CREATE 2 DASHBOARD COLUMNS & THE WORK TYPE CHART
#=========================

# Each chart will occupy half the dashboard with an interactive bar chart and the aging chart

chart_column_1, chart_column_2 = st.columns(2)

with chart_column_1:
    st.subheader("Open Inventory by Work Type")

    work_type_chart = px.bar(
        work_type_summary,
        x="Work Type",
        y="Open Records",
        text_auto=True
    )

    work_type_chart.update_layout(
        xaxis_title=None,
        yaxis_title="Open Records",
        showlegend=False
    )

    st.plotly_chart(
        work_type_chart,
        use_container_width=True,
    )

#==========================
# CREATE THE AGING CHART
#===========================

# Shows combined inventory across aging categories

with chart_column_2:
    st.subheader("Combined Aging Profile")

    aging_chart = px.bar(
        risk_summary,
        x="Risk Tier",
        y="Open Records",
        text_auto=True,
        category_orders={
            "Risk Tier": RISK_ORDER,
        },
    )

    aging_chart.update_layout(
        xaxis_title=None,
        yaxis_title="Open Records",
        showlegend=False
    )
    
    aging_chart.update_xaxes(
        tickangle=-30,
    )

    st.plotly_chart(
        aging_chart,
        use_container_width=True,
    )

#=================================
# CREATE THE OLDSET RECORD TABLE
#=================================

st.subheader("Oldest Pending Records")

oldest_records = (
    filtered_data.sort_values(
        "Age Days",
        ascending=False,
    )
    .head(25)
    .copy()
)

#format date

st.dataframe(
    oldest_records[
        [
            "Work Type",
            "Worker ID",
            "Qlik ID",
            "Anchor Date",
            "Age Days",
            "Risk Tier",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)