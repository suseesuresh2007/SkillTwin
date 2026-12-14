from pathlib import Path
import re
import joblib
import pandas as pd
import streamlit as st
import plotly.express as px

import skilltwin_ui as ui

st.set_page_config(page_title="SkillTwin AI | Career DNA", page_icon="🧬", layout="wide",
                   initial_sidebar_state="collapsed")
ui.inject_theme()

BASE = Path(__file__).resolve().parent
DATA = BASE / "datasets"
MODELS = BASE / "SkillTwin_AI_Results"
SOC = "O*NET-SOC Code"
WEIGHTS = {"ESSENTIAL": 1.30, "TRANSFERABLE": 1.15, "SOFTWARE": 0.90, "KNOWLEDGE": 1.20, "ACTIVITY": 1.10}
TOP_GAPS = 5

ALIASES = {
    "problem solving": [("ESSENTIAL","Complex Problem Solving"),("ACTIVITY","Making Decisions and Solving Problems")],
    "sql": [("SOFTWARE","Data Base User Interface and Query Software"),("SOFTWARE","Data Base Management System Software")],
    "communication": [("ESSENTIAL","Active Listening"),("ESSENTIAL","Speaking"),("ESSENTIAL","Writing")],
    "data analysis": [("ACTIVITY","Analyzing Data or Information"),("ESSENTIAL","Systems Analysis"),("ESSENTIAL","Operations Analysis")],
    "mathematics": [("KNOWLEDGE","Mathematics")], "biology": [("KNOWLEDGE","Biology")],
    "chemistry": [("KNOWLEDGE","Chemistry")], "physics": [("KNOWLEDGE","Physics")],
    "engineering": [("KNOWLEDGE","Engineering and Technology")],
    "engineering design": [("KNOWLEDGE","Engineering and Technology")],
    "research": [("ACTIVITY","Getting Information"),("ACTIVITY","Analyzing Data or Information"),("ACTIVITY","Updating and Using Relevant Knowledge")],
    "investigation": [("ACTIVITY","Getting Information"),("ACTIVITY","Identifying Objects, Actions, and Events")],
    "critical thinking": [("ESSENTIAL","Critical Thinking")],
    "reading comprehension": [("ESSENTIAL","Reading Comprehension")],
    "active learning": [("ESSENTIAL","Active Learning")],
    "medicine": [("KNOWLEDGE","Medicine and Dentistry")],
    "computer science": [("KNOWLEDGE","Computers and Electronics")],
}

FILES = {
    "occupation":"occupation_data.csv","essential":"essential_skills.csv",
    "transferable":"transferable_skills.csv","software":"software_skills.csv",
    "related":"related_occupations.csv","knowledge":"knowledge.csv",
    "activities":"work_activities.csv"
}
PKLS = {
    "model":"skilltwin_best_model.pkl","weights":"skilltwin_dimension_weights.pkl",
    "feature_names":"skilltwin_feature_names.pkl","occupation_profiles":"skilltwin_occupation_profiles.pkl",
    "scaler":"skilltwin_profile_scaler.pkl","recommendation_profiles":"skilltwin_recommendation_profiles.pkl"
}

# --------------------------------------------------------------------------
# Recommendation engine (unchanged)
# --------------------------------------------------------------------------
def norm(x):
    return re.sub(r"[^a-z0-9]+"," ",str(x).lower()).strip()

def clean_soc(s):
    return s.astype(str).str.strip().str.replace(r"\s+","",regex=True)

def scale_features(df,prefix):
    required=[SOC,"Element Name","Scale ID","Data Value"]
    missing=[c for c in required if c not in df.columns]
    if missing: raise ValueError(f"{prefix} dataset missing columns: {missing}")
    t=df[required].copy()
    t["Data Value"]=pd.to_numeric(t["Data Value"],errors="coerce").fillna(0)
    t["Scale ID"]=t["Scale ID"].astype(str).str.upper()
    t=t[t["Scale ID"].isin(["IM","LV"])]
    p=t.pivot_table(index=SOC,columns=["Scale ID","Element Name"],values="Data Value",aggfunc="mean",fill_value=0)
    p.columns=[f"{prefix}_{s}__{e}" for s,e in p.columns]
    return p

