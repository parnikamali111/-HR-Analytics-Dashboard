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
.stApp {background:#F3F6FA;color:#203047;}
.block-container {max-width:1600px;padding-top:1.2rem;padding-bottom:2rem;}
[data-testid="stSidebar"] {background:#142B4A;border-right:1px solid #D7E0EB;}
[data-testid="stSidebar"] * {color:#F4F7FB !important;}
[data-testid="stFileUploader"] {background:#203D60;border:1px dashed #8CA8C7;border-radius:12px;padding:8px;}
h1,h2,h3,p,label {color:#203047;}
.hero {background:linear-gradient(110deg,#142B4A 0%,#1E4772 62%,#167D83 100%);
border:1px solid #2D6287;border-radius:16px;padding:21px 25px;margin-bottom:15px;
box-shadow:0 8px 24px rgba(20,43,74,.12);}
.hero .eyebrow {font-size:10px;letter-spacing:2px;color:#A9E5E4;font-weight:800;text-transform:uppercase;}
.hero h1 {font-size:29px;font-weight:800;margin:5px 0 2px;color:#FFFFFF;}
.hero p {margin:0;color:#E0ECF6;font-size:13px;}
.kpi {background:#FFFFFF;border:1px solid #DCE4EE;border-top:3px solid #2F6690;border-radius:12px;
padding:14px 16px;min-height:103px;box-shadow:0 4px 14px rgba(25,48,78,.055);}
.kpi-label {font-size:11px;color:#63748A;font-weight:700;letter-spacing:.5px;text-transform:uppercase;}
.kpi-value {font-size:27px;color:#142B4A;font-weight:800;margin-top:8px;line-height:1.05;}
.kpi-foot {font-size:10px;color:#16817F;margin-top:6px;font-weight:600;}
.panel {background:#FFFFFF;border:1px solid #DCE4EE;border-radius:13px;
padding:13px 15px 8px;box-shadow:0 4px 16px rgba(25,48,78,.045);margin-bottom:12px;}
.panel-title {font-size:14px;font-weight:700;color:#183653;margin-bottom:5px;}
.section-label {font-size:11px;letter-spacing:1.5px;color:#167D83;font-weight:800;text-transform:uppercase;margin:12px 0 8px;}
div[data-testid="stTabs"] button {color:#53677E;font-weight:700;}
div[data-testid="stTabs"] button[aria-selected="true"] {color:#176B8A;border-bottom-color:#168B91;}
.stButton button,.stDownloadButton button {background:#1E5A83;color:#FFFFFF;border:1px solid #1E5A83;border-radius:8px;}
.stButton button:hover,.stDownloadButton button:hover {background:#167D83;color:#FFFFFF;border-color:#167D83;}
[data-testid="stDataFrame"] {background:#FFFFFF !important;border:1px solid #DCE4EE;border-radius:9px;}
[data-testid="stDataFrame"] * {color:#203047 !important;}
.stAlert p {color:#203047 !important;}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {background:#FFFFFF;border-color:#CAD5E2;color:#203047;}
small,.muted {color:#63748A;}
hr {border-color:#DCE4EE;}
</style>
""", unsafe_allow_html=True)

NAVY = "#142B4A"
PLOT = dict(paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
            font=dict(color="#203047",family="Inter",size=13), margin=dict(l=8,r=8,t=28,b=8),
            xaxis=dict(gridcolor="#E7EDF4",zerolinecolor="#D8E1EB",tickfont=dict(color="#344B63",size=12),title_font=dict(color="#203047",size=13)),
            yaxis=dict(gridcolor="#E7EDF4",zerolinecolor="#D8E1EB",tickfont=dict(color="#344B63",size=12),title_font=dict(color="#203047",size=13)))
PALETTE = ["#1F5A94","#168B91","#6C8EBF","#E2A84A","#B66A7A","#6C9B86","#8797A8"]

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
 fig.update_layout(**PLOT,height=height,legend=dict(font=dict(color="#344B63",size=12),bgcolor="rgba(255,255,255,0)"))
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
  f=px.bar(d,x="Employees",y="Branch",orientation="h",color="Employees",color_continuous_scale=["#A9C6DE","#1F5A94"],text="Employees")
  f.update_traces(textposition="outside",textfont=dict(color="#203047",size=12),cliponaxis=False)
  f.update_layout(coloraxis_showscale=False,xaxis_title="Number of employees",yaxis_title="Branch")
  st.plotly_chart(style_fig(f,340),use_container_width=True)
 else:st.info("Map Branch / Location.")
 st.markdown("</div>",unsafe_allow_html=True)
with c2:
 st.markdown('<div class="panel">',unsafe_allow_html=True);panel_title("EMPLOYEES BY DESIGNATION")
 if maps["designation"]!="(Not mapped)" and df[maps["designation"]].notna().any():
  d=df[maps["designation"]].fillna("Not specified").astype(str).value_counts().head(10).reset_index();d.columns=["Designation","Employees"]
  f=px.bar(d,x="Employees",y="Designation",orientation="h",color_discrete_sequence=["#2F75A5"],text="Employees")
  f.update_traces(textposition="outside",textfont=dict(color="#203047",size=12),cliponaxis=False)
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
  ef.update_traces(textposition="outside",textfont=dict(color="#203047",size=12),cliponaxis=False)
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
  f=px.histogram(pd.DataFrame({"Age":age}),x="Age",nbins=15,color_discrete_sequence=["#168B91"])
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
  f=px.bar(slabs,x="Employees",y="Salary slab",orientation="h",color_discrete_sequence=["#6C8EBF"])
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
