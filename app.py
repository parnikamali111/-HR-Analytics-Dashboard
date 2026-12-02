import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from datetime import date

# ---------------------------------------------------------
# RDCC BANK | HR ANALYTICS DASHBOARD
# ---------------------------------------------------------
st.set_page_config(
    page_title="RDCC Bank | HR Analytics",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# RDCC-inspired pastel palette
NAVY = "#183B56"
BLUE = "#DCE9F8"
GREEN = "#DDEEDC"
RED = "#F6DADA"
GOLD = "#F6EBCF"
BG = "#F5F7FA"
TEXT = "#263746"

st.markdown(f"""
<style>
    .stApp {{ background: {BG}; color: {TEXT}; }}
    [data-testid="stSidebar"] {{ background: #EDF2F7; }}
    h1, h2, h3 {{ color: {NAVY}; }}
    div[data-testid="stMetric"] {{
        background: white; border: 1px solid #E3EAF1;
        padding: 16px; border-radius: 14px;
        box-shadow: 0 2px 8px rgba(24,59,86,.05);
    }}
    div[data-testid="stMetricLabel"] {{ color: {NAVY}; }}
    .rdcc-subtitle {{ color: #627487; margin-top: -12px; }}
    div[data-testid="stTabs"] button {{ color: {NAVY}; font-weight: 600; }}
    .stDownloadButton button {{ border-radius: 9px; }}
</style>
""", unsafe_allow_html=True)

st.title("🏦 RDCC Bank | HR Analytics Dashboard")
st.markdown('<p class="rdcc-subtitle">Workforce Intelligence Platform</p>', unsafe_allow_html=True)

# ---------------------------------------------------------
# DATA LOADING
# ---------------------------------------------------------
DEFAULT_FILE = "Manpower Data - Sheet1 (1).csv"

def load_csv(uploaded_file):
    try:
        return pd.read_csv(uploaded_file)
    except UnicodeDecodeError:
        uploaded_file.seek(0)
        return pd.read_csv(uploaded_file, encoding="latin1")

def find_repository_csv():
    # Prefer the named manpower file; otherwise use the first CSV in the app folder.
    preferred = Path(DEFAULT_FILE)
    if preferred.exists():
        return pd.read_csv(preferred)
    csv_files = sorted(Path(".").glob("*.csv"))
    if csv_files:
        try:
            return pd.read_csv(csv_files[0])
        except Exception:
            return pd.read_csv(csv_files[0], encoding="latin1")
    return None

def clean_column_names(df):
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df

def find_column(df, aliases):
    normalized = {str(c).strip().lower().replace("_", " ").replace("-", " "): c for c in df.columns}
    for alias in aliases:
        key = alias.strip().lower().replace("_", " ").replace("-", " ")
        if key in normalized:
            return normalized[key]
    # Also allow partial header matches for common exported Excel headings.
    for key, original in normalized.items():
        if any(alias.lower() in key for alias in aliases if len(alias) >= 5):
            return original
    return None

def standardize_data(raw):
    df = clean_column_names(raw)

    aliases = {
        "employee_code": ["employee code", "employee id", "emp code", "staff code", "code"],
        "employee_name": ["employee name", "staff name", "name", "employee"],
        "branch": ["branch name", "branch", "location name", "location", "office"],
        "designation": ["designation", "post", "position"],
        "department": ["department", "dept"],
        "education": ["highest education", "education", "qualification", "educational qualification"],
        "banking_exam": ["banking exam", "banking qualification", "jaiib caiib", "exam qualification", "professional qualification"],
        "gender": ["gender", "sex"],
        "dob": ["date of birth", "dob", "birth date"],
        "retirement_date": ["retirement date", "date of retirement", "retirement"],
        "salary": ["salary", "basic salary", "gross salary", "monthly salary", "pay"],
        "status": ["employee status", "status", "employment status", "working status"],
    }

    rename = {}
    for standard, names in aliases.items():
        found = find_column(df, names)
        if found and found != standard:
            rename[found] = standard
    df = df.rename(columns=rename)

    # Ensure expected fields exist so the dashboard remains usable when a
    # particular field is not present in the uploaded source.
    for col in ["employee_code", "employee_name", "branch", "designation",
                "department", "education", "banking_exam", "gender",
                "dob", "retirement_date", "salary", "status"]:
        if col not in df.columns:
            df[col] = pd.NA

    for col in ["dob", "retirement_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=True)

    df["salary"] = (
        df["salary"].astype(str).str.replace(",", "", regex=False)
        .str.replace("₹", "", regex=False).str.replace("Rs.", "", regex=False)
        .str.strip()
    )
    df["salary"] = pd.to_numeric(df["salary"], errors="coerce")

    today = pd.Timestamp(date.today())
    dob_age = ((today - df["dob"]).dt.days / 365.25).round()
    df["age"] = dob_age

    # If a source file already has an Age column, use it where DOB is missing.
    source_age = find_column(raw, ["age", "employee age"])
    if source_age and source_age in raw.columns:
        supplied_age = pd.to_numeric(raw[source_age], errors="coerce")
        df["age"] = df["age"].fillna(supplied_age)

    df["age_group"] = pd.cut(
        df["age"],
        bins=[0, 24, 30, 35, 40, 45, 50, 55, 60, 120],
        labels=["Below 25", "25–30", "31–35", "36–40", "41–45",
                "46–50", "51–55", "56–60", "Above 60"],
        include_lowest=True
    ).astype("string")

    # Make display values consistent.
    for col in ["employee_code", "employee_name", "branch", "designation",
                "department", "education", "banking_exam", "gender", "status"]:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})

    return df