def software_features(df):
    p=df[[SOC,"Element Name"]].pivot_table(index=SOC,columns="Element Name",aggfunc="size",fill_value=0)
    p.columns=[f"SOFTWARE__{e}" for e in p.columns]
    return p

@st.cache_resource(show_spinner="Loading O*NET datasets and SkillTwin artifacts...")
def load_all():
    missing=[str(DATA/f) for f in FILES.values() if not (DATA/f).exists()]
    missing += [str(MODELS/f) for f in PKLS.values() if not (MODELS/f).exists()]
    if missing: raise FileNotFoundError("Missing files:\n"+"\n".join(missing))
    d={k:pd.read_csv(DATA/f) for k,f in FILES.items()}
    for df in d.values():
        if SOC in df.columns: df[SOC]=clean_soc(df[SOC])
    occ=d["occupation"].copy()
    occ["Title"]=occ["Title"].astype(str).str.strip()
    occ["Description"]=occ["Description"].fillna("").astype(str)
    for df in [d["essential"],d["transferable"],d["software"],d["knowledge"],d["activities"]]:
        for c in ["Element Name","Scale ID","Workplace Example"]:
            if c in df.columns: df[c]=df[c].astype(str).str.strip()
    blocks={
        "ESSENTIAL":scale_features(d["essential"],"ESSENTIAL"),
        "TRANSFERABLE":scale_features(d["transferable"],"TRANSFERABLE"),
        "SOFTWARE":software_features(d["software"]),
        "KNOWLEDGE":scale_features(d["knowledge"][d["knowledge"]["Scale ID"].astype(str).str.upper()=="IM"],"KNOWLEDGE"),
        "ACTIVITY":scale_features(d["activities"][d["activities"]["Scale ID"].astype(str).str.upper()=="IM"],"ACTIVITY")
    }
    a={k:joblib.load(MODELS/f) for k,f in PKLS.items()}
    names=list(a["feature_names"])
    raw=a["occupation_profiles"]
    scaled=a["recommendation_profiles"]
    if not isinstance(raw,pd.DataFrame) or not isinstance(scaled,pd.DataFrame):
        raise TypeError("Occupation profile artifacts must be pandas DataFrames.")
    if list(raw.columns)!=names or list(scaled.columns)!=names:
        raise ValueError("Saved feature names do not match the saved profile columns.")
    raw=raw.copy(); scaled=scaled.copy()
    raw.index=clean_soc(pd.Series(raw.index)).values
    scaled.index=clean_soc(pd.Series(scaled.index)).values
    base=occ[[SOC,"Title","Description"]].drop_duplicates(SOC).set_index(SOC)
    profiles=base.reindex(raw.index).join(raw,how="inner").dropna(subset=["Title"])
    scaled=scaled.reindex(profiles.index)
    if profiles.empty or not profiles.index.equals(scaled.index):
        raise ValueError("Could not align saved occupation profiles with occupation_data.csv.")
    cats={}
    for dim,df in blocks.items():
        cats[dim]={c.split("__",1)[1] for c in df.columns if "__" in c}
    lookup={}
    for dim,values in cats.items():
        for category in values: lookup.setdefault(norm(category),[]).append((dim,category))
    sw_lookup={}
    sw=d["software"]
    if "Workplace Example" in sw.columns:
        for _,r in sw[["Element Name","Workplace Example"]].dropna().iterrows():
            key=norm(r["Workplace Example"])
            if key: sw_lookup.setdefault(key,set()).add(("SOFTWARE",str(r["Element Name"]).strip()))
    return {"data":d,"artifacts":a,"profiles":profiles,"X":scaled,"categories":cats,"lookup":lookup,"software_lookup":sw_lookup}

