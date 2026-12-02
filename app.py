import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import date

st.set_page_config(page_title="RDCC Bank | People Analytics", page_icon="🏦", layout="wide")

# ---------- Power BI-inspired dark navy / teal theme ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:Inter,sans-serif;}
.stApp {background:radial-gradient(circle at 80% 0%,#123d62 0%,#071b32 42%,#061426 100%); color:#edf6ff;}
.block-container {max-width:1600px;padding-top:1.2rem;padding-bottom:2rem;}
[data-testid="stSidebar"] {background:#091a2e;border-right:1px solid #234563;}
[data-testid="stSidebar"] * {color:#e8f3ff !important;}
[data-testid="stFileUploader"] {background:#102c49;border:1px dashed #4e83a9;border-radius:12px;padding:8px;}
h1,h2,h3,p,label {color:#edf6ff;}
.hero {background:linear-gradient(110deg,#0d3155,#075d79 65%,#087d83);border:1px solid #287b91;
border-radius:18px;padding:21px 25px;margin-bottom:15px;box-shadow:0 12px 35px #020c18aa;}
.hero .eyebrow {font-size:10px;letter-spacing:2px;color:#9ee8f0;font-weight:800;text-transform:uppercase;}
.hero h1 {font-size:29px;font-weight:800;margin:5px 0 2px;color:white;}
.hero p {margin:0;color:#c5e4f4;font-size:13px;}
.kpi {background:linear-gradient(145deg,#12385b,#0c2947);border:1px solid #286087;border-radius:14px;
padding:14px 16px;min-height:103px;box-shadow:0 5px 18px #0003;}
.kpi-label {font-size:11px;color:#a9c9df;font-weight:700;letter-spacing:.5px;text-transform:uppercase;}
.kpi-value {font-size:27px;color:white;font-weight:800;margin-top:8px;line-height:1.05;}
.kpi-foot {font-size:10px;color:#70d9d2;margin-top:6px;}
.panel {background:linear-gradient(145deg,#102c49,#0b223c);border:1px solid #244e70;border-radius:15px;
padding:13px 15px 8px;box-shadow:0 6px 22px #0003;margin-bottom:12px;}
.panel-title {font-size:14px;font-weight:700;color:#eaf6ff;margin-bottom:5px;}
.section-label {font-size:11px;letter-spacing:1.5px;color:#65d4d2;font-weight:800;text-transform:uppercase;margin:12px 0 8px;}
div[data-testid="stTabs"] button {color:#b9d5e8;font-weight:700;}
div[data-testid="stTabs"] button[aria-selected="true"] {color:#63e0d6;border-bottom-color:#63e0d6;}
.stButton button,.stDownloadButton button {background:#087d83;color:white;border:1px solid #27b4b0;border-radius:9px;}
.stButton button:hover,.stDownloadButton button:hover {background:#0b9997;color:white;border-color:#7de9df;}
[data-testid="stDataFrame"] * {color:#eaf4ff !important;}
[data-testid="stDataFrame"] {background:#102c49 !important;}
.stAlert p {color:#eaf4ff !important;}
[data-testid="stDataFrame"] {border:1px solid #285273;border-radius:10px;}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {background:#102c49;border-color:#315d7c;color:white;}
small,.muted {color:#9cb9ce;}
hr {border-color:#244661;}
</style>
""", unsafe_allow_html=True)

NAVY = "#0b223c"
PLOT = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#f1f7ff",family="Inter",size=13), margin=dict(l=8,r=8,t=28,b=8),
            xaxis=dict(gridcolor="#315574",zerolinecolor="#315574",tickfont=dict(color="#e8f3ff",size=12),title_font=dict(color="#f1f7ff",size=13)),
            yaxis=dict(gridcolor="#315574",zerolinecolor="#315574",tickfont=dict(color="#e8f3ff",size=12),title_font=dict(color="#f1f7ff",size=13)))
PALETTE = ["#27c6c1","#3398e8","#8b7cf6","#f6b85f","#ed7898","#77c7a5","#a5c8f0"]

ALIASES = {
 "branch":["branch","branchname","location","office","unit","worklocation"],
 "department":["department","dept","division","function"],
 "designation":["designation","post","jobtitle","position","role","cadre"],
 "gender":["gender","sex"], "dob":["dob","dateofbirth","birthdate"],
 "doj":["doj","dateofjoining","joiningdate","datejoined"],
 "retirement":["retirementdate","dateofretirement","retirement","superannuationdate"],
 "salary":["salary","monthlysalary","basicpay","grosssalary","pay","ctc","annualsalary"],
 "employee_id":["employeeid","empid","staffno","employeecode","personnelnumber","id"],
 "employee_name":["employeename","staffname","name","fullname"],
 "status":["status","employeestatus","employmentstatus","activeinactive"],
 "attrition":["attrition","left","exit","resigned","separated"],
 "education":["education","qualification","highestqualification","educationalqualification","degree","educationlevel"]
}
def norm(s): return "".join(ch.lower() for ch in str(s) if ch.isalnum())
def guess_col(cols,key):
 lookup={norm(c):c for c in cols}
 for a in ALIASES[key]:
  if norm(a) in lookup:return lookup[norm(a)]
 for c in cols:
  if any(norm(a) in norm(c) for a in ALIASES[key] if len(a)>3):return c
 return "(Not mapped)"
def dates(s): return pd.to_datetime(s,errors="coerce",dayfirst=True)
def kpi(label,value,foot):
 st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-foot">{foot}</div></div>',unsafe_allow_html=True)
def panel_title(s): st.markdown(f'<div class="panel-title">{s}</div>',unsafe_allow_html=True)
def style_fig(fig,height=300):
 fig.update_layout(**PLOT,height=height,legend=dict(font=dict(color="#f1f7ff",size=12),bgcolor="rgba(0,0,0,0)"))
 fig.update_traces(marker_line_width=0)
 return fig

# Header
st.markdown("""
<div class="hero">
 <div class="eyebrow">RDCC Bank • Human Resources • Workforce intelligence</div>
 <h1>🏦 HR ANALYTICS DASHBOARD</h1>
 <p>People analytics | Manpower strength | Branch performance | Retirement planning | Workforce insights</p>
</div>
""",unsafe_allow_html=True)

with st.sidebar:
 st.markdown("## 👥 DATA CONTROL")
 uploaded=st.file_uploader("Upload manpower file",type=["csv","xlsx","xls"])
 st.caption("CSV / Excel supported")
 st.markdown("---")
 st.markdown("### ⚙️ FIELD MAPPING")

df0=None
if uploaded:
 try:
  if uploaded.name.lower().endswith(".csv"):
   try: df0=pd.read_csv(uploaded)
   except UnicodeDecodeError:
    uploaded.seek(0);df0=pd.read_csv(uploaded,encoding="latin1")
  else: df0=pd.read_excel(uploaded)
 except Exception as e:
  st.error(f"Unable to read file: {e}");st.stop()
elif Path("HR_Dataset.xlsx").exists():
 try: df0=pd.read_excel("HR_Dataset.xlsx")
 except Exception: pass

if df0 is None:
 st.markdown('<div class="panel">',unsafe_allow_html=True)
 st.info("Upload your RDCC Bank manpower CSV or Excel file from the left panel. The dashboard will populate automatically.")
 st.markdown("**Designed dashboard sections**")
 st.write("📊 Executive overview  •  🏢 Branch & designation  •  👥 Gender  •  💰 Salary  •  🎂 Age & retirement  •  📋 Employee register")
 st.markdown("</div>",unsafe_allow_html=True)
 st.stop()
if df0.empty: st.warning("The uploaded file contains no employee rows.");st.stop()

df0.columns=[str(c).strip() for c in df0.columns]
cols=list(df0.columns)
keys=["branch","department","designation","gender","education","dob","doj","retirement","salary","employee_id","employee_name","status","attrition"]
labels=["Branch / Location","Department","Designation","Gender","Education / Qualification","Date of birth","Date of joining","Retirement date","Salary","Employee ID","Employee name","Employee status","Attrition / Exit"]
with st.sidebar:
 maps={}
 for key,label in zip(keys,labels):
  opts=["(Not mapped)"]+cols;guess=guess_col(cols,key)
  maps[key]=st.selectbox(label,opts,index=opts.index(guess) if guess in opts else 0,key="map_"+key)

def series(key,frame):
 c=maps[key]
 return frame[c] if c!="(Not mapped)" and c in frame.columns else pd.Series(index=frame.index,dtype="object")

df=df0.copy()
with st.sidebar:
 st.markdown("---")
 st.markdown("### 🔎 FILTERS")
 for key,label in [("branch","Branch"),("department","Department"),("designation","Designation"),("gender","Gender")]:
  c=maps[key]
  if c!="(Not mapped)":
   values=sorted(df[c].dropna().astype(str).unique().tolist())
   selected=st.multiselect(label,values,default=values,key="filter_"+key)
   df=df[df[c].astype(str).isin(selected)]
 st.caption(f"Source rows: {len(df0):,} | Filtered rows: {len(df):,}")

n=len(df)
# Metrics
active=n
if maps["status"]!="(Not mapped)":
 active=int(series("status",df).astype(str).str.lower().isin(["active","working","present","in service","in-service"]).sum())
branch_count=series("branch",df).nunique() if maps["branch"]!="(Not mapped)" else None
age=pd.Series(dtype=float)
if maps["dob"]!="(Not mapped)":
 dob=dates(series("dob",df));age=((pd.Timestamp(date.today())-dob).dt.days/365.25).dropna()
sal=pd.Series(dtype=float)
if maps["salary"]!="(Not mapped)":
 sal=pd.to_numeric(series("salary",df).astype(str).str.replace(r"[₹,\s]","",regex=True),errors="coerce").dropna()
ret_due=0
if maps["retirement"]!="(Not mapped)":
 rd=dates(series("retirement",df));now=pd.Timestamp(date.today())
 ret_due=int(rd.between(now,now+pd.DateOffset(months=12)).sum())

st.markdown('<div class="section-label">EXECUTIVE OVERVIEW</div>',unsafe_allow_html=True)
m=st.columns(6)
with m[0]:kpi("Employee count",f"{n:,}","Filtered manpower")
with m[1]:kpi("Active employees",f"{active:,}","Status field based" if maps["status"]!="(Not mapped)" else "All filtered records")
with m[2]:kpi("Branches",f"{branch_count:,}" if branch_count is not None else "N/A","Unique locations")
with m[3]:kpi("Average age",f"{age.mean():.1f}" if len(age) else "N/A","Years")
with m[4]:kpi("Average salary",f"₹{sal.mean():,.0f}" if len(sal) else "N/A","Mapped salary values")
with m[5]:kpi("Retirements",f"{ret_due:,}","Next 12 months")

st.markdown('<div class="section-label">WORKFORCE INSIGHTS</div>',unsafe_allow_html=True)
c1,c2,c3=st.columns([1.1,1.1,0.9])
with c1:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("EMPLOYEES BY BRANCH")
 if maps["branch"]!="(Not mapped)" and df[maps["branch"]].notna().any():
  d=df[maps["branch"]].fillna("Not specified").astype(str).value_counts().head(12).sort_values().reset_index()
  d.columns=["Branch","Employees"]
  f=px.bar(d,x="Employees",y="Branch",orientation="h",color="Employees",color_continuous_scale=["#126b91","#31d4cc"],text="Employees")
  f.update_traces(textposition="outside",textfont=dict(color="#ffffff",size=12),cliponaxis=False)
  f.update_layout(coloraxis_showscale=False,xaxis_title="Number of employees",yaxis_title="Branch")
  st.plotly_chart(style_fig(f,340),use_container_width=True)
 else:st.info("Map Branch / Location.")
 st.markdown("</div>",unsafe_allow_html=True)
with c2:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("EMPLOYEES BY DESIGNATION")
 if maps["designation"]!="(Not mapped)" and df[maps["designation"]].notna().any():
  d=df[maps["designation"]].fillna("Not specified").astype(str).value_counts().head(10).reset_index();d.columns=["Designation","Employees"]
  f=px.bar(d,x="Employees",y="Designation",orientation="h",color_discrete_sequence=["#329bdc"],text="Employees")
  f.update_traces(textposition="outside",textfont=dict(color="#ffffff",size=12),cliponaxis=False)
  f.update_layout(yaxis={"categoryorder":"total ascending"},xaxis_title="Number of employees",yaxis_title="Designation")
  st.plotly_chart(style_fig(f,340),use_container_width=True)
 else:st.info("Map Designation.")
 st.markdown("</div>",unsafe_allow_html=True)
with c3:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("GENDER DISTRIBUTION")
 if maps["gender"]!="(Not mapped)" and df[maps["gender"]].notna().any():
  d=df[maps["gender"]].fillna("Not specified").astype(str).value_counts().reset_index();d.columns=["Gender","Employees"]
  f=px.pie(d,names="Gender",values="Employees",hole=.63,color_discrete_sequence=PALETTE)
  st.plotly_chart(style_fig(f,310),use_container_width=True)
 else:st.info("Map Gender.")
 st.markdown("</div>",unsafe_allow_html=True)


# Education analysis — added at executive level
edu_col = maps["education"]
if edu_col != "(Not mapped)" and df[edu_col].notna().any():
 st.markdown('<div class="section-label">EDUCATION & QUALIFICATION PROFILE</div>',unsafe_allow_html=True)
 st.markdown('<div class="panel">',unsafe_allow_html=True)
 panel_title("EMPLOYEES BY EDUCATION / QUALIFICATION")
 ed = df[edu_col].fillna("Not specified").astype(str).value_counts().reset_index()
 ed.columns = ["Education / Qualification","Employees"]
 ed["Share"] = (ed["Employees"] / max(len(df),1) * 100).round(1).astype(str) + "%"
 ec1,ec2 = st.columns([1.1,1])
 with ec1:
  ef = px.bar(ed.sort_values("Employees"),x="Employees",y="Education / Qualification",orientation="h",
               text="Employees",color="Employees",color_continuous_scale=["#176b91","#31d4cc"])
  ef.update_traces(textposition="outside",textfont=dict(color="#ffffff",size=12),cliponaxis=False)
  ef.update_layout(coloraxis_showscale=False, xaxis_title="Number of employees", yaxis_title="")
  st.plotly_chart(style_fig(ef,320),use_container_width=True)
 with ec2:
  st.dataframe(ed.sort_values("Employees",ascending=False),use_container_width=True,hide_index=True,height=320)
 st.markdown("</div>",unsafe_allow_html=True)

c4,c5,c6=st.columns([1,1,1])
with c4:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("DEPARTMENT MIX")
 if maps["department"]!="(Not mapped)" and df[maps["department"]].notna().any():
  d=df[maps["department"]].fillna("Not specified").astype(str).value_counts().reset_index();d.columns=["Department","Employees"]
  f=px.pie(d,names="Department",values="Employees",hole=.55,color_discrete_sequence=PALETTE)
  st.plotly_chart(style_fig(f,290),use_container_width=True)
 else:st.info("Map Department.")
 st.markdown("</div>",unsafe_allow_html=True)
with c5:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("AGE PROFILE")
 if len(age):
  f=px.histogram(pd.DataFrame({"Age":age}),x="Age",nbins=15,color_discrete_sequence=["#24bcb8"])
  st.plotly_chart(style_fig(f,290),use_container_width=True)
 else:st.info("Map Date of birth.")
 st.markdown("</div>",unsafe_allow_html=True)
with c6:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("SALARY SLABS")
 if len(sal):
  bins=[0,25000,50000,75000,100000,float("inf")]
  labels2=["Below ₹25k","₹25k–50k","₹50k–75k","₹75k–1L","Above ₹1L"]
  slabs=pd.cut(sal,bins=bins,labels=labels2,right=False).value_counts().reindex(labels2,fill_value=0).reset_index()
  slabs.columns=["Salary slab","Employees"]
  f=px.bar(slabs,x="Employees",y="Salary slab",orientation="h",color_discrete_sequence=["#8b7cf6"])
  st.plotly_chart(style_fig(f,290),use_container_width=True)
 else:st.info("Map Salary.")
 st.markdown("</div>",unsafe_allow_html=True)

st.markdown('<div class="section-label">DETAILED HR MODULES</div>',unsafe_allow_html=True)
tabs=st.tabs(["🏢 Branch & Designation","👥 Diversity","💰 Compensation","🎂 Retirement Planner","📋 Employee Register"])
with tabs[0]:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("BRANCH-WISE DETAILED MANPOWER")
 if maps["branch"] != "(Not mapped)":
  branch_summary = df.groupby(maps["branch"],dropna=False).size().reset_index(name="Employees")
  branch_summary[maps["branch"]] = branch_summary[maps["branch"]].fillna("Not specified")
  branch_summary = branch_summary.sort_values("Employees",ascending=False)
  branch_summary["Share of filtered workforce"] = (branch_summary["Employees"]/max(n,1)*100).round(1).astype(str)+"%"
  st.dataframe(branch_summary,use_container_width=True,hide_index=True)
  branch_options = branch_summary[maps["branch"]].astype(str).tolist()
  chosen_branch = st.selectbox("Select a branch to see employee-level details",branch_options,key="branch_detail_select")
  branch_rows = df[series("branch",df).astype(str)==str(chosen_branch)].copy()
  st.markdown(f"**{chosen_branch} — {len(branch_rows):,} employees**")
  if maps["designation"] != "(Not mapped)":
   desig_breakdown = branch_rows.groupby(maps["designation"],dropna=False).size().reset_index(name="Employees")
   desig_breakdown[maps["designation"]] = desig_breakdown[maps["designation"]].fillna("Not specified")
   st.markdown("Designation-wise count in selected branch")
   st.dataframe(desig_breakdown.sort_values("Employees",ascending=False),use_container_width=True,hide_index=True)
  show_fields = [maps[k] for k in ["employee_id","employee_name","department","designation","gender","education"] if maps[k] != "(Not mapped)"]
  if show_fields:
   st.markdown("Employee list in selected branch")
   st.dataframe(branch_rows[show_fields],use_container_width=True,hide_index=True,height=300)
 else:
  st.info("Map Branch / Location to enable branch-wise details.")
 st.markdown("</div>",unsafe_allow_html=True)
 a,b=st.columns(2)
 with a:
  st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("BRANCH-WISE MANPOWER")
  if maps["branch"]!="(Not mapped)":
   x=df.groupby(maps["branch"],dropna=False).size().reset_index(name="Employees").sort_values("Employees",ascending=False)
   st.dataframe(x,use_container_width=True,hide_index=True)
  else:st.info("Map Branch.")
  st.markdown("</div>",unsafe_allow_html=True)
 with b:
  st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("DESIGNATION-WISE MANPOWER")
  if maps["designation"]!="(Not mapped)":
   x=df.groupby(maps["designation"],dropna=False).size().reset_index(name="Employees").sort_values("Employees",ascending=False)
   st.dataframe(x,use_container_width=True,hide_index=True)
  else:st.info("Map Designation.")
  st.markdown("</div>",unsafe_allow_html=True)
with tabs[1]:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("GENDER & WORKFORCE DIVERSITY")
 if maps["gender"]!="(Not mapped)":
  st.dataframe(df[maps["gender"]].fillna("Not specified").value_counts().rename_axis("Gender").reset_index(name="Employees"),use_container_width=True,hide_index=True)
 else:st.info("Map Gender.")
 st.markdown("</div>",unsafe_allow_html=True)
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("EDUCATION & QUALIFICATION DETAILS")
 if maps["education"]!="(Not mapped)":
  ed_detail=df[maps["education"]].fillna("Not specified").value_counts().rename_axis("Education / Qualification").reset_index(name="Employees")
  ed_detail["Percentage"]=(ed_detail["Employees"]/max(n,1)*100).round(1).astype(str)+"%"
  st.dataframe(ed_detail,use_container_width=True,hide_index=True)
 else:st.info("Map Education / Qualification in the sidebar.")
 st.markdown("</div>",unsafe_allow_html=True)
with tabs[2]:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("SALARY SUMMARY")
 if len(sal):
  st.write(pd.DataFrame({"Metric":["Average","Median","Minimum","Maximum"],"Amount":[sal.mean(),sal.median(),sal.min(),sal.max()]}).assign(Amount=lambda x:x["Amount"].map(lambda v:f"₹{v:,.2f}")))
 else:st.info("Map Salary.")
 st.markdown("</div>",unsafe_allow_html=True)
with tabs[3]:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("UPCOMING RETIREMENTS — NEXT 12 MONTHS")
 if maps["retirement"]!="(Not mapped)":
  rdates=dates(series("retirement",df));now=pd.Timestamp(date.today())
  due=df.loc[rdates.between(now,now+pd.DateOffset(months=12))].copy()
  due["Retirement date"]=rdates.loc[due.index].dt.strftime("%d-%b-%Y")
  show=[maps[k] for k in ["employee_id","employee_name","branch","designation"] if maps[k]!="(Not mapped)"]+["Retirement date"]
  st.metric("Employees due",len(due));st.dataframe(due[show],use_container_width=True,hide_index=True)
 else:st.info("Map the actual retirement date field. No retirement age is assumed.")
 st.markdown("</div>",unsafe_allow_html=True)
with tabs[4]:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("EMPLOYEE MASTER REGISTER")
 q=st.text_input("Search employee, branch, designation or ID",placeholder="Type to search…")
 view=df.copy()
 if q:
  mask=view.astype(str).apply(lambda x:x.str.contains(q,case=False,na=False)).any(axis=1);view=view[mask]
 st.caption(f"{len(view):,} records")
 st.dataframe(view,use_container_width=True,hide_index=True,height=430)
 st.download_button("⬇ Download filtered register (CSV)",view.to_csv(index=False).encode("utf-8-sig"),"rdcc_employee_register.csv","text/csv")
 st.markdown("</div>",unsafe_allow_html=True)

with st.expander("🧩 Data mapping & data quality"):
 mapping=pd.DataFrame([{"Dashboard field":label,"Mapped source column":maps[key],
                        "Non-empty values":int(df[maps[key]].notna().sum()) if maps[key]!="(Not mapped)" else 0}
                       for key,label in zip(keys,labels)])
 st.dataframe(mapping,use_container_width=True,hide_index=True)
 st.caption("Education insights require an Education / Qualification column. Branch totals and branch-level employee lists are calculated from the uploaded file and current filters. Confirm source records before official HR decisions.")
st.markdown('<hr><div style="text-align:center;color:#7799b3;font-size:11px;">RDCC BANK • HUMAN RESOURCE & MANPOWER ANALYTICS • INTERNAL USE</div>',unsafe_allow_html=True)