with st.sidebar:
    st.header("📂 Employee Data")
    uploaded = st.file_uploader("Upload employee CSV", type=["csv"])
    st.caption("If no file is uploaded, the app looks for a CSV stored beside app.py.")

if uploaded is not None:
    raw_data = load_csv(uploaded)
else:
    raw_data = find_repository_csv()

if raw_data is None:
    st.warning("No employee CSV found. Upload your employee CSV using the sidebar.")
    st.info(f"If using a GitHub data file, place it in the same folder as app.py. The preferred filename is: {DEFAULT_FILE}")
    st.stop()

df = standardize_data(raw_data)

if df.empty:
    st.warning("The selected employee file has no records.")
    st.stop()

# ---------------------------------------------------------
# FILTERS
# ---------------------------------------------------------
def options_for(column):
    values = df[column].dropna().astype(str).unique().tolist()
    return sorted(values, key=lambda x: x.lower())

with st.sidebar:
    st.divider()
    st.header("🔎 Dashboard Filters")

    branches = st.multiselect("Branch Name", options_for("branch"))
    employee_names = st.multiselect("Employee Name", options_for("employee_name"))
    designations = st.multiselect("Designation", options_for("designation"))
    education = st.multiselect("Highest Education", options_for("education"))
    banking_exams = st.multiselect("Banking Exam", options_for("banking_exam"))
    genders = st.multiselect("Gender", options_for("gender"))

    # DOB date-range filter
    valid_dob = df["dob"].dropna()
    if not valid_dob.empty:
        dob_range = st.date_input(
            "Date of Birth Range",
            value=(valid_dob.min().date(), valid_dob.max().date()),
            min_value=valid_dob.min().date(),
            max_value=valid_dob.max().date()
        )
    else:
        dob_range = ()

    # Exact age range filter
    valid_age = df["age"].dropna()
    age_range = None
    if not valid_age.empty:
        age_low = int(valid_age.min())
        age_high = int(valid_age.max())
        if age_low == age_high:
            age_range = (age_low, age_high)
            st.caption(f"Age recorded: {age_low} years")
        else:
            age_range = st.slider(
                "Age Range (Years)",
                min_value=age_low,
                max_value=age_high,
                value=(age_low, age_high)
            )

    retirement_min = None
    retirement_max = None
    valid_retirement = df["retirement_date"].dropna()
    if not valid_retirement.empty:
        retirement_min = valid_retirement.min().date()
        retirement_max = valid_retirement.max().date()
        retirement_range = st.date_input(
            "Retirement Date Range",
            value=(retirement_min, retirement_max),
            min_value=retirement_min,
            max_value=retirement_max
        )
    else:
        retirement_range = ()

    valid_salary = df["salary"].dropna()
    salary_range = None
    if not valid_salary.empty:
        low, high = float(valid_salary.min()), float(valid_salary.max())
        if low == high:
            salary_range = (low, high)
            st.caption(f"Salary recorded: ₹{low:,.0f}")
        else:
            salary_range = st.slider(
                "Salary Range (₹)", min_value=low, max_value=high,
                value=(low, high), step=max(1.0, (high-low)/100)
            )
    else:
        st.caption("Salary filter will appear when salary values are available.")

