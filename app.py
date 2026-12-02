import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

# ------------------------------------------------------------
# RDCC BANK | HR ANALYTICS DASHBOARD
# Demo application. Use authorised data only.
# ------------------------------------------------------------

st.set_page_config(
    page_title="RDCC Bank | HR Analytics",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.4rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {
        background: #F4F6FA;
        border: 1px solid #E3E8F0;
        padding: 14px 16px;
        border-radius: 12px;
    }
    [data-testid="stMetricLabel"] {color: #475569;}
    h1, h2, h3 {color: #17365D;}
    .small-note {color: #64748b; font-size: 0.85rem;}
</style>
""", unsafe_allow_html=True)

st.title("🏦 RDCC Bank")
st.subheader("Human Resource Analytics Dashboard")
st.caption("Executive overview • Manpower planning • Employee information • Retirement planning")

REQUIRED_COLUMNS = [
    "Employee Code", "Employee Name", "Department",
    "Designation", "Branch", "Status"
]
OPTIONAL_COLUMNS = [
    "Gender", "Date of Birth", "Date of Appointment",
    "Retirement Date", "Mobile Number", "Email"
]

DEMO_DATA = pd.DataFrame([
    ["E001", "Employee A", "Establishment", "Manager", "Alibag", "Working", "Female", "1985-04-12", "2010-06-01", ""],
    ["E002", "Employee B", "Accounts", "Officer", "Pen", "Working", "Male", "1990-08-23", "2015-03-15", ""],
    ["E003", "Employee C", "Loans", "Clerk", "Roha", "Working", "Female", "1988-01-05", "2012-09-10", ""],
    ["E004", "Employee D", "IT", "Officer", "Alibag", "Working", "Male", "1993-11-18", "2018-07-02", ""],
    ["E005", "Employee E", "Loans", "Manager", "Pen", "Working", "Male", "1970-02-14", "1995-05-20", ""],
    ["E006", "Employee F", "Accounts", "Clerk", "Roha", "Retired", "Female", "1962-06-30", "1985-01-01", "2022-06-30"],
], columns=[
    "Employee Code", "Employee Name", "Department", "Designation",
    "Branch", "Status", "Gender", "Date of Birth",
    "Date of Appointment", "Retirement Date"
])

def normalise_columns(frame):
    frame = frame.copy()
    frame.columns = [str(c).strip() for c in frame.columns]
    return frame

def clean_text_columns(frame):
    frame = frame.copy()
    for col in frame.select_dtypes(include="object").columns:
        frame[col] = frame[col].fillna("").astype(str).str.strip()
    return frame

def parse_dates(frame):
    frame = frame.copy()
    for col in ["Date of Birth", "Date of Appointment", "Retirement Date"]:
        if col in frame.columns:
            frame[col] = pd.to_datetime(frame[col], errors="coerce")
    return frame

def years_old(dob):
    if pd.isna(dob):
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

# ---------------- Sidebar: data input and filters ----------------
st.sidebar.header("HR Data & Filters")
uploaded_file = st.sidebar.file_uploader(
    "Upload employee master (CSV)",
    type=["csv"],
    help="Use the required column names shown in the Employee Data section."
)

if "employee_data" not in st.session_state:
    st.session_state.employee_data = DEMO_DATA.copy()

if uploaded_file is not None:
    try:
        incoming = pd.read_csv(uploaded_file)
        incoming = normalise_columns(incoming)
        missing = [c for c in REQUIRED_COLUMNS if c not in incoming.columns]
        if missing:
            st.sidebar.error("Missing required columns: " + ", ".join(missing))
            st.sidebar.caption("Please correct the CSV headings and upload again.")
        else:
            st.session_state.employee_data = incoming
            st.sidebar.success("Employee CSV loaded.")
    except Exception as exc:
        st.sidebar.error(f"Could not read CSV: {exc}")

df = normalise_columns(st.session_state.employee_data)
df = clean_text_columns(df)

for col in REQUIRED_COLUMNS:
    if col not in df.columns:
        df[col] = ""

for col in OPTIONAL_COLUMNS:
    if col not in df.columns:
        df[col] = ""

df = parse_dates(df)
df["Status"] = df["Status"].astype(str).str.strip()
status_norm = df["Status"].str.lower()
working_df = df[status_norm.isin(["working", "active", "in service"])].copy()

departments = sorted([x for x in df["Department"].dropna().unique() if str(x).strip()])
branches = sorted([x for x in df["Branch"].dropna().unique() if str(x).strip()])
statuses = sorted([x for x in df["Status"].dropna().unique() if str(x).strip()])

selected_departments = st.sidebar.multiselect("Department", departments, default=departments)
selected_branches = st.sidebar.multiselect("Branch", branches, default=branches)
selected_statuses = st.sidebar.multiselect("Employee status", statuses, default=statuses)

filtered = df[
    df["Department"].isin(selected_departments)
    & df["Branch"].isin(selected_branches)
    & df["Status"].isin(selected_statuses)
].copy()

filtered_working = filtered[
    filtered["Status"].str.lower().isin(["working", "active", "in service"])
].copy()

st.sidebar.divider()
st.sidebar.caption("For demonstration, the app starts with sample data. Upload your authorised CSV to analyse your own data.")

# ---------------- Main tabs ----------------
tab_overview, tab_manpower, tab_retirement, tab_register, tab_data = st.tabs([
    "Executive Overview", "Manpower Analysis", "Retirement Planning",
    "Employee Register", "Data Management"
])

with tab_overview:
    st.markdown("### Executive Overview")
    total_records = len(filtered)
    active_count = len(filtered_working)
    other_count = total_records - active_count
    dept_count = filtered_working["Department"].nunique()
    branch_count = filtered_working["Branch"].nunique()

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Employee Records", f"{total_records:,}")
    k2.metric("Working Employees", f"{active_count:,}")
    k3.metric("Other Status", f"{other_count:,}")
    k4.metric("Departments", f"{dept_count:,}")
    k5.metric("Branches", f"{branch_count:,}")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Working employees by department")
        dept_chart = filtered_working.groupby("Department").size().reset_index(name="Employees")
        if not dept_chart.empty:
            fig = px.bar(
                dept_chart, x="Department", y="Employees",
                text="Employees", color="Department",
                template="plotly_white"
            )
            fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Employees")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No working employee records for the selected filters.")

    with right:
        st.markdown("#### Working employees by branch")
        branch_chart = filtered_working.groupby("Branch").size().reset_index(name="Employees")
        if not branch_chart.empty:
            fig = px.pie(
                branch_chart, names="Branch", values="Employees",
                hole=0.48, template="plotly_white"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No branch data available.")

    st.markdown("#### HR management highlights")
    h1, h2, h3 = st.columns(3)
    h1.info(f"**Department coverage**\n\n{dept_count} departments represented in the selected data.")
    h2.info(f"**Branch coverage**\n\n{branch_count} branches represented in the selected data.")
    h3.info(f"**Data quality**\n\n{filtered['Employee Code'].replace('', pd.NA).notna().sum()} records have an employee code.")

    st.caption("Executive indicators are calculated from the currently selected employee records. Sanctioned strength and vacancies require an approved sanctioned-post dataset.")

with tab_manpower:
    st.markdown("### Manpower Analysis")
    st.write("This section analyses actual working employees. Upload sanctioned-post data to calculate vacancies.")
    if not filtered_working.empty:
        dept_strength = (
            filtered_working.groupby("Department")
            .size().reset_index(name="Working Employees")
            .sort_values("Working Employees", ascending=False)
        )
        st.dataframe(dept_strength, use_container_width=True, hide_index=True)
        fig = px.bar(
            dept_strength, x="Department", y="Working Employees",
            text="Working Employees", color="Department", template="plotly_white"
        )
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Employees")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No working employees match the selected filters.")

    st.markdown("#### Optional: sanctioned manpower comparison")
    sanctioned_file = st.file_uploader(
        "Upload sanctioned posts CSV (columns: Department, Sanctioned Posts)",
        type=["csv"], key="sanctioned_upload"
    )
    if sanctioned_file is not None:
        try:
            sanctioned = pd.read_csv(sanctioned_file)
            sanctioned.columns = [str(c).strip() for c in sanctioned.columns]
            if not {"Department", "Sanctioned Posts"}.issubset(sanctioned.columns):
                st.error("The sanctioned CSV must contain Department and Sanctioned Posts columns.")
            else:
                sanctioned["Sanctioned Posts"] = pd.to_numeric(
                    sanctioned["Sanctioned Posts"], errors="coerce"
                ).fillna(0)
                actual = working_df.groupby("Department").size().reset_index(name="Working Posts")
                comparison = sanctioned.merge(actual, on="Department", how="left")
                comparison["Working Posts"] = comparison["Working Posts"].fillna(0).astype(int)
                comparison["Vacant Posts"] = comparison["Sanctioned Posts"] - comparison["Working Posts"]
                comparison["Excess over Sanctioned"] = comparison["Vacant Posts"].clip(upper=0).abs()
                st.dataframe(comparison, use_container_width=True, hide_index=True)
                st.download_button(
                    "Download manpower comparison",
                    comparison.to_csv(index=False).encode("utf-8-sig"),
                    "manpower_comparison.csv",
                    "text/csv"
                )
        except Exception as exc:
            st.error(f"Could not process sanctioned-post file: {exc}")
    else:
        st.caption("No sanctioned-post file uploaded. Vacancy figures are intentionally not estimated.")

with tab_retirement:
    st.markdown("### Retirement Planning")
    st.warning("Confirm the applicable RDCC Bank service rules and retirement age before relying on retirement forecasts.")
    retirement_age = st.number_input(
        "Retirement age used for estimate (years)",
        min_value=50, max_value=70, value=60, step=1
    )
    retirement_source = filtered.copy()
    if "Retirement Date" in retirement_source.columns:
        supplied_retirement = retirement_source["Retirement Date"].notna()
    else:
        supplied_retirement = pd.Series(False, index=retirement_source.index)

    dob_valid = retirement_source["Date of Birth"].notna()
    retirement_source["Estimated Retirement Date"] = pd.NaT
    retirement_source.loc[dob_valid, "Estimated Retirement Date"] = (
        retirement_source.loc[dob_valid, "Date of Birth"]
        + pd.to_timedelta(retirement_age * 365.2425, unit="D")
    )
    retirement_source["Retirement Date for Report"] = retirement_source["Retirement Date"]
    retirement_source.loc[
        retirement_source["Retirement Date for Report"].isna(),
        "Retirement Date for Report"
    ] = retirement_source["Estimated Retirement Date"]

    today_ts = pd.Timestamp(date.today())
    upcoming = retirement_source[
        retirement_source["Retirement Date for Report"].notna()
        & (retirement_source["Retirement Date for Report"] >= today_ts)
        & retirement_source["Status"].str.lower().isin(["working", "active", "in service"])
    ].copy()

    if not upcoming.empty:
        upcoming["Retirement Year"] = upcoming["Retirement Date for Report"].dt.year
        yearly = upcoming.groupby("Retirement Year").size().reset_index(name="Employees")
        st.markdown("#### Expected retirements by year")
        fig = px.bar(
            yearly, x="Retirement Year", y="Employees",
            text="Employees", template="plotly_white"
        )
        st.plotly_chart(fig, use_container_width=True)
        display_cols = [
            "Employee Code", "Employee Name", "Department", "Designation",
            "Branch", "Retirement Date for Report"
        ]
        st.dataframe(
            upcoming[display_cols].sort_values("Retirement Date for Report"),
            use_container_width=True, hide_index=True
        )
        st.download_button(
            "Download retirement report",
            upcoming[display_cols].to_csv(index=False).encode("utf-8-sig"),
            "retirement_planning.csv",
            "text/csv"
        )
    else:
        st.info("No upcoming retirement records can be calculated. Add valid Date of Birth or Retirement Date values.")

with tab_register:
    st.markdown("### Employee Register")
    st.caption("Use the filters in the sidebar to narrow the employee list.")
    search = st.text_input("Search by employee code, name, department, designation or branch")
    register = filtered.copy()
    if search.strip():
        search_mask = register.astype(str).apply(
            lambda col: col.str.contains(search.strip(), case=False, na=False)
        ).any(axis=1)
        register = register[search_mask]
    visible_cols = [c for c in REQUIRED_COLUMNS + OPTIONAL_COLUMNS if c in register.columns]
    st.dataframe(register[visible_cols], use_container_width=True, hide_index=True)
    st.download_button(
        "Download filtered employee register",
        register.to_csv(index=False).encode("utf-8-sig"),
        "employee_register_filtered.csv",
        "text/csv"
    )

with tab_data:
    st.markdown("### Data Management")
    st.write("Edit the employee records below. Download the edited file to keep your changes.")
    edited = st.data_editor(
        df,
        use_container_width=True,
        num_rows="dynamic",
        hide_index=True,
        key="employee_data_editor"
    )
    if st.button("Apply edits in this session", type="primary"):
        st.session_state.employee_data = edited.copy()
        st.success("Edits applied to this running session. Download a copy to retain them.")
        st.rerun()

    export_df = st.session_state.employee_data.copy()
    st.download_button(
        "Download updated employee master (CSV)",
        export_df.to_csv(index=False).encode("utf-8-sig"),
        "RDCC_HR_Employee_Master_Updated.csv",
        "text/csv"
    )

    st.markdown("#### Required CSV columns")
    st.code(", ".join(REQUIRED_COLUMNS), language="text")
    st.markdown("Optional columns supported: " + ", ".join(OPTIONAL_COLUMNS))
    st.info(
        "This starter app does not write changes back to GitHub or a permanent database. "
        "Edits are held in the current app session and can be downloaded. "
        "For a production HR system, connect an approved secure database with user authentication, "
        "role-based permissions, backups and audit logs."
    )

st.divider()
st.caption(
    "RDCC Bank HR Analytics Dashboard | Demonstration application. "
    "Use only authorised employee information and verify all HR rules before official decisions."
)
