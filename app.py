import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date
from pathlib import Path

# ------------------------------------------------------------
# RDCC BANK | HR MANPOWER DASHBOARD
# Uses only the requested employee fields for display.
# Upload an authorised CSV in the sidebar.
# ------------------------------------------------------------

st.set_page_config(
    page_title="RDCC Bank | Manpower Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.3rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {
        background: #F4F6FA;
        border: 1px solid #E3E8F0;
        padding: 13px 15px;
        border-radius: 10px;
    }
    h1, h2, h3 {color: #17365D;}
    .note {color: #64748b; font-size: 0.85rem;}
</style>
""", unsafe_allow_html=True)

st.title("🏦 RDCC Bank")
st.subheader("Human Resource & Manpower Dashboard")
st.caption("Executive overview • Branch-wise manpower • Employee register • Retirement planning")

# Map the headings in the uploaded CSV to standard dashboard headings.
COLUMN_ALIASES = {
    "Location Name": ["Location Name", "Location", "Branch Location"],
    "Employee Name": ["Employee name", "Employee Name", "कर्मचाऱ्याचे नाव", "Employee"],
    "Branch Head": ["Branch Head", "Branch head"],
    "Designation": ["Designation", "Post", " पदनाम"],
    "Education": ["Education", "Educational Qualification", "Qualification"],
    "Age": ["Age", "Employee Age"],
    "Retirement Date": ["Retirement Date", "Date of Retirement"],
    "Gender": ["Gender", "Sex"],
    "Status": ["Status", "Employee Status"],
    "Employee Code": ["Emp Code", "Employee Code", "EmpCode"],
    "Department": ["Department", "Dept"],
    "DOB": ["DOB", "Date of Birth"],
}

DISPLAY_COLUMNS = [
    "Location Name", "Employee Code", "Employee Name", "Branch Head",
    "Designation", "Education", "Age", "Retirement Date", "Gender", "Status"
]
FILTER_COLUMNS = ["Location Name", "Designation", "Gender", "Branch Head", "Status"]

def standardise_columns(frame):
    frame = frame.copy()
    frame.columns = [str(c).strip() for c in frame.columns]
    rename = {}
    for standard, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in frame.columns:
                rename[alias] = standard
                break
    frame = frame.rename(columns=rename)

    # Use the Marathi employee-name field only when the English name is absent/blank.
    if "Employee Name" not in frame.columns:
        frame["Employee Name"] = ""
    if "कर्मचाऱ्याचे नाव" in frame.columns:
        frame["Employee Name"] = (
            frame["Employee Name"].fillna("").astype(str).str.strip()
            .where(frame["Employee Name"].fillna("").astype(str).str.strip() != "",
                   frame["कर्मचाऱ्याचे नाव"].fillna("").astype(str).str.strip())
        )

    for col in DISPLAY_COLUMNS:
        if col not in frame.columns:
            frame[col] = ""

    for col in frame.select_dtypes(include=["object"]).columns:
        frame[col] = frame[col].fillna("").astype(str).str.strip()

    frame["Age"] = pd.to_numeric(frame["Age"], errors="coerce")
    frame["Retirement Date"] = pd.to_datetime(
        frame["Retirement Date"], errors="coerce", dayfirst=True
    )

    # If Age is missing, calculate it from DOB where available.
    if "DOB" in frame.columns:
        dob = pd.to_datetime(frame["DOB"], errors="coerce", dayfirst=True)
        today = date.today()
        calculated_age = dob.apply(
            lambda d: today.year - d.year - ((today.month, today.day) < (d.month, d.day))
            if pd.notna(d) else None
        )
        frame["Age"] = frame["Age"].fillna(calculated_age)

    return frame

def safe_options(frame, col):
    vals = frame[col].fillna("").astype(str).str.strip()
    return sorted([v for v in vals.unique() if v])

# ---------------- Sidebar: upload and filters ----------------
st.sidebar.header("Employee Data & Filters")
uploaded_file = st.sidebar.file_uploader(
    "Upload RDCC Manpower CSV",
    type=["csv"],
    help="Upload your employee master CSV. The app recognises the headings in your supplied file."
)

if uploaded_file is not None:
    try:
        raw = pd.read_csv(uploaded_file)
        st.session_state["raw_employee_data"] = raw
        st.session_state["source_name"] = uploaded_file.name
    except Exception as exc:
        st.sidebar.error(f"Could not read CSV: {exc}")

if "raw_employee_data" not in st.session_state:
    st.info("Please upload your authorised RDCC Manpower CSV using the upload box in the left sidebar.")
    st.markdown("""
    **Expected information:** Location Name, Employee name, Branch Head, Designation,
    Education, Age, Retirement Date and Gender.

    The dashboard will display employee details, branch-wise strength, designation-wise
    distribution and retirement planning after the CSV is uploaded.
    """)
    st.stop()

df = standardise_columns(st.session_state["raw_employee_data"])

st.sidebar.success(f"Loaded: {len(df):,} employee records")
st.sidebar.caption(f"File: {st.session_state.get('source_name', 'Uploaded CSV')}")

# ---------------- Filters ----------------
st.sidebar.divider()
st.sidebar.subheader("Dashboard Filters")

selected = {}
for col, label in [
    ("Location Name", "Location / Branch"),
    ("Designation", "Designation"),
    ("Gender", "Gender"),
    ("Branch Head", "Branch Head"),
    ("Status", "Employee Status"),
]:
    options = safe_options(df, col)
    selected[col] = st.sidebar.multiselect(label, options, default=options)

filtered = df.copy()
for col, values in selected.items():
    if values:
        filtered = filtered[filtered[col].astype(str).isin(values)]
    else:
        filtered = filtered.iloc[0:0]

# ---------------- Tabs ----------------
tab_overview, tab_branch, tab_retirement, tab_register, tab_manage = st.tabs([
    "Executive Overview",
    "Branch & Designation Analysis",
    "Retirement Planning",
    "Employee Register",
    "Data Management",
])

# ---------------- Executive Overview ----------------
with tab_overview:
    st.markdown("### Executive Overview")
    total = len(filtered)
    locations = filtered["Location Name"].replace("", pd.NA).nunique()
    branch_heads = filtered["Branch Head"].astype(str).str.strip().str.lower().isin(
        ["yes", "y", "true", "1"]
    ).sum()
    avg_age = filtered["Age"].mean()
    today = pd.Timestamp(date.today())
    upcoming_12m = (
        filtered["Retirement Date"].notna()
        & (filtered["Retirement Date"] >= today)
        & (filtered["Retirement Date"] <= today + pd.DateOffset(years=1))
    ).sum()

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Employee Records", f"{total:,}")
    m2.metric("Locations", f"{locations:,}")
    m3.metric("Branch Heads", f"{branch_heads:,}")
    m4.metric("Average Age", f"{avg_age:.1f} years" if pd.notna(avg_age) else "N/A")
    m5.metric("Retirements in 12 Months", f"{upcoming_12m:,}")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Employees by location")
        loc_data = filtered.groupby("Location Name").size().reset_index(name="Employees")
        loc_data = loc_data[loc_data["Location Name"] != ""].sort_values("Employees", ascending=False)
        if not loc_data.empty:
            fig = px.bar(loc_data, x="Location Name", y="Employees", text="Employees",
                         color="Location Name", template="plotly_white")
            fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Employees")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No location data available for the selected filters.")

    with right:
        st.markdown("#### Employees by gender")
        gender_data = filtered[filtered["Gender"] != ""].groupby("Gender").size().reset_index(name="Employees")
        if not gender_data.empty:
            fig = px.pie(gender_data, names="Gender", values="Employees",
                         hole=0.45, template="plotly_white")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No gender data available.")

    st.markdown("#### Employees by designation")
    desig_data = filtered[filtered["Designation"] != ""].groupby("Designation").size().reset_index(name="Employees")
    if not desig_data.empty:
        fig = px.bar(desig_data, x="Designation", y="Employees", text="Employees",
                     color="Designation", template="plotly_white")
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Employees")
        st.plotly_chart(fig, use_container_width=True)

    st.caption("All figures reflect the currently selected sidebar filters. Verify source records before official HR decisions.")

# ---------------- Branch and designation analysis ----------------
with tab_branch:
    st.markdown("### Branch & Designation Analysis")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Location-wise employee strength")
        by_location = filtered.groupby("Location Name").size().reset_index(name="Employee Count")
        by_location = by_location[by_location["Location Name"] != ""].sort_values("Employee Count", ascending=False)
        st.dataframe(by_location, use_container_width=True, hide_index=True)
    with right:
        st.markdown("#### Designation-wise employee strength")
        by_designation = filtered.groupby("Designation").size().reset_index(name="Employee Count")
        by_designation = by_designation[by_designation["Designation"] != ""].sort_values("Employee Count", ascending=False)
        st.dataframe(by_designation, use_container_width=True, hide_index=True)

    st.markdown("#### Branch Head details")
    heads = filtered[filtered["Branch Head"].astype(str).str.strip().str.lower().isin(["yes", "y", "true", "1"])]
    head_cols = ["Location Name", "Employee Name", "Designation", "Branch Head", "Gender"]
    st.dataframe(heads[head_cols], use_container_width=True, hide_index=True)

# ---------------- Retirement planning ----------------
with tab_retirement:
    st.markdown("### Retirement Planning")
    st.warning("This report uses the Retirement Date supplied in your CSV. Confirm the date against applicable RDCC Bank service rules before taking decisions.")
    today = pd.Timestamp(date.today())
    retirement_data = filtered[filtered["Retirement Date"].notna()].copy()
    upcoming = retirement_data[retirement_data["Retirement Date"] >= today].copy()
    past = retirement_data[retirement_data["Retirement Date"] < today].copy()

    r1, r2, r3 = st.columns(3)
    r1.metric("Retirement dates available", f"{len(retirement_data):,}")
    r2.metric("Upcoming retirements", f"{len(upcoming):,}")
    r3.metric("Past retirement dates", f"{len(past):,}")

    if not upcoming.empty:
        upcoming["Retirement Year"] = upcoming["Retirement Date"].dt.year
        yearly = upcoming.groupby("Retirement Year").size().reset_index(name="Employees")
        st.markdown("#### Expected retirements by year")
        fig = px.bar(yearly, x="Retirement Year", y="Employees", text="Employees",
                     template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("#### Upcoming retirement employee list")
        upcoming_display = upcoming[
            ["Location Name", "Employee Code", "Employee Name", "Designation", "Age", "Retirement Date", "Gender"]
        ].sort_values("Retirement Date")
        st.dataframe(upcoming_display, use_container_width=True, hide_index=True)
        st.download_button(
            "Download upcoming retirement report",
            upcoming_display.to_csv(index=False).encode("utf-8-sig"),
            "RDCC_Upcoming_Retirement_Report.csv",
            "text/csv",
        )
    else:
        st.info("No future retirement dates found in the selected records.")

    with st.expander("Records with past retirement dates — verify these"):
        st.dataframe(
            past[["Location Name", "Employee Code", "Employee Name", "Designation", "Age", "Retirement Date", "Status"]],
            use_container_width=True, hide_index=True
        )

# ---------------- Employee register ----------------
with tab_register:
    st.markdown("### Employee Register")
    search = st.text_input("Search employee name, code, location or designation")
    register = filtered.copy()
    if search.strip():
        mask = register.astype(str).apply(
            lambda col: col.str.contains(search.strip(), case=False, na=False)
        ).any(axis=1)
        register = register[mask]

    visible = [c for c in DISPLAY_COLUMNS if c in register.columns]
    st.caption(f"Showing {len(register):,} employee records")
    st.dataframe(register[visible], use_container_width=True, hide_index=True)
    st.download_button(
        "Download filtered employee register",
        register[visible].to_csv(index=False).encode("utf-8-sig"),
        "RDCC_Employee_Register.csv",
        "text/csv",
    )

# ---------------- Data management ----------------
with tab_manage:
    st.markdown("### Data Management")
    st.write("You can correct or update the employee details in the table and download the revised CSV.")
    editable_cols = [c for c in DISPLAY_COLUMNS if c in df.columns]
    edited = st.data_editor(
        df[editable_cols],
        use_container_width=True,
        num_rows="dynamic",
        hide_index=True,
        key="rdcc_employee_editor",
        column_config={
            "Retirement Date": st.column_config.DateColumn("Retirement Date", format="DD-MM-YYYY"),
            "Age": st.column_config.NumberColumn("Age", min_value=18, max_value=100, step=1),
        },
    )
    st.download_button(
        "Download updated employee master",
        edited.to_csv(index=False).encode("utf-8-sig"),
        "RDCC_Manpower_Master_Updated.csv",
        "text/csv",
    )

    st.markdown("#### Data quality checks")
    q1, q2, q3 = st.columns(3)
    q1.metric("Missing employee names", int(edited["Employee Name"].astype(str).str.strip().eq("").sum()))
    q2.metric("Missing locations", int(edited["Location Name"].astype(str).str.strip().eq("").sum()))
    q3.metric("Missing retirement dates", int(pd.to_datetime(edited["Retirement Date"], errors="coerce").isna().sum()))

    st.info(
        "Edits can be downloaded as a revised CSV. They are not automatically written back to GitHub. "
        "For live bank use, store employee data in an approved secure system with authentication, "
        "role-based access, backups and audit logs."
    )

st.divider()
st.caption("RDCC Bank | HR Manpower Dashboard | Demonstration application")