filtered = df.copy()
for col, selected in [
    ("branch", branches), ("employee_name", employee_names),
    ("designation", designations), ("education", education),
    ("banking_exam", banking_exams), ("gender", genders)
]:
    if selected:
        filtered = filtered[filtered[col].astype(str).isin(selected)]

if dob_range and len(dob_range) == 2:
    dob_start, dob_end = dob_range
    filtered = filtered[
        filtered["dob"].isna() |
        filtered["dob"].dt.date.between(dob_start, dob_end)
    ]

if age_range is not None:
    filtered = filtered[
        filtered["age"].isna() |
        filtered["age"].between(age_range[0], age_range[1])
    ]

if retirement_range and len(retirement_range) == 2:
    start_date, end_date = retirement_range
    filtered = filtered[
        filtered["retirement_date"].isna() |
        filtered["retirement_date"].dt.date.between(start_date, end_date)
    ]

if salary_range is not None and not valid_salary.empty:
    filtered = filtered[
        filtered["salary"].isna() |
        filtered["salary"].between(salary_range[0], salary_range[1])
    ]

# ---------------------------------------------------------
# KPI CARDS
# ---------------------------------------------------------
def unique_employee_count(data):
    codes = data["employee_code"].dropna().astype(str)
    if not codes.empty:
        return int(codes.nunique())
    names = data["employee_name"].dropna().astype(str)
    return int(names.nunique()) if not names.empty else len(data)

total_employees = unique_employee_count(filtered)
status_text = filtered["status"].fillna("").str.lower()
if status_text.ne("").any():
    active_mask = status_text.str.contains("working|active|regular|permanent", regex=True)
    active_count = unique_employee_count(filtered[active_mask])
else:
    active_count = total_employees

avg_age = filtered["age"].mean()
avg_salary = filtered["salary"].mean()
upcoming = filtered[
    filtered["retirement_date"].between(pd.Timestamp(date.today()),
                                         pd.Timestamp(date.today()) + pd.DateOffset(years=5))
]
branch_count = filtered["branch"].nunique()

st.subheader("Executive Overview")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Employees", f"{total_employees:,}")
k2.metric("Active Workforce", f"{active_count:,}")
k3.metric("Average Age", f"{avg_age:.1f} years" if pd.notna(avg_age) else "N/A")
k4.metric("Upcoming Retirements", f"{len(upcoming):,}")
k5.metric("Branches", f"{branch_count:,}")

if pd.notna(avg_salary):
    st.caption(f"Average recorded salary for filtered employees: ₹{avg_salary:,.0f}")

st.divider()

# ---------------------------------------------------------
# CHARTS AND TABS
# ---------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview", "🏢 Branch & Designation", "🎓 Education & Demographics",
    "📅 Retirement & Salary", "👥 Employee Register"
])