def match_skill(skill,p):
    key=norm(skill); matches=set(); evidence=[]
    direct=p["lookup"].get(key,[])
    if direct:
        for dim,cat in direct:
            matches.add((dim,cat)); evidence.append({"Input Skill":skill,"Matched Category":cat,"Dimension":dim,"Match Type":"Exact O*NET category"})
    else:
        for dim,cat in ALIASES.get(key,[]):
            if cat in p["categories"].get(dim,set()):
                matches.add((dim,cat)); evidence.append({"Input Skill":skill,"Matched Category":cat,"Dimension":dim,"Match Type":"Explicit skill mapping"})
    for dim,cat in p["software_lookup"].get(key,set()):
        if cat in p["categories"].get("SOFTWARE",set()):
            matches.add((dim,cat)); evidence.append({"Input Skill":skill,"Matched Category":cat,"Dimension":dim,"Match Type":"Exact software workplace example"})
    return matches,evidence

def soc_family(code):
    m=re.match(r"^(\d{2})-",str(code))
    return m.group(1) if m else None

def recommend(skills,p,top_n):
    X=p["X"]; profiles=p["profiles"]
    matched={d:set() for d in WEIGHTS}; evidence=[]; unmatched=[]
    for skill in skills:
        pairs,ev=match_skill(skill,p)
        if not pairs: unmatched.append(skill)
        for d,c in pairs: matched[d].add(c)
        evidence.extend(ev)
    if not any(matched.values()):
        raise ValueError("None of the inputs matched. Try exact O*NET category names or a supported alias.")
    dims={}; active={}
    for d,cats in matched.items():
        if not cats: continue
        vals=[]
        for cat in sorted(cats):
            cols=[c for c in X.columns if c.startswith(d+"_") and c.split("__",1)[-1]==cat]
            if cols: vals.append(X[cols].mean(axis=1))
        if vals:
            dims[d]=pd.concat(vals,axis=1).mean(axis=1).clip(0,1); active[d]=WEIGHTS[d]
    if not dims: raise ValueError("No valid O*NET categories were available for scoring.")
    total=sum(active.values())
    overall=sum(dims[d]*active[d] for d in dims)/total
    rec=profiles[["Title","Description"]].copy()
    rec["SOC Code"]=rec.index
    rec["Skill Relevance Alignment (%)"]=overall.reindex(rec.index)*100
    for d,s in dims.items(): rec[f"{d.title()} Alignment (%)"]=s.reindex(rec.index)*100
    rec["SOC Family"]=[soc_family(x) for x in rec.index]
    rec=rec.sort_values("Skill Relevance Alignment (%)",ascending=False)
    chosen=[]; counts={}
    for _,row in rec.iterrows():
        fam=row["SOC Family"]
        if fam is None or counts.get(fam,0)>=2: continue
        chosen.append(row); counts[fam]=counts.get(fam,0)+1
        if len(chosen)>=top_n: break
    rec=pd.DataFrame(chosen).reset_index(drop=True)
    if rec.empty: raise ValueError("No recommendations could be generated.")
    gaps=[]; matched_pairs={(d,c) for d,cs in matched.items() for c in cs}
    for _,career in rec.head(5).iterrows():
        code=career["SOC Code"]
        if code not in X.index: continue
        row=X.loc[code]; candidates=[]
        for d in WEIGHTS:
            for col in X.columns:
                if not col.startswith(d+"_"): continue
                cat=col.split("__",1)[-1]
                if (d,cat) not in matched_pairs:
                    candidates.append({"Career":career["Title"],"SOC Code":code,"Dimension":d.title(),"Potential Skill Gap":cat,"Normalized Occupational Relevance":float(row[col])})
        candidates.sort(key=lambda x:x["Normalized Occupational Relevance"],reverse=True)
        seen=set()
        for item in candidates:
            key=(item["Dimension"],item["Potential Skill Gap"])
            if key in seen: continue
            seen.add(key); gaps.append(item)
            if len(seen)>=TOP_GAPS: break
    related=p["data"]["related"].copy()
    pathways=pd.DataFrame()
    required=[SOC,"Related O*NET-SOC Code","Related Title"]
    if all(c in related.columns for c in required):
        pathways=related[related[SOC].isin(rec["SOC Code"])].copy()
        if "Index" in pathways:
            pathways["Index"]=pd.to_numeric(pathways["Index"],errors="coerce")
            pathways=pathways.sort_values("Index",na_position="last")
        pathways=pathways.drop_duplicates(subset=[SOC,"Related O*NET-SOC Code"]).head(8)
    return {"recommendations":rec,"skill_gaps":pd.DataFrame(gaps),"related_pathways":pathways,
            "matched_skills":pd.DataFrame(evidence),"unmatched_skills":unmatched,
            "input_coverage":(len(skills)-len(unmatched))/len(skills)*100 if skills else 0}

