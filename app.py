import io
import re
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ============================================================
# HR ANALYTICS | WORKFORCE INTELLIGENCE PLATFORM
# RDCC Bank workforce dashboard - Streamlit Community Cloud
# Upload authorised CSV/XLSX data. Do not commit employee data
# or credentials to a public GitHub repository.
# ============================================================

st.set_page_config(
    page_title="HR Analytics | Workforce Intelligence",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------- DESIGN SYSTEM ---------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root {
  --bg: #080d1b;
  --panel: rgba(20, 29, 54, .70);
  --panel-strong: rgba(24, 35, 66, .88);
  --line: rgba(174, 195, 255, .16);
  --muted: #9ba9c8;
  --text: #f3f6ff;
  --blue: #75a7ff;
  --purple: #b59aff;
  --cyan: #72e1ee;
}
html, body, [class*="css"] { font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif; }
.stApp {
  color: var(--text);
  background:
    radial-gradient(ellipse at 12% 0%, rgba(67, 104, 205, .25), transparent 34%),
    radial-gradient(ellipse at 90% 12%, rgba(129, 82, 201, .22), transparent 30%),
    linear-gradient(145deg, #070b16 0%, #0b1225 52%, #10152a 100%);
  background-attachment: fixed;
}
[data-testid="stHeader"] { background: rgba(8,13,27,.65); }
.block-container { padding-top: 1.35rem; padding-bottom: 2.8rem; max-width: 1600px; }
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(18,27,51,.94), rgba(11,17,34,.92));
  border-right: 1px solid var(--line);
}
section[data-testid="stSidebar"] > div { padding-top: 1.3rem; }
.stMarkdown, .stText, label, p, span { color: inherit; }
h1,h2,h3,h4 { font-family: 'Manrope', 'DM Sans', sans-serif !important; color: #f5f7ff !important; letter-spacing: -.025em; }
small, .muted { color: var(--muted) !important; }
[data-testid="stMetric"] {
  background: linear-gradient(145deg, rgba(36,52,91,.78), rgba(17,26,49,.76));
  border: 1px solid rgba(167,190,255,.20);
  border-radius: 19px;
  padding: 18px 19px;
  box-shadow: 0 12px 34px rgba(0,0,0,.20), inset 0 1px 0 rgba(255,255,255,.06);
  backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
  transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease;
  min-height: 116px;
}
[data-testid="stMetric"]:hover { transform: translateY(-3px); border-color: rgba(117,167,255,.48); box-shadow: 0 16px 38px rgba(0,0,0,.28); }
[data-testid="stMetricLabel"] { color: #aebbd8 !important; font-size: .82rem !important; }
[data-testid="stMetricValue"] { color: #f6f8ff !important; font-family: 'Manrope', sans-serif; font-weight: 800; }
[data-testid="stMetricDelta"] { color: #80dfc2 !important; }
div[data-testid="stTabs"] button {
  color: #aebbd8; border-radius: 12px 12px 0 0; font-weight: 600;
}
div[data-testid="stTabs"] button[aria-selected="true"] { color: #fff; border-bottom-color: #8daeff; }
.stButton > button, .stDownloadButton > button {
  border: 1px solid rgba(144,174,255,.28); border-radius: 12px;
  background: linear-gradient(110deg, rgba(76,119,222,.88), rgba(124,91,207,.88));
  color: white; font-weight: 650; transition: all .2s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-2px); border-color: #b7caff; color: white; }
.stTextInput input, .stNumberInput input, .stDateInput input, .stSelectbox [data-baseweb="select"],
.stMultiSelect [data-baseweb="select"], .stFileUploader section {
  background: rgba(21,31,57,.72) !important; color: #f3f6ff !important;
  border: 1px solid rgba(160,184,245,.20) !important; border-radius: 12px !important;
}
.stDataFrame, [data-testid="stDataEditor"] {
  border: 1px solid var(--line); border-radius: 15px; overflow: hidden;
}
[data-testid="stAlert"] { border-radius: 14px; }
hr { border-color: rgba(174,195,255,.14) !important; }
.hero {
  position: relative; overflow: hidden; padding: 25px 27px; border-radius: 24px;
  background: linear-gradient(115deg, rgba(43,67,125,.72), rgba(72,49,120,.55) 62%, rgba(27,49,83,.65));
  border: 1px solid rgba(180,200,255,.23); backdrop-filter: blur(22px); -webkit-backdrop-filter: blur(22px);
  box-shadow: 0 20px 55px rgba(0,0,0,.22), inset 0 1px 0 rgba(255,255,255,.10);
  animation: riseIn .65s ease both;
}
.hero:after { content:''; position:absolute; width:260px; height:260px; right:-65px; top:-140px; border-radius:50%; background:rgba(144,166,255,.17); filter:blur(10px); }
.hero-title { font-family:'Manrope',sans-serif; font-size: clamp(1.55rem, 3vw, 2.25rem); font-weight:800; letter-spacing:-.04em; color:#fff; }
.hero-sub { color:#c0cbea; font-size:.95rem; margin-top:5px; }
.brand-mark { display:inline-flex; align-items:center; justify-content:center; width:48px; height:48px; border-radius:16px; margin-right:13px; vertical-align:middle; background:linear-gradient(145deg,rgba(116,166,255,.25),rgba(173,133,255,.2)); border:1px solid rgba(202,218,255,.28); box-shadow:0 8px 24px rgba(63,94,190,.22); }
.section-kicker { color:#9fb9ff; text-transform:uppercase; font-size:.72rem; font-weight:700; letter-spacing:.13em; margin-bottom:5px; }
.glass-note { background:rgba(24,36,66,.62); border:1px solid var(--line); border-radius:15px; padding:13px 16px; color:#b9c7e5; }
@keyframes riseIn { from {opacity:0; transform:translateY(9px)} to {opacity:1; transform:translateY(0)} }
@media (max-width: 760px) {
  .block-container { padding-left: .8rem; padding-right: .8rem; }
  .hero { padding:19px; border-radius:18px; }
  [data-testid="stMetric"] { padding:13px; min-height:100px; }
  [data-testid="stMetricValue"] { font-size:1.35rem !important; }
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# --------------------------- COLUMN MAPPING ---------------------------
COLUMN_ALIASES = {
    "Location Name": ["Location Name", "Location", "Branch Location", "Branch"],
    "Employee Name": ["Employee name", "Employee Name", "कर्मचाऱ्याचे नाव", "Employee"],
    "Branch Head": ["Branch Head", "Branch head", "Is Branch Head"],
    "Designation": ["Designation", "Post", "पदनाम"],
    "Education": ["Education", "Educational Qualification", "Qualification"],
    "Age": ["Age", "Employee Age"],
    "Retirement Date": ["Retirement Date", "Date of Retirement"],
    "Gender": ["Gender", "Sex"],
    "Status": ["Status", "Employee Status"],
    "Employee Code": ["Emp Code", "Employee Code", "EmpCode", "Employee ID"],
    "Department": ["Department", "Dept", "Department Name"],
    "DOB": ["DOB", "Date of Birth"],
    "Salary": ["Salary (Gross)", "Salary", "Gross Salary", "Monthly Salary", "CTC"],
    "Date of Appointment": ["Date of Appointment", "Joining Date", "Date of Joining"],
    "Exit Date": ["Exit Date", "Date of Leaving", "Separation Date", "Leaving Date"],
    "Attrition": ["Attrition", "Attrition Status", "Resigned", "Separated"],
}

DISPLAY_COLUMNS = [
    "Location Name", "Employee Code", "Employee Name", "Branch Head",
    "Department", "Designation", "Education", "Age", "Retirement Date",
    "Gender", "Status", "Salary"
]


def find_column(columns, aliases):
    lookup = {str(c).strip().casefold(): c for c in columns}
    for alias in aliases:
        if alias.casefold() in lookup:
            return lookup[alias.casefold()]
    return None


def parse_salary(series):
    cleaned = series.astype(str).str.replace(r"[^0-9.\-]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def standardise_columns(frame):
    frame = frame.copy()
    frame.columns = [str(c).strip() for c in frame.columns]
    rename = {}
    for standard, aliases in COLUMN_ALIASES.items():
        source = find_column(frame.columns, aliases)
        if source is not None and source != standard:
            rename[source] = standard
    frame = frame.rename(columns=rename)

    for col in ["Location Name", "Employee Name", "Branch Head", "Designation",
                "Education", "Age", "Retirement Date", "Gender", "Status",
                "Employee Code", "Department", "DOB", "Salary", "Date of Appointment",
                "Exit Date", "Attrition"]:
        if col not in frame.columns:
            frame[col] = ""

    # Prefer the English employee name, falling back to Marathi where needed.
    if "कर्मचाऱ्याचे नाव" in frame.columns:
        en = frame["Employee Name"].fillna("").astype(str).str.strip()
        mr = frame["कर्मचाऱ्याचे नाव"].fillna("").astype(str).str.strip()
        frame["Employee Name"] = en.where(en.ne(""), mr)

    for col in frame.select_dtypes(include=["object"]).columns:
        frame[col] = frame[col].fillna("").astype(str).str.strip()

    frame["Age"] = pd.to_numeric(frame["Age"], errors="coerce")
    frame["Salary"] = parse_salary(frame["Salary"])
    for col in ["DOB", "Retirement Date", "Date of Appointment", "Exit Date"]:
        frame[f"_{col}"] = pd.to_datetime(frame[col], errors="coerce", dayfirst=True)

    # Calculate age from DOB only when a valid DOB exists; otherwise retain supplied age.
    today = date.today()
    dob = frame["_DOB"]
    calculated_age = dob.apply(
        lambda d: today.year - d.year - ((today.month, today.day) < (d.month, d.day))
        if pd.notna(d) else None
    )
    frame["Age"] = frame["Age"].fillna(calculated_age)
    return frame


def safe_options(frame, col):
    values = frame[col].fillna("").astype(str).str.strip()
    return sorted(v for v in values.unique() if v and v.casefold() != "nan")


def is_yes(series):
    return series.astype(str).str.strip().str.casefold().isin(
        ["yes", "y", "true", "1", "left", "resigned", "terminated", "separated"]
    )


def plotly_layout(fig, height=340):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color="#dce6ff", size=12),
        margin=dict(l=12, r=12, t=28, b=12),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#c6d3f0")),
        hoverlabel=dict(bgcolor="#172342", bordercolor="#6e91df", font=dict(color="#fff")),
        transition=dict(duration=450, easing="cubic-in-out"),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(170,190,235,.10)", zeroline=False, linecolor="rgba(170,190,235,.15)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(170,190,235,.10)", zeroline=False, linecolor="rgba(170,190,235,.15)")
    return fig


def show_chart(fig, key):
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "responsive": True}, key=key)


def money_label(value):
    if pd.isna(value):
        return "N/A"
    return f"₹{value:,.0f}"

# --------------------------- BRAND HEADER ---------------------------
logo_svg = """<svg width='30' height='30' viewBox='0 0 40 40' fill='none' xmlns='http://www.w3.org/2000/svg'>
<path d='M20 2L34 10V27L20 38L6 27V10L20 2Z' fill='url(#g)' fill-opacity='.95' stroke='#DCE8FF' stroke-opacity='.8'/>
<path d='M20 2V20L34 10M20 20L6 10M20 20V38M20 20L34 27M20 20L6 27' stroke='#F4F7FF' stroke-opacity='.85' stroke-width='1.2'/>
<path d='M13 15H27V25H13V15Z' fill='#111D3A' fill-opacity='.72' stroke='#DDE8FF' stroke-width='1'/>
<path d='M16 18H24M16 21H24' stroke='#B9D1FF' stroke-width='1.4' stroke-linecap='round'/>
<defs><linearGradient id='g' x1='5' y1='3' x2='35' y2='38' gradientUnits='userSpaceOnUse'><stop stop-color='#80C7FF'/><stop offset='.52' stop-color='#788CFF'/><stop offset='1' stop-color='#B18AFF'/></linearGradient></defs></svg>"""
st.markdown(
f"<div class='hero'><div style='display:flex;align-items:center;gap:14px;position:relative;z-index:1;'><span class='brand-mark'>{logo_svg}</span><div><div class='section-kicker'>Workforce Intelligence Platform</div><div class='hero-title'>HR Analytics</div><div class='hero-sub'>People insights. Better workforce decisions.</div></div></div></div>",
unsafe_allow_html=True,
)
st.write("")

# --------------------------- SIDEBAR / DATA INPUT ---------------------------
st.sidebar.markdown("### 💠 HR Analytics")
st.sidebar.caption("Workforce Intelligence Platform")
st.sidebar.divider()
st.sidebar.markdown("#### Data workspace")
uploaded_file = st.sidebar.file_uploader(
    "Upload employee master",
    type=["csv", "xlsx"],
    help="CSV or Excel. Upload only authorised employee information.",
)

if uploaded_file is not None:
    try:
        file_bytes = uploaded_file.getvalue()
        if uploaded_file.name.lower().endswith(".xlsx"):
            raw = pd.read_excel(io.BytesIO(file_bytes))
        else:
            try:
                raw = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8-sig")
            except UnicodeDecodeError:
                raw = pd.read_csv(io.BytesIO(file_bytes), encoding="cp1252")
        st.session_state["hr_raw_data"] = raw
        st.session_state["hr_source_name"] = uploaded_file.name
    except Exception as exc:
        st.sidebar.error(f"Could not read file: {exc}")

if "hr_raw_data" not in st.session_state:
    st.markdown("""
    <div class='glass-note'>
      <b>Your workspace is ready.</b><br>
      Upload an authorised employee master file from the left panel to view workforce KPIs,
      branch analysis, salary insights, retirement planning and employee records.
    </div>
    """, unsafe_allow_html=True)
    st.stop()

raw_df = st.session_state["hr_raw_data"].copy()
df = standardise_columns(raw_df)
st.sidebar.success(f"Loaded {len(df):,} records")
st.sidebar.caption(f"Source: {st.session_state.get('hr_source_name', 'Uploaded file')}")
st.sidebar.divider()
st.sidebar.markdown("#### Refine workforce view")

# Department is optional in the supplied RDCC CSV; explain if unavailable.
filter_definitions = [
    ("Location Name", "Location / Branch"),
    ("Department", "Department"),
    ("Designation", "Designation"),
    ("Gender", "Gender"),
    ("Branch Head", "Branch Head"),
    ("Status", "Employee status"),
]
selected = {}
for col, label in filter_definitions:
    options = safe_options(df, col)
    if options:
        selected[col] = st.sidebar.multiselect(label, options, default=options, key=f"filter_{col}")
    else:
        selected[col] = []
        if col == "Department":
            st.sidebar.caption("Department column not found in this file.")

filtered = df.copy()
for col, values in selected.items():
    if values:
        filtered = filtered[filtered[col].astype(str).isin(values)]
    elif safe_options(df, col):
        filtered = filtered.iloc[0:0]

st.sidebar.caption("Filters apply across all dashboard sections.")

# --------------------------- MAIN NAVIGATION ---------------------------
tab_overview, tab_people, tab_pay, tab_branch, tab_retirement, tab_attrition, tab_register, tab_manage = st.tabs([
    "Overview", "Workforce", "Compensation", "Branch & Roles",
    "Retirement", "Attrition", "Employee Register", "Data Quality & Edit"
])

today_ts = pd.Timestamp(date.today())
active_values = {"active", "working", "in service", "on roll", "on-roll"}
status_text = filtered["Status"].astype(str).str.strip().str.casefold()
if status_text.ne("").any():
    active_mask = status_text.isin(active_values)
    # If the file uses a different status vocabulary, avoid silently treating all rows as inactive.
    if not active_mask.any() and status_text.ne("").any():
        active_mask = ~status_text.isin({"inactive", "left", "resigned", "terminated", "retired", "separated", "ex-employee"})
else:
    active_mask = pd.Series(True, index=filtered.index)
active = filtered.loc[active_mask].copy()

# --------------------------- OVERVIEW ---------------------------
with tab_overview:
    st.markdown("<div class='section-kicker'>Executive snapshot</div>", unsafe_allow_html=True)
    st.subheader("Workforce at a glance")
    avg_age = active["Age"].mean()
    avg_salary = active["Salary"].dropna().mean()
    location_count = active.loc[active["Location Name"].ne(""), "Location Name"].nunique()
    retirement_12m = active["_Retirement Date"].between(today_ts, today_ts + pd.DateOffset(years=1)).sum()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total employee records", f"{len(filtered):,}")
    m2.metric("Active workforce", f"{len(active):,}")
    m3.metric("Average employee age", f"{avg_age:.1f} yrs" if pd.notna(avg_age) else "N/A")
    m4.metric("Average gross salary", money_label(avg_salary))
    m5, m6, m7, m8 = st.columns(4)
    m5.metric("Locations represented", f"{location_count:,}")
    m6.metric("Branch heads", f"{is_yes(active['Branch Head']).sum():,}")
    m7.metric("Retirements in next 12 months", f"{retirement_12m:,}")
    m8.metric("Records needing review", f"{(filtered['Employee Name'].eq('') | filtered['Location Name'].eq('')).sum():,}")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Workforce by location")
        chart_data = active[active["Location Name"].ne("")].groupby("Location Name").size().reset_index(name="Employees").sort_values("Employees", ascending=True)
        if not chart_data.empty:
            fig = px.bar(chart_data, x="Employees", y="Location Name", orientation="h", text="Employees", color="Employees", color_continuous_scale=["#4969b8", "#9a8cff"])
            fig.update_layout(coloraxis_showscale=False, yaxis_title="", xaxis_title="Employees")
            show_chart(plotly_layout(fig, max(320, 32 * len(chart_data))), "overview_location")
        else:
            st.info("No location values available for the selected filters.")
    with right:
        st.markdown("#### Gender distribution")
        gender_data = active[active["Gender"].ne("")].groupby("Gender").size().reset_index(name="Employees")
        if not gender_data.empty:
            fig = px.pie(gender_data, names="Gender", values="Employees", hole=.68, color_discrete_sequence=["#78A8FF", "#B18AFF", "#6DD6DE", "#F0B6D5"])
            fig.update_traces(textposition="inside", textinfo="percent+label", marker=dict(line=dict(color="#111a31", width=2)))
            show_chart(plotly_layout(fig), "overview_gender")
        else:
            st.info("Gender information is not available.")

    if active["Department"].astype(str).str.strip().ne("").any():
        st.markdown("#### Department distribution")
        dept_data = active[active["Department"].ne("")].groupby("Department").size().reset_index(name="Employees").sort_values("Employees", ascending=False)
        fig = px.bar(dept_data, x="Department", y="Employees", text="Employees", color="Department", color_discrete_sequence=["#78A8FF", "#9B8BFF", "#66D5DF", "#B4A0FF"])
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Employees")
        show_chart(plotly_layout(fig), "overview_department")
    else:
        st.markdown("<div class='glass-note'>Department-wise analysis will appear when a <b>Department</b> column is included in the source file. The current manpower CSV does not contain this field, so the dashboard will not infer departments from designations.</div>", unsafe_allow_html=True)

# --------------------------- WORKFORCE PROFILE ---------------------------
with tab_people:
    st.subheader("Workforce profile")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Age distribution")
        age_data = active.dropna(subset=["Age"]).copy()
        if not age_data.empty:
            fig = px.histogram(age_data, x="Age", nbins=18, color_discrete_sequence=["#819FFF"], opacity=.9)
            fig.update_layout(xaxis_title="Age (years)", yaxis_title="Employees", bargap=.08)
            show_chart(plotly_layout(fig), "workforce_age")
        else:
            st.info("Age values are unavailable.")
    with right:
        st.markdown("#### Designation mix")
        role_data = active[active["Designation"].ne("")].groupby("Designation").size().reset_index(name="Employees").sort_values("Employees", ascending=False).head(14)
        if not role_data.empty:
            fig = px.bar(role_data.sort_values("Employees"), x="Employees", y="Designation", orientation="h", text="Employees", color="Employees", color_continuous_scale=["#526FBA", "#B18AFF"])
            fig.update_layout(coloraxis_showscale=False, xaxis_title="Employees", yaxis_title="")
            show_chart(plotly_layout(fig, max(340, 28 * len(role_data))), "workforce_roles")
        else:
            st.info("Designation values are unavailable.")
    st.markdown("#### Education profile")
    edu_data = active[active["Education"].ne("")].groupby("Education").size().reset_index(name="Employees").sort_values("Employees", ascending=False).head(15)
    if not edu_data.empty:
        fig = px.bar(edu_data, x="Education", y="Employees", text="Employees", color_discrete_sequence=["#75D4DE"])
        fig.update_layout(xaxis_title="", yaxis_title="Employees")
        show_chart(plotly_layout(fig), "workforce_education")

# --------------------------- COMPENSATION ---------------------------
with tab_pay:
    st.subheader("Compensation intelligence")
    salary_data = active.dropna(subset=["Salary"])
    if salary_data.empty:
        st.info("No recognised salary column was found. Add a Salary, Gross Salary or Salary (Gross) field to enable compensation analysis.")
    else:
        avg_pay = salary_data["Salary"].mean()
        median_pay = salary_data["Salary"].median()
        low_pay = salary_data["Salary"].min()
        high_pay = salary_data["Salary"].max()
        a, b, c, d = st.columns(4)
        a.metric("Average gross salary", money_label(avg_pay))
        b.metric("Median gross salary", money_label(median_pay))
        c.metric("Lowest recorded", money_label(low_pay))
        d.metric("Highest recorded", money_label(high_pay))
        left, right = st.columns(2)
        with left:
            st.markdown("#### Salary distribution")
            fig = px.histogram(salary_data, x="Salary", nbins=20, color_discrete_sequence=["#9C8BFF"])
            fig.update_layout(xaxis_title="Gross salary (₹)", yaxis_title="Employees")
            show_chart(plotly_layout(fig), "salary_histogram")
        with right:
            st.markdown("#### Average salary by designation")
            by_role = salary_data[salary_data["Designation"].ne("")].groupby("Designation")["Salary"].mean().reset_index(name="Average Salary").sort_values("Average Salary", ascending=True).tail(15)
            if not by_role.empty:
                fig = px.bar(by_role, x="Average Salary", y="Designation", orientation="h", color="Average Salary", color_continuous_scale=["#5574C6", "#B18AFF"])
                fig.update_layout(coloraxis_showscale=False, xaxis_title="Average gross salary (₹)", yaxis_title="")
                show_chart(plotly_layout(fig, max(340, 28 * len(by_role))), "salary_by_role")
        st.caption("Compensation figures are sensitive. Restrict this view to authorised HR/management users.")

# --------------------------- BRANCH & ROLES ---------------------------
with tab_branch:
    st.subheader("Branch & role intelligence")
    branch_summary = active.groupby("Location Name", dropna=False).agg(
        Employees=("Employee Name", "size"),
        Branch_Heads=("Branch Head", lambda x: is_yes(x).sum()),
        Average_Age=("Age", "mean"),
    ).reset_index()
    branch_summary = branch_summary[branch_summary["Location Name"].ne("")].sort_values("Employees", ascending=False)
    st.markdown("#### Location-wise workforce summary")
    st.dataframe(branch_summary, use_container_width=True, hide_index=True, column_config={"Average_Age": st.column_config.NumberColumn("Average age", format="%.1f")})
    st.markdown("#### Branch head register")
    heads = active[is_yes(active["Branch Head"])]
    head_cols = ["Location Name", "Employee Code", "Employee Name", "Designation", "Gender"]
    st.dataframe(heads[head_cols], use_container_width=True, hide_index=True)
    if active["Department"].ne("").any():
        st.markdown("#### Department by location")
        pivot = pd.crosstab(active["Location Name"], active["Department"])
        st.dataframe(pivot, use_container_width=True)

# --------------------------- RETIREMENT ---------------------------
with tab_retirement:
    st.subheader("Retirement planning")
    st.markdown("<div class='glass-note'>Retirement forecasts use the retirement dates supplied in the employee master. Validate each date against current RDCC Bank service rules before issuing notices or making staffing decisions.</div>", unsafe_allow_html=True)
    retirement_data = active[active["_Retirement Date"].notna()].copy()
    upcoming = retirement_data[retirement_data["_Retirement Date"] >= today_ts].copy()
    past = retirement_data[retirement_data["_Retirement Date"] < today_ts].copy()
    a, b, c = st.columns(3)
    a.metric("Retirement dates available", f"{len(retirement_data):,}")
    b.metric("Upcoming retirements", f"{len(upcoming):,}")
    c.metric("Past dates to verify", f"{len(past):,}")
    if not upcoming.empty:
        upcoming["Retirement Year"] = upcoming["_Retirement Date"].dt.year
        yearly = upcoming.groupby("Retirement Year").size().reset_index(name="Employees")
        fig = px.bar(yearly, x="Retirement Year", y="Employees", text="Employees", color="Employees", color_continuous_scale=["#5676C8", "#B18AFF"])
        fig.update_layout(coloraxis_showscale=False, xaxis_title="Year", yaxis_title="Employees")
        show_chart(plotly_layout(fig), "retirement_yearly")
        retirement_cols = ["Location Name", "Employee Code", "Employee Name", "Designation", "Age", "Retirement Date", "Gender"]
        retirement_view = upcoming[retirement_cols].sort_values("Retirement Date")
        st.dataframe(retirement_view, use_container_width=True, hide_index=True)
        st.download_button("Download upcoming retirement report", retirement_view.to_csv(index=False).encode("utf-8-sig"), "HR_Upcoming_Retirement_Report.csv", "text/csv")
    else:
        st.info("No future retirement dates found for the selected records.")
    with st.expander("Past retirement dates — verify records"):
        st.dataframe(past[["Location Name", "Employee Code", "Employee Name", "Designation", "Age", "Retirement Date", "Status"]], use_container_width=True, hide_index=True)

# --------------------------- ATTRITION ---------------------------
with tab_attrition:
    st.subheader("Attrition & employee movement")
    attrition_col_available = df["Attrition"].astype(str).str.strip().ne("").any()
    exit_date_available = df["_Exit Date"].notna().any()
    if attrition_col_available or exit_date_available:
        leaver_flag = is_yes(filtered["Attrition"]) | filtered["_Exit Date"].notna()
        leavers = filtered.loc[leaver_flag].copy()
        current_count = len(active)
        total_for_rate = len(filtered)
        movement_rate = (len(leavers) / total_for_rate * 100) if total_for_rate else 0
        a, b, c = st.columns(3)
        a.metric("Records flagged as leavers", f"{len(leavers):,}")
        b.metric("Current active records", f"{current_count:,}")
        c.metric("Leaver share of uploaded records", f"{movement_rate:.1f}%")
        if not leavers.empty:
            if leavers["_Exit Date"].notna().any():
                leavers["Exit Year"] = leavers["_Exit Date"].dt.year
                trend = leavers.dropna(subset=["_Exit Date"]).groupby("Exit Year").size().reset_index(name="Leavers")
                if not trend.empty:
                    fig = px.bar(trend, x="Exit Year", y="Leavers", text="Leavers", color_discrete_sequence=["#B18AFF"])
                    show_chart(plotly_layout(fig), "attrition_trend")
            st.dataframe(leavers[["Employee Code", "Employee Name", "Location Name", "Designation", "Status", "Exit Date"]], use_container_width=True, hide_index=True)
        st.caption("Leaver share is not a formal annual attrition rate. A valid annual rate requires period-specific leavers and average headcount for that period.")
    else:
        status_summary = filtered[filtered["Status"].ne("")].groupby("Status").size().reset_index(name="Records")
        st.info("A historical attrition rate cannot be calculated from a current employee snapshot alone. Add an Attrition/Resigned field or Exit Date to the source file for employee movement reporting.")
        if not status_summary.empty:
            st.markdown("#### Current status distribution (not an attrition trend)")
            fig = px.pie(status_summary, names="Status", values="Records", hole=.62, color_discrete_sequence=["#78A8FF", "#B18AFF", "#6DD6DE", "#F0B6D5"])
            show_chart(plotly_layout(fig), "attrition_status")

# --------------------------- EMPLOYEE REGISTER ---------------------------
with tab_register:
    st.subheader("Employee register")
    search = st.text_input("Search by employee name, code, location or designation", key="employee_search")
    register = filtered.copy()
    if search.strip():
        mask = register.astype(str).apply(lambda col: col.str.contains(re.escape(search.strip()), case=False, na=False, regex=True)).any(axis=1)
        register = register[mask]
    visible_cols = [c for c in DISPLAY_COLUMNS if c in register.columns and (c != "Department" or register[c].ne("").any())]
    st.caption(f"Displaying {len(register):,} of {len(filtered):,} filtered records")
    st.dataframe(register[visible_cols], use_container_width=True, hide_index=True)
    st.download_button("Export filtered employee register (CSV)", register[visible_cols].to_csv(index=False).encode("utf-8-sig"), "HR_Employee_Register.csv", "text/csv")

# --------------------------- DATA QUALITY & EDIT ---------------------------
with tab_manage:
    st.subheader("Data quality & employee master")
    st.caption("Edits made in this browser session can be exported. They are not written back to GitHub or a permanent database.")
    editable_cols = [c for c in DISPLAY_COLUMNS if c in df.columns and (c != "Department" or df[c].ne("").any())]
    edited = st.data_editor(
        df[editable_cols],
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        key="hr_employee_editor",
        column_config={
            "Age": st.column_config.NumberColumn("Age", min_value=18, max_value=100, step=1),
            "Salary": st.column_config.NumberColumn("Gross salary", min_value=0, format="₹ %.2f"),
        },
    )
    st.download_button("Download updated employee master (CSV)", edited.to_csv(index=False).encode("utf-8-sig"), "HR_Employee_Master_Updated.csv", "text/csv")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Missing employee names", int(edited["Employee Name"].astype(str).str.strip().eq("").sum()))
    q2.metric("Missing locations", int(edited["Location Name"].astype(str).str.strip().eq("").sum()))
    q3.metric("Missing retirement dates", int(pd.to_datetime(edited["Retirement Date"], errors="coerce", dayfirst=True).isna().sum()))
    q4.metric("Missing salary values", int(pd.to_numeric(edited["Salary"], errors="coerce").isna().sum()))
    excel_buffer = io.BytesIO()
    edited.to_excel(excel_buffer, index=False, engine="openpyxl")
    st.download_button("Download updated employee master (Excel)", excel_buffer.getvalue(), "HR_Employee_Master_Updated.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.warning("Employee names, salary, DOB, contact details and other personal data are confidential. Use authentication and role-based access before sharing this application. Do not store employee CSV/XLSX files in a public GitHub repository.")

st.divider()
st.caption("HR Analytics · Workforce Intelligence Platform · Internal management information only")
