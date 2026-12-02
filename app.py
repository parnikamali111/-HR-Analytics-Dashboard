import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import date

st.set_page_config(
    page_title="RDCC Bank | HR Analytics",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Theme ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f5f7fb; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1500px; }
[data-testid="stSidebar"] { background: #101b35; }
[data-testid="stSidebar"] * { color: #eef3ff !important; }
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] { background: #243252; }
.hero {
  background: linear-gradient(115deg,#101b35 0%,#1d3767 62%,#315d91 100%);
  padding: 27px 30px; border-radius: 20px; color: white; margin-bottom: 20px;
  box-shadow: 0 12px 30px rgba(20,42,80,.14);
}
.hero h1 { font-family: 'Manrope',sans-serif; font-size: 29px; margin: 0; color: white; }
.hero p { margin: 7px 0 0; color: #d5e2f7; font-size: 14px; }
.eyebrow { color:#9fc4ff; text-transform:uppercase; letter-spacing:2px; font-size:10px; font-weight:700; margin-bottom:8px; }
.metric-card {
 background:white; border:1px solid #e7ebf3; border-radius:16px; padding:17px 18px;
 box-shadow:0 4px 15px rgba(24,42,75,.045); min-height:112px;
}
.metric-label { color:#748098; font-size:12px; font-weight:600; margin-bottom:9px; }
.metric-value { color:#152443; font-family:'Manrope',sans-serif; font-size:27px; font-weight:800; line-height:1.1; }
.metric-note { color:#8792a7; font-size:11px; margin-top:7px; }
.section-head { color:#172747; font-family:'Manrope',sans-serif; font-size:19px; font-weight:800; margin:8px 0 12px; }
.panel { background:white; border:1px solid #e7ebf3; border-radius:16px; padding:17px; }
.small-muted { color:#8792a7; font-size:12px; }
div[data-testid="stTabs"] button { font-weight:600; }
.stDownloadButton button { border-radius:10px; }
</style>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def norm(s):
    return "".join(ch.lower() for ch in str(s) if ch.isalnum())

ALIASES = {
    "branch": ["branch", "branchname", "location", "office", "unit", "place", "worklocation"],
    "designation": ["designation", "post", "jobtitle", "position", "role", "cadre"],
    "department": ["department", "dept", "division", "function"],
    "gender": ["gender", "sex"],
    "dob": ["dob", "dateofbirth", "birthdate"],
    "doj": ["doj", "dateofjoining", "joiningdate", "datejoined"],
    "retirement": ["retirementdate", "dateofretirement", "retirement", "superannuationdate"],
    "salary": ["salary", "monthlysalary", "basicpay", "grosssalary", "pay", "ctc", "annualsalary"],
    "employee_id": ["employeeid", "empid", "staffno", "employeecode", "personnelnumber", "id"],
    "employee_name": ["employeename", "staffname", "name", "fullname"],
    "status": ["status", "employeestatus", "employmentstatus", "activeinactive"],
    "attrition": ["attrition", "left", "exit", "resigned", "separated"],
}

def guess_col(columns, key):
    lookup = {norm(c): c for c in columns}
    for alias in ALIASES[key]:
        if norm(alias) in lookup:
            return lookup[norm(alias)]
    for c in columns:
        if any(norm(alias) in norm(c) for alias in ALIASES[key] if len(alias) > 3):
            return c
    return "(Not mapped)"

def read_upload(file):
    if file is None:
        return None
    suffix = Path(file.name).suffix.lower()
    if suffix == ".csv":
        try:
            return pd.read_csv(file)
        except UnicodeDecodeError:
            file.seek(0)
            return pd.read_csv(file, encoding="latin1")
    return pd.read_excel(file)

def clean_date(series):
    return pd.to_datetime(series, errors="coerce", dayfirst=True)

def safe_count(df, col):
    if col != "(Not mapped)" and col in df.columns:
        return int(df[col].notna().sum())
    return 0

def metric(label, value, note="Based on current filters"):
    st.markdown(f"""<div class="metric-card">
      <div class="metric-label">{label}</div><div class="metric-value">{value}</div>
      <div class="metric-note">{note}</div></div>""", unsafe_allow_html=True)

# ---------- Header ----------
st.markdown("""
<div class="hero">
 <div class="eyebrow">People intelligence • workforce planning</div>
 <h1>🏦 RDCC Bank | HR Analytics Dashboard</h1>
 <p>Transforming manpower data into clear workforce insights and better HR decisions.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 👥 Workforce data")
    uploaded = st.file_uploader("Upload manpower data", type=["csv", "xlsx", "xls"])
    st.caption("Your data is processed by this Streamlit app. Use only authorised employee information.")
    st.markdown("---")
    st.markdown("### 🎛️ Dashboard filters")

# Load file or optional sample prompt
df_raw = None
if uploaded:
    try:
        df_raw = read_upload(uploaded)
    except Exception as e:
        st.error(f"Could not read the uploaded file: {e}")
        st.stop()
elif Path("HR_Dataset.xlsx").exists():
    try:
        df_raw = pd.read_excel("HR_Dataset.xlsx")
    except Exception:
        pass

if df_raw is None:
    st.info("👋 Upload your RDCC Bank manpower CSV/Excel file from the left panel to populate the dashboard.")
    st.markdown("### What this dashboard includes")
    c1,c2,c3 = st.columns(3)
    with c1:
        st.markdown('<div class="panel"><h3>📊 Workforce overview</h3><p class="small-muted">Employee strength, branches, designations and data coverage.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="panel"><h3>🎂 Retirement planning</h3><p class="small-muted">Upcoming retirements and age profile, where date of birth is available.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="panel"><h3>📁 Employee register</h3><p class="small-muted">Search, filter and export the employee register.</p></div>', unsafe_allow_html=True)
    st.stop()

if df_raw.empty:
    st.warning("The uploaded file has no rows.")
    st.stop()

df_raw.columns = [str(c).strip() for c in df_raw.columns]
columns = list(df_raw.columns)

with st.sidebar:
    st.markdown("### 🧭 Match your Excel columns")
    st.caption("Automatic matching is provided. Change any field if your column names are different.")
    mappings = {}
    for key, label in [
        ("branch","Branch / Location"), ("designation","Designation / Post"),
        ("department","Department"), ("gender","Gender"), ("dob","Date of birth"),
        ("doj","Date of joining"), ("retirement","Retirement date"),
        ("salary","Salary"), ("employee_id","Employee ID"), ("employee_name","Employee name"),
        ("status","Employee status"), ("attrition","Attrition / Exit"),
    ]:
        options = ["(Not mapped)"] + columns
        default = guess_col(columns, key)
        index = options.index(default) if default in options else 0
        mappings[key] = st.selectbox(label, options, index=index, key=f"map_{key}")

    st.markdown("---")
    st.caption(f"📄 {len(df_raw):,} rows • {len(df_raw.columns)} columns")

# Filter source rows
df = df_raw.copy()
def get_series(key):
    col = mappings[key]
    return df[col] if col != "(Not mapped)" and col in df.columns else pd.Series([None]*len(df), index=df.index)

branch_s = get_series("branch")
designation_s = get_series("designation")
department_s = get_series("department")

with st.sidebar:
    if mappings["branch"] != "(Not mapped)":
        vals = sorted(branch_s.dropna().astype(str).unique().tolist())
        selected_branches = st.multiselect("Branch", vals, default=vals, key="filter_branches")
        df = df[branch_s.astype(str).isin(selected_branches)]
    if mappings["department"] != "(Not mapped)":
        vals = sorted(department_s.dropna().astype(str).unique().tolist())
        selected_depts = st.multiselect("Department", vals, default=vals, key="filter_depts")
        df = df[get_series("department").astype(str).isin(selected_depts)]
    if mappings["designation"] != "(Not mapped)":
        vals = sorted(get_series("designation").dropna().astype(str).unique().tolist())
        selected_designations = st.multiselect("Designation", vals, default=vals, key="filter_designations")
        df = df[get_series("designation").astype(str).isin(selected_designations)]
    if st.button("↺ Reset filters", use_container_width=True):
        for k in ["filter_branches","filter_depts","filter_designations"]:
            st.session_state.pop(k, None)
        st.rerun()

# Recompute after filters
n = len(df)
branch_col = mappings["branch"]
dept_col = mappings["department"]
desig_col = mappings["designation"]
gender_col = mappings["gender"]
salary_col = mappings["salary"]
dob_col = mappings["dob"]
ret_col = mappings["retirement"]

ages = pd.Series(dtype=float)
if dob_col != "(Not mapped)":
    dob = clean_date(df[dob_col])
    ages = ((pd.Timestamp(date.today()) - dob).dt.days / 365.25).dropna()
avg_age = f"{ages.mean():.1f} yrs" if len(ages) else "N/A"

salary = pd.to_numeric(df[salary_col].astype(str).str.replace(r"[₹,\s]", "", regex=True), errors="coerce") if salary_col != "(Not mapped)" else pd.Series(dtype=float)
avg_salary = f"₹{salary.mean():,.0f}" if salary.notna().any() else "N/A"

retire_12 = 0
if ret_col != "(Not mapped)":
    retirement_dates = clean_date(df[ret_col])
    today = pd.Timestamp(date.today())
    retire_12 = int(retirement_dates.between(today, today + pd.DateOffset(months=12)).sum())
elif dob_col != "(Not mapped)":
    # Common Indian retirement age is not assumed; require an actual retirement date.
    retire_12 = 0

active_count = n
if mappings["status"] != "(Not mapped)":
    status_vals = get_series("status").astype(str).str.lower()
    active_count = int(status_vals.isin(["active","working","present","in service","in-service"]).sum())

# KPI strip
kpis = st.columns(5)
with kpis[0]: metric("EMPLOYEE RECORDS", f"{n:,}", "Rows after filters")
with kpis[1]: metric("ACTIVE EMPLOYEES", f"{active_count:,}", "Based on status mapping" if mappings["status"] != "(Not mapped)" else "All filtered records")
with kpis[2]: metric("BRANCHES / LOCATIONS", f"{df[branch_col].nunique(dropna=True):,}" if branch_col != "(Not mapped)" else "N/A")
with kpis[3]: metric("AVERAGE AGE", avg_age, "Calculated from date of birth")
with kpis[4]: metric("RETIREMENTS • 12 MONTHS", f"{retire_12:,}", "Requires retirement date column")

st.markdown('<div class="section-head">📈 Workforce overview</div>', unsafe_allow_html=True)
left, right = st.columns(2)
with left:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Employees by branch / location**")
    if branch_col != "(Not mapped)" and df[branch_col].notna().any():
        chart = df[branch_col].fillna("Not specified").astype(str).value_counts().head(18).reset_index()
        chart.columns = ["Branch","Employees"]
        fig = px.bar(chart.sort_values("Employees"), x="Employees", y="Branch", orientation="h",
                     color="Employees", color_continuous_scale=["#b9d7f5","#24558b"])
        fig.update_layout(height=360, margin=dict(l=5,r=5,t=10,b=5), coloraxis_showscale=False,
                          paper_bgcolor="white", plot_bgcolor="white")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Map a Branch / Location column to see this chart.")
    st.markdown('</div>', unsafe_allow_html=True)
with right:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Employees by designation**")
    if desig_col != "(Not mapped)" and df[desig_col].notna().any():
        chart = df[desig_col].fillna("Not specified").astype(str).value_counts().head(12).reset_index()
        chart.columns = ["Designation","Employees"]
        fig = px.bar(chart, x="Employees", y="Designation", orientation="h",
                     color_discrete_sequence=["#3976b9"])
        fig.update_layout(height=360, margin=dict(l=5,r=5,t=10,b=5), yaxis={"categoryorder":"total ascending"},
                          paper_bgcolor="white", plot_bgcolor="white")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Map a Designation / Post column to see this chart.")
    st.markdown('</div>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏢 Branch & Department", "👥 Diversity", "💰 Salary & Age", "🎂 Retirement", "📋 Employee Register"
])

with tab1:
    a,b = st.columns(2)
    with a:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Department-wise employee strength**")
        if dept_col != "(Not mapped)" and df[dept_col].notna().any():
            d = df[dept_col].fillna("Not specified").astype(str).value_counts().reset_index()
            d.columns = ["Department","Employees"]
            fig = px.pie(d, names="Department", values="Employees", hole=.58,
                         color_discrete_sequence=px.colors.qualitative.Safe)
            fig.update_layout(height=390, margin=dict(t=10,b=10,l=5,r=5), legend_title="")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Map a Department column to view this analysis.")
        st.markdown('</div>', unsafe_allow_html=True)
    with b:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Branch summary**")
        if branch_col != "(Not mapped)":
            summary = df.groupby(branch_col, dropna=False).size().reset_index(name="Employees").sort_values("Employees", ascending=False)
            st.dataframe(summary, use_container_width=True, hide_index=True, height=350)
        else: st.info("Map a Branch / Location column to view the summary.")
        st.markdown('</div>', unsafe_allow_html=True)

with tab2:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Gender distribution**")
    if gender_col != "(Not mapped)" and df[gender_col].notna().any():
        g = df[gender_col].fillna("Not specified").astype(str).value_counts().reset_index()
        g.columns = ["Gender","Employees"]
        x,y = st.columns([1,1])
        with x:
            fig = px.pie(g, names="Gender", values="Employees", hole=.6,
                         color_discrete_sequence=["#386cb0","#e58a9b","#8c9db6","#c6ceda"])
            fig.update_layout(height=360, margin=dict(t=10,b=10,l=5,r=5))
            st.plotly_chart(fig, use_container_width=True)
        with y:
            st.dataframe(g, use_container_width=True, hide_index=True)
    else:
        st.info("Map a Gender column to view workforce diversity. No gender values are assumed.")
    st.markdown('</div>', unsafe_allow_html=True)

with tab3:
    x,y = st.columns(2)
    with x:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Salary distribution**")
        if salary_col != "(Not mapped)" and salary.notna().any():
            fig = px.histogram(pd.DataFrame({"Salary":salary.dropna()}), x="Salary", nbins=25,
                               color_discrete_sequence=["#3976b9"])
            fig.update_layout(height=350, margin=dict(t=10,b=10,l=5,r=5), xaxis_title="Salary (numeric)")
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Average: ₹{salary.mean():,.0f} • Median: ₹{salary.median():,.0f}")
        else: st.info("Map a numeric Salary column to view salary insights.")
        st.markdown('</div>', unsafe_allow_html=True)
    with y:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("**Employee age distribution**")
        if len(ages):
            fig = px.histogram(pd.DataFrame({"Age":ages}), x="Age", nbins=18,
                               color_discrete_sequence=["#5c9b91"])
            fig.update_layout(height=350, margin=dict(t=10,b=10,l=5,r=5), xaxis_title="Age (years)")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Map Date of birth to calculate age.")
        st.markdown('</div>', unsafe_allow_html=True)

with tab4:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Retirement planning – next 12 months**")
    if ret_col != "(Not mapped)":
        rd = clean_date(df[ret_col])
        today = pd.Timestamp(date.today())
        upcoming = df.loc[rd.between(today, today + pd.DateOffset(months=12))].copy()
        upcoming["Retirement date"] = rd.loc[upcoming.index].dt.strftime("%d-%b-%Y")
        display_cols = [c for c in [mappings["employee_id"], mappings["employee_name"], branch_col, desig_col, "Retirement date"] if c != "(Not mapped)" and c in upcoming.columns]
        if len(upcoming):
            st.metric("Employees due to retire", len(upcoming))
            st.dataframe(upcoming[display_cols], use_container_width=True, hide_index=True)
        else:
            st.success("No retirement dates found in the next 12 months for the current filters.")
    else:
        st.info("Map an actual Retirement date column to enable retirement planning. The dashboard does not assume a retirement age.")
    st.markdown('</div>', unsafe_allow_html=True)

with tab5:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Searchable employee register**")
    search = st.text_input("Search employee register", placeholder="Search name, employee ID, branch, designation…")
    register = df.copy()
    if search:
        mask = register.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
        register = register[mask]
    st.caption(f"{len(register):,} matching records")
    st.dataframe(register, use_container_width=True, hide_index=True, height=470)
    csv_bytes = register.to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇️ Download filtered employee register (CSV)", csv_bytes,
                       file_name="rdcc_filtered_employee_register.csv", mime="text/csv")
    st.markdown('</div>', unsafe_allow_html=True)

# Data quality footer
st.markdown("---")
with st.expander("🔎 Data quality & mapped fields"):
    mapping_df = pd.DataFrame([{"Dashboard field":k.replace("_"," ").title(),
                                "Source column":v,
                                "Non-empty values":safe_count(df,v)} for k,v in mappings.items()])
    st.dataframe(mapping_df, use_container_width=True, hide_index=True)
    st.caption("Dashboard figures reflect the current filters and uploaded file. Verify source records before official HR, payroll, promotion or retirement decisions.")
st.markdown('<p class="small-muted" style="text-align:center;padding-top:12px;">RDCC Bank • HR Analytics • Internal management information</p>', unsafe_allow_html=True)