# --------------------------------------------------------------------------
# Interface helpers (read-only use of engine outputs)
# --------------------------------------------------------------------------
DIM_ORDER = ["Essential", "Transferable", "Software", "Knowledge", "Activity"]
DIM_INFO = [
    ("Essential", "Core workplace skills"), ("Transferable", "Cross-role skills"),
    ("Software", "Workplace software"), ("Knowledge", "Subject knowledge"), ("Activity", "Work activities"),
]
PRESETS = {
    "Technology": ["sql", "computer science", "data analysis", "problem solving", "critical thinking", "mathematics"],
    "Healthcare": ["medicine", "biology", "communication", "active learning", "critical thinking", "reading comprehension"],
    "Science": ["biology", "chemistry", "physics", "research", "mathematics", "data analysis"],
    "Engineering": ["engineering", "engineering design", "physics", "mathematics", "problem solving", "critical thinking"],
    "Business": ["communication", "data analysis", "critical thinking", "problem solving", "mathematics", "research"],
    "Education": ["communication", "reading comprehension", "active learning", "critical thinking", "research"],
}

def add_preset(keys):
    current = st.session_state.get("skill_picker", [])
    st.session_state["skill_picker"] = list(dict.fromkeys(list(current) + list(keys)))

@st.cache_resource(show_spinner=False)
def build_options(_p):
    categories = {c for values in _p["categories"].values() for c in values}
    base = sorted(categories | set(ALIASES), key=str.lower)
    taken = set(_p["lookup"]) | set(ALIASES)
    software = sorted(k for k in _p["software_lookup"] if k not in taken)
    return base + software

def dim_values(row):
    out = {}
    for d in DIM_ORDER:
        v = row.get(f"{d} Alignment (%)")
        out[d] = None if v is None or pd.isna(v) else float(v)
    return out

def skill_strength(result, p):
    """Relevance of each matched input to the top-ranked career (display only)."""
    rec, ev, X = result["recommendations"], result["matched_skills"], p["X"]
    if rec.empty or ev.empty:
        return {}
    code = rec.iloc[0]["SOC Code"]
    if code not in X.index:
        return {}
    out = {}
    for skill, g in ev.groupby("Input Skill"):
        vals = []
        for _, r in g.iterrows():
            cols = [c for c in X.columns if c.startswith(r["Dimension"] + "_") and c.split("__", 1)[-1] == r["Matched Category"]]
            if cols:
                vals.append(float(X.loc[code, cols].mean()))
        if vals:
            out[skill] = sum(vals) / len(vals) * 100
    return out

# --------------------------------------------------------------------------
# Load
# --------------------------------------------------------------------------
try:
    project = load_all()
except Exception as e:
    st.error("SkillTwin AI could not load its files.")
    st.code(str(e))
    st.info("Check that datasets/ and SkillTwin_AI_Results/ are beside app.py and filenames are exact.")
    st.stop()

# --------------------------------------------------------------------------
# Page
# --------------------------------------------------------------------------
ui.anchor("overview")
ui.render_topbar([("Overview", "overview"), ("Discover", "discover"), ("Results", "results"),
                  ("Insights", "insights"), ("Pathways", "pathways"), ("About", "about")])
ui.render_hero(640)
ui.cta("Start sequencing", "discover")
st.write("")

t1, t2, t3 = st.columns(3)
with t1: ui.metric_tile(f"{len(project['profiles']):,}", "Occupation profiles")
with t2: ui.metric_tile(f"{len(project['X'].columns):,}", "O*NET features")
with t3: ui.metric_tile("5", "Skill dimensions")

ui.section_header("Five dimensions, one profile",
                  "Your inputs are matched to O*NET categories and scored across five occupational dimensions.")
for col, (name, desc) in zip(st.columns(5), DIM_INFO):
    col.markdown(f"<div class='st-card'><h4>{name}</h4><p style='color:#8f94c4;font-size:.92rem;margin:0'>{desc}</p></div>",
                 unsafe_allow_html=True)