def pastel_bar(data, x, title, color):
    chart_data = data[x].dropna().astype(str).value_counts().reset_index()
    if chart_data.empty:
        st.info(f"No {title.lower()} data available.")
        return
    chart_data.columns = [x, "Employees"]
    fig = px.bar(chart_data, x=x, y="Employees", title=title, color_discrete_sequence=[color])
    fig.update_layout(paper_bgcolor="white", plot_bgcolor="white",
                      font_color=NAVY, title_font_color=NAVY,
                      margin=dict(l=15, r=15, t=55, b=15))
    st.plotly_chart(fig, use_container_width=True)

with tab1:
    left, right = st.columns(2)
    with left:
        pastel_bar(filtered, "department", "Department-wise Workforce", "#AFC9E8")
    with right:
        pastel_bar(filtered, "gender", "Gender Distribution", "#C5DEC3")
    left, right = st.columns(2)
    with left:
        pastel_bar(filtered, "status", "Employee Status", "#EBC1C1")
    with right:
        pastel_bar(filtered, "age_group", "Age Group Distribution", "#E9D9A9")

with tab2:
    left, right = st.columns(2)
    with left:
        pastel_bar(filtered, "branch", "Branch-wise Workforce", "#AFC9E8")
    with right:
        pastel_bar(filtered, "designation", "Designation-wise Workforce", "#C5DEC3")

with tab3:
    left, right = st.columns(2)
    with left:
        pastel_bar(filtered, "education", "Highest Education", "#E9D9A9")
    with right:
        pastel_bar(filtered, "banking_exam", "Banking Exam Qualifications", "#EBC1C1")
    st.caption("Education and Banking Exam charts require those fields to be present in the employee source file.")

with tab4:
    left, right = st.columns(2)
    with left:
        retirement_data = filtered.dropna(subset=["retirement_date"]).copy()
        if retirement_data.empty:
            st.info("Retirement dates are not available in the selected data.")
        else:
            retirement_data["Retirement Year"] = retirement_data["retirement_date"].dt.year.astype(str)
            year_counts = retirement_data["Retirement Year"].value_counts().sort_index().reset_index()
            year_counts.columns = ["Retirement Year", "Employees"]
            fig = px.bar(year_counts, x="Retirement Year", y="Employees",
                         title="Year-wise Retirement Forecast",
                         color_discrete_sequence=["#AFC9E8"])
            fig.update_layout(paper_bgcolor="white", plot_bgcolor="white", font_color=NAVY)
            st.plotly_chart(fig, use_container_width=True)
    with right:
        salary_data = filtered.dropna(subset=["salary"])
        if salary_data.empty:
            st.info("Salary data is not available.")
        else:
            fig = px.histogram(salary_data, x="salary", nbins=20,
                               title="Salary Distribution",
                               color_discrete_sequence=["#C5DEC3"])
            fig.update_layout(paper_bgcolor="white", plot_bgcolor="white", font_color=NAVY)
            st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.subheader("Employee Master Register")
    display_columns = [
        ("employee_code", "Employee Code"),
        ("employee_name", "Employee Name"),
        ("branch", "Branch Name"),
        ("department", "Department"),
        ("designation", "Designation"),
        ("education", "Highest Education"),
        ("banking_exam", "Banking Exam"),
        ("dob", "Date of Birth"),
        ("age", "Age"),
        ("retirement_date", "Retirement Date"),
        ("salary", "Salary"),
        ("gender", "Gender"),
        ("status", "Employee Status"),
    ]
    available = [(c, label) for c, label in display_columns if c in filtered.columns]
    register = filtered[[c for c, _ in available]].copy()
    register = register.rename(columns={c: label for c, label in available})
    for date_col in ["Date of Birth", "Retirement Date"]:
        if date_col in register.columns:
            register[date_col] = pd.to_datetime(register[date_col], errors="coerce").dt.strftime("%d-%m-%Y")
    st.dataframe(register, use_container_width=True, hide_index=True)
    csv_bytes = register.to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇️ Download filtered employee data (CSV)",
                       data=csv_bytes, file_name="RDCC_filtered_employee_data.csv",
                       mime="text/csv")

st.caption("RDCC Bank HR Analytics | Data shown depends on the employee file and the selected filters.")