# ---- Discover ------------------------------------------------------------
ui.anchor("discover")
ui.section_header("Build your skill sequence",
                  "Start from an industry preset or search every O*NET category, alias and workplace software name.",
                  tag="Discover careers")
options = build_options(project)
with st.container(border=True):
    st.markdown("**Quick-pick an industry**")
    for col, (name, keys) in zip(st.columns(len(PRESETS)), PRESETS.items()):
        col.button(name, key=f"preset_{name}", on_click=add_preset, args=(keys,), use_container_width=True)
    skills = st.multiselect("Search and select your skills, knowledge, software and activities", options,
                            key="skill_picker", placeholder="Try python, communication, biology, sql...")
    c1, c2 = st.columns([2, 1])
    custom = c1.text_input("Add one more skill or exact software workplace example", key="custom_skill",
                           placeholder="Enter a skill")
    top_n = c2.slider("Number of recommendations", 5, 15, 10)
    go_clicked = st.button("Generate my Career DNA", use_container_width=True, type="primary")

if go_clicked:
    chosen = list(dict.fromkeys(skills + ([custom.strip()] if custom.strip() else [])))
    if not chosen:
        st.warning("Select at least one skill first.")
    else:
        slot = st.empty()
        with slot:
            ui.render_dna_loader("Sequencing your skill profile")
        try:
            st.session_state["st_results"] = recommend(chosen, project, top_n)
            st.session_state["st_inputs"] = chosen
        except Exception as e:
            st.error(str(e))
        finally:
            slot.empty()

result = st.session_state.get("st_results")
inputs = st.session_state.get("st_inputs", [])

if result:
    rec = result["recommendations"]

    # ---- Results ---------------------------------------------------------
    ui.anchor("results")
    ui.section_header("Your career alignment report",
                      "Each rung of the helix is one of your inputs. Glowing rungs matched O*NET categories.",
                      tag="Results")
    m1, m2, m3 = st.columns(3)
    with m1: ui.metric_tile(f"{result['input_coverage']:.1f}%", "Input coverage")
    with m2: ui.metric_tile(str(len(rec)), "Careers found")
    with m3: ui.metric_tile(str(len(inputs)), "Skills entered")

    if result["unmatched_skills"]:
        st.warning("Unmatched inputs: " + ", ".join(result["unmatched_skills"]))

    strength = skill_strength(result, project)
    helix_items = [{"label": s, "matched": s in strength, "value": strength.get(s, 0)} for s in inputs]
    ui.render_skill_helix(helix_items, height=560, title="Your skill helix")
    st.caption(f"Bars show how relevant each matched input is to your top match, {rec.iloc[0]['Title']}.")

    tab_cards, tab_chart, tab_table = st.tabs(["Ranked careers", "Chart", "Table"])
    with tab_cards:
        cols = st.columns(2)
        for i, row in rec.iterrows():
            top_dims = sorted([(k, v) for k, v in dim_values(row).items() if v is not None], key=lambda kv: -kv[1])[:3]
            with cols[i % 2]:
                ui.career_card(i + 1, row["Title"], ui.family_name(row["SOC Family"]),
                               row["Skill Relevance Alignment (%)"], [f"{k} {v:.0f}%" for k, v in top_dims],
                               note=f"SOC {row['SOC Code']}")
    with tab_chart:
        chart = px.bar(rec.sort_values("Skill Relevance Alignment (%)"), x="Skill Relevance Alignment (%)", y="Title",
                       orientation="h", color="Skill Relevance Alignment (%)",
                       color_continuous_scale=["#5147a8", "#4bc9d8", "#c4a5ff"])
        chart.update_layout(coloraxis_showscale=False, xaxis_title="Skill relevance alignment (%)", yaxis_title="")
        st.plotly_chart(ui.style_fig(chart, max(380, 42 * len(rec))), use_container_width=True)
    with tab_table:
        st.dataframe(rec.drop(columns=["Description"]), hide_index=True, use_container_width=True)
        st.download_button("Download recommendations CSV", rec.to_csv(index=False).encode("utf-8"),
                           "skilltwin_recommendations.csv", "text/csv")

    with st.expander("Matched skill evidence"):
        if not result["matched_skills"].empty:
            st.dataframe(result["matched_skills"], hide_index=True, use_container_width=True)

    # ---- Insights --------------------------------------------------------
    ui.anchor("insights")
    ui.section_header("Career insights",
                      "Pick a career to see its DNA strand: one stretch of base pairs for each dimension.",
                      tag="Insights")
    idx = st.selectbox("Career", list(range(len(rec))),
                       format_func=lambda i: f"{i + 1:02d}  {rec.loc[i, 'Title']}  ({rec.loc[i, 'Skill Relevance Alignment (%)']:.1f}%)")
    sel = rec.loc[idx]
    dv = dim_values(sel)
    scored = {k: v for k, v in dv.items() if v is not None}

    left, right = st.columns([1, 2])
    with left:
        ui.score_ring(sel["Skill Relevance Alignment (%)"])
        st.caption(f"SOC {sel['SOC Code']} in {ui.family_name(sel['SOC Family'])}")
    with right:
        ui.render_career_strand(dv, height=270)
    st.markdown(f"#### {sel['Title']}")
    st.write(sel["Description"] or "No description available.")

    d1, d2 = st.columns(2)
    with d1:
        ui.dimension_bars(scored)
    with d2:
        if len(scored) >= 3:
            st.plotly_chart(ui.dna_radar(scored, sel["Title"]), use_container_width=True)
        else:
            st.caption("Score three or more dimensions to see the radar view.")

    st.markdown("**Additional high-relevance skills to explore**")
    st.caption("These are relevant occupational categories not selected as inputs. They are not verified personal skill gaps.")
    gaps = result["skill_gaps"]
    if not gaps.empty:
        g = gaps[gaps["SOC Code"] == sel["SOC Code"]].copy()
        if g.empty:
            st.caption("Skills to explore are generated for the five highest-ranked careers.")
        else:
            g["Relevance (%)"] = (g["Normalized Occupational Relevance"] * 100).round(1)
            st.dataframe(g[["Dimension", "Potential Skill Gap", "Relevance (%)"]], hide_index=True, use_container_width=True)

    # ---- Pathways --------------------------------------------------------
    ui.anchor("pathways")
    ui.section_header("Related career pathways", "Occupations O*NET lists as related to your top matches.", tag="Pathways")
    pw = result["related_pathways"]
    if pw.empty:
        st.info("No related occupations were found for these recommendations.")
    else:
        titles = dict(zip(rec["SOC Code"], rec["Title"]))
        for soc_code in pw[SOC].unique():
            st.markdown(f"**Related to {titles.get(soc_code, soc_code)}**")
            ui.chips(pw[pw[SOC] == soc_code]["Related Title"].tolist(), "")
        with st.expander("Pathway details"):
            st.dataframe(pw, hide_index=True, use_container_width=True)
    ui.disclaimer()

# ---- About ---------------------------------------------------------------
ui.anchor("about")
ui.section_header("Under the hood", "How SkillTwin turns O*NET profiles into an alignment score.", tag="About")
st.markdown(
    "<div class='st-card'><ol style='margin:0;padding-left:1.2rem;line-height:1.8'>"
    "<li>Inputs are matched to exact O*NET categories, explicit aliases, or exact software workplace examples.</li>"
    "<li>Matched categories are grouped into five dimensions.</li>"
    "<li>Normalized occupational relevance values are averaged within each dimension.</li>"
    "<li>Active dimensions are combined using the dimension weights.</li>"
    "<li>Occupations are ranked, with a maximum of two recommendations per broad SOC family.</li></ol></div>",
    unsafe_allow_html=True,
)
st.write("")
ui.disclaimer()
with st.expander("Loaded artifacts and datasets"):
    for filename in PKLS.values():
        st.write("✓ `" + filename + "`")
    model = project["artifacts"]["model"]
    st.caption(f"Classifier loaded: {type(model).__name__} · {len(getattr(model, 'classes_', []))} classes · {len(project['X'].columns)} features")
    for key, df in project["data"].items():
        st.write(f"**{FILES[key]}** · {df.shape[0]:,} rows × {df.shape[1]:,} columns")