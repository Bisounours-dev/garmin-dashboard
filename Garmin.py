
import json
import os
import shutil
import tempfile
import zipfile
from datetime import timedelta
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
from plotly.subplots import make_subplots

# ----------------------------------------------------------
# 0. DARK MODE AUTOMATIQUE (crée .streamlit/config.toml)
# ----------------------------------------------------------
THEME_TOML = """[theme]
base = "dark"
primaryColor = "#5B8FF9"
backgroundColor = "#0E1117"
secondaryBackgroundColor = "#161B26"
textColor = "#E6E9EF"
font = "sans serif"
"""
try:
    _cfg_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".streamlit")
    _cfg = os.path.join(_cfg_dir, "config.toml")
    _cfg_created = False
    if not os.path.exists(_cfg):
        os.makedirs(_cfg_dir, exist_ok=True)
        with open(_cfg, "w", encoding="utf-8") as _f:
            _f.write(THEME_TOML)
        _cfg_created = True
except Exception:
    _cfg_created = False

# ----------------------------------------------------------
# 1. CONFIG & THEME
# ----------------------------------------------------------
st.set_page_config(
    page_title="Run Analytics",
    page_icon="🏃",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = r"C:/Users/roros/Desktop/Garmin"
DATA_DIR = os.path.join(BASE_DIR, "Data_Garmin")

HR_MAX_DEFAULT = 210          # <<< ta FC max

C = {
    "bg":    "#0E1117",
    "pace":  "#5B8FF9",
    "hr":    "#FF6B6B",
    "dist":  "#36CFC9",
    "eff":   "#FFC53D",
    "load":  "#9F7AEA",
    "ok":    "#4ADE80",
    "warn":  "#FBBF24",
    "bad":   "#F87171",
    "txt":   "#E6E9EF",
    "muted": "#8B93A7",
    "grid":  "rgba(255,255,255,0.06)",
    "card":  "#161B26",
}

FEEL_ORDER = [0, 25, 50, 75, 100]
FEEL_NAME  = {0: "Très faible", 25: "Faible", 50: "Normal", 75: "Fort", 100: "Très fort"}
FEEL_COL   = {0: "#F87171", 25: "#FB923C", 50: "#FBBF24", 75: "#A3E635", 100: "#4ADE80"}
FEEL_EMO   = {0: "😵", 25: "😕", 50: "😐", 75: "🙂", 100: "🤩"}

pio.templates["run"] = go.layout.Template(
    layout=dict(
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", size=13, color=C["txt"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=[C["pace"], C["hr"], C["dist"], C["eff"], C["load"], C["ok"]],
        title=dict(font=dict(size=17, color=C["txt"]), x=0.01, xanchor="left", y=0.96),
        # ↓↓↓ marges généreuses : plus d'axes coupés
        margin=dict(l=20, r=25, t=75, b=60),
        hoverlabel=dict(bgcolor="#0B0E14", bordercolor="rgba(255,255,255,0.15)",
                        font=dict(size=12, color=C["txt"])),
        xaxis=dict(gridcolor=C["grid"], zeroline=False, linecolor=C["grid"], automargin=True,
                   nticks=8, tickangle=0,
                   tickfont=dict(color=C["muted"], size=11.5),
                   title_font=dict(color=C["muted"], size=12), title_standoff=12),
        yaxis=dict(gridcolor=C["grid"], zeroline=False, linecolor=C["grid"], automargin=True,
                   tickfont=dict(color=C["muted"], size=11.5),
                   title_font=dict(color=C["muted"], size=12), title_standoff=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=12)),
    )
)
pio.templates.default = "run"

PLOTLY_CFG = {"displaylogo": False, "responsive": True,
              "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}

st.markdown(f"""
<style>
/* ---- dark mode forcé (secours si config.toml pas encore chargé) ---- */
.stApp, [data-testid="stAppViewContainer"] {{background-color:{C['bg']} !important; color:{C['txt']} !important;}}
[data-testid="stHeader"] {{background:rgba(0,0,0,0) !important;}}
section[data-testid="stSidebar"] {{background-color:{C['card']} !important;}}
section[data-testid="stSidebar"] * {{color:{C['txt']} !important;}}
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{color:{C['txt']};}}
[data-testid="stCaptionContainer"] p {{color:{C['muted']} !important;}}

#MainMenu, footer {{visibility:hidden;}}
div[data-testid="stElementToolbar"] {{display:none;}}   /* pas de bouton d'export */
.block-container {{padding-top:2rem; padding-bottom:3rem; max-width:1300px;}}
h1,h2,h3 {{letter-spacing:-.4px;}}
h4 {{margin-top:1.4rem !important;}}

.hero {{background:linear-gradient(120deg, rgba(91,143,249,.18), rgba(159,122,234,.10) 50%, rgba(54,207,201,.14));
  border:1px solid rgba(255,255,255,.07); border-radius:18px; padding:20px 24px; margin-bottom:20px;}}
.hero h1 {{margin:0; font-size:29px;}}
.hero p {{margin:6px 0 0; color:{C['muted']}; font-size:14px;}}

.kpi {{background:{C['card']}; border:1px solid rgba(255,255,255,.06); border-radius:14px;
  padding:13px 15px; height:100%; border-left:3px solid var(--acc); transition:.2s;}}
.kpi:hover {{transform:translateY(-2px); border-color:rgba(255,255,255,.16);}}
.kpi-lab {{font-size:11px; letter-spacing:.5px; text-transform:uppercase; color:{C['muted']};}}
.kpi-val {{font-size:25px; font-weight:700; line-height:1.25; margin-top:2px;}}
.kpi-val small {{font-size:13px; font-weight:500; color:{C['muted']};}}
.kpi-dlt {{font-size:11.5px; margin-top:3px;}}
.up {{color:{C['ok']};}} .down {{color:{C['bad']};}} .flat {{color:{C['muted']};}}

div[data-testid="stTabs"] button {{font-size:14.5px; font-weight:600;}}
div[data-testid="stTabs"] button[aria-selected="true"] {{color:{C['pace']};}}
</style>
""", unsafe_allow_html=True)

if _cfg_created:
    st.toast("🌙 Thème sombre installé (.streamlit/config.toml) — relance l'app une fois.", icon="🌙")


# ----------------------------------------------------------
# 2. HELPERS
# ----------------------------------------------------------
def fmt_pace(p):
    """4.53 min/km -> '4:32'"""
    if p is None or pd.isna(p) or np.isinf(p):
        return "—"
    m, s = int(p), int(round((p - int(p)) * 60))
    if s == 60:
        m, s = m + 1, 0
    return f"{m}:{s:02d}"


def fmt_chrono(sec):
    """Secondes -> '3:45', '42:18' ou '1:32:05'."""
    if sec is None or pd.isna(sec) or np.isinf(sec) or sec <= 0:
        return "—"
    tot = int(round(float(sec)))
    h, rem = divmod(tot, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h > 0 else f"{m}:{s:02d}"


def pace_ticks(series, step=0.25):
    s = pd.Series(series).dropna()
    if s.empty:
        return None, None
    vals = np.arange(np.floor(s.min() / step) * step, np.ceil(s.max() / step) * step + step, step)
    return list(vals), [fmt_pace(v) for v in vals]


def num(df, col):
    return pd.to_numeric(df[col], errors="coerce") if col in df.columns else pd.Series(np.nan, index=df.index)


def show(fig, height=430):
    fig.update_layout(height=height)
    st.plotly_chart(fig, use_container_width=True, theme=None, config=PLOTLY_CFG)


def kpi(col, label, value, unit="", delta=None, delta_txt="vs 28 j préc.",
        color=C["pace"], reverse=False):
    """reverse=True -> une baisse est une bonne nouvelle (allure, FC)."""
    if delta is None or pd.isna(delta):
        d_html = '<div class="kpi-dlt flat">— pas de comparatif</div>'
    else:
        good = (delta < 0) if reverse else (delta > 0)
        cls = "up" if good else ("down" if delta != 0 else "flat")
        arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "▬")
        d_html = (f'<div class="kpi-dlt {cls}">{arrow} {abs(delta):.1f}% '
                  f'<span style="color:{C["muted"]}">{delta_txt}</span></div>')
    col.markdown(
        f'<div class="kpi" style="--acc:{color}">'
        f'<div class="kpi-lab">{label}</div>'
        f'<div class="kpi-val">{value}<small> {unit}</small></div>{d_html}</div>',
        unsafe_allow_html=True,
    )


def pct(new, old):
    if old is None or pd.isna(old) or old == 0 or pd.isna(new):
        return None
    return (new - old) / old * 100


# ----------------------------------------------------------
# 3. DONNÉES  (logique d'origine conservée)
# ----------------------------------------------------------
st.sidebar.markdown("### ⚙️ Paramètres")

with st.sidebar.expander("📁 Données Garmin", expanded=not os.path.exists(DATA_DIR)):
    uploaded_file = st.file_uploader("Charger une sauvegarde Garmin (.zip)", type=["zip"])

    if uploaded_file is not None:
        if st.button("📥 Remplacer les données Garmin", use_container_width=True):
            try:
                with tempfile.TemporaryDirectory() as temp_dir:
                    zip_path = os.path.join(temp_dir, "garmin.zip")

                    with open(zip_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    with zipfile.ZipFile(zip_path, "r") as zip_ref:
                        zip_ref.extractall(temp_dir)

                    garmin_root = None
                    for root, dirs, files in os.walk(temp_dir):
                        if "DI_CONNECT" in dirs:
                            garmin_root = root
                            break

                    if garmin_root is None:
                        st.error("❌ Impossible de trouver le dossier DI_CONNECT dans le fichier ZIP.")
                        st.stop()

                    json_found = None
                    for root, dirs, files in os.walk(garmin_root):
                        for file in files:
                            if file.endswith("_summarizedActivities.json"):
                                json_found = os.path.join(root, file)
                                break
                        if json_found is not None:
                            break

                    if json_found is None:
                        st.error("❌ Aucun fichier *_summarizedActivities.json n'a été trouvé dans le ZIP.")
                        st.stop()

                    new_data_dir = os.path.join(temp_dir, "Data_Garmin")
                    shutil.copytree(garmin_root, new_data_dir)

                    if os.path.exists(DATA_DIR):
                        shutil.rmtree(DATA_DIR)

                    shutil.move(new_data_dir, DATA_DIR)

                    st.cache_data.clear()          # force la relecture des nouvelles données
                    st.success("✅ Les données Garmin ont été remplacées.")
                    st.rerun()

            except zipfile.BadZipFile:
                st.error("❌ Le fichier sélectionné n'est pas un ZIP valide.")
            except Exception as e:
                st.error(f"❌ Une erreur est survenue : {e}")
                
                
# ----------------------------------------------------------
# 3 bis. [AJOUT] SYNCHRO DIRECTE GARMIN CONNECT (package garminconnect)
#        -> écrit les fichiers au même format que l'export ZIP
# ----------------------------------------------------------
TOKEN_DIR = os.path.join(os.path.expanduser("~"), ".garminconnect")


def _to_ms(v):
    try:
        return int(pd.Timestamp(v).value // 1_000_000) if v else None
    except Exception:
        return None


def _api_to_export(a):
    """Activité API -> format *_summarizedActivities.json (unités de l'export)."""
    t = a.get("activityType") or {}
    key = str(t.get("typeKey", "")).lower()
    is_run = "running" in key or t.get("typeId") == 1 or t.get("parentTypeId") == 1
    out = dict(a)                                   # garde hrTimeInZone_*, vO2MaxValue, températures…
    out["sportType"] = "RUNNING" if is_run else key.upper()
    out["startTimeLocal"] = _to_ms(a.get("startTimeLocal"))   # "AAAA-MM-JJ hh:mm:ss" -> epoch ms
    out["distance"] = (a.get("distance") or 0) * 100          # m  -> cm
    out["duration"] = (a.get("duration") or 0) * 1000         # s  -> ms
    out["avgHr"] = a.get("averageHR")
    out["maxHr"] = a.get("maxHR")
    if out.get("avgRunCadence") is None and a.get("averageRunningCadenceInStepsPerMinute") is not None:
        out["avgRunCadence"] = a.get("averageRunningCadenceInStepsPerMinute")
    if out.get("avgStrideLength") is None and a.get("avgStrideLength") is not None:
        out["avgStrideLength"] = a.get("avgStrideLength")
    for _k_src, _k_dst in [("fastestSplit_1000", "fastestSplit_1000"),
                           ("fastestSplit_5000", "fastestSplit_5000"),
                           ("fastestSplit_10000", "fastestSplit_10000"),
                           ("fastestSplit_21098", "fastestSplit_21098"),
                           ("fastestSplit_42195", "fastestSplit_42195")]:
        if _k_src in a and _k_dst not in out:
            out[_k_dst] = a[_k_src]
    out.setdefault("trainingEffectLabel", None)
    return out


def _garmin_client(email, password):
    from garminconnect import Garmin
    try:                                            # 1) session déjà enregistrée
        c = Garmin()
        c.login(TOKEN_DIR)
        return c
    except Exception:
        if not (email and password):
            raise RuntimeError("Aucune session enregistrée : saisis ton e-mail et ton mot de passe.")
    c = Garmin(email, password)                     # 2) identifiants -> tokens sauvegardés
    c.login(TOKEN_DIR)
    return c


def _api_hr_zones(client):
    f = getattr(client, "get_heart_rate_zones", None)
    for call in ((lambda: f()) if callable(f) else None,
                 lambda: client.connectapi("/biometric-service/heartRateZones")):
        if call is None:
            continue
        try:
            z = call()
            if z and "maxHeartRateUsed" in json.dumps(z):
                return z, True
        except Exception:
            pass
    return [{"sport": "DEFAULT", "maxHeartRateUsed": HR_MAX_DEFAULT}], False


def _api_vo2(client, start, end, run_dates):
    rows = []

    def add(blob):
        for it in (blob if isinstance(blob, list) else [blob]):
            g = it.get("generic") if isinstance(it, dict) else None
            if g and (g.get("vo2MaxPreciseValue") or g.get("vo2MaxValue")):
                rows.append({"calendarDate": g.get("calendarDate"),
                             "vo2MaxPreciseValue": g.get("vo2MaxPreciseValue"),
                             "vo2MaxValue": g.get("vo2MaxValue"),
                             "sport": "RUNNING"})

    cur = start                                     # plage par blocs de 90 j
    while cur <= end:
        stop = min(cur + timedelta(days=89), end)
        try:
            add(client.connectapi(f"/metrics-service/metrics/maxmet/daily/{cur}/{stop}"))
        except Exception:
            pass
        cur = stop + timedelta(days=1)

    if not rows:                                    # secours : 1 appel par jour couru
        for dd in sorted(set(run_dates)):
            try:
                add(client.get_max_metrics(dd))
            except Exception:
                pass
    return rows


def sync_garmin(client, start, with_feel):
    end = date.today()
    acts = client.get_activities_by_date(start.isoformat(), end.isoformat())
    export = [_api_to_export(a) for a in acts or []]
    runs_api = [r for r in export if r["sportType"] == "RUNNING"]

    if with_feel and runs_api:                      # ressenti / RPE (1 appel par course)
        bar = st.progress(0.0, text="Récupération des ressentis…")
        for i, r in enumerate(runs_api):
            if r.get("directWorkoutFeel") is None and r.get("workoutFeel") is None:
                try:
                    det = client.get_activity(r["activityId"]) or {}
                    s = det.get("summaryDTO", {}) or {}
                    r["directWorkoutFeel"] = s.get("directWorkoutFeel")
                    r.setdefault("workoutRpe", s.get("directWorkoutRpe"))
                    for _fk in ("fastestSplit_1000", "fastestSplit_5000", "fastestSplit_10000",
                                "fastestSplit_21098", "fastestSplit_21097", "fastestSplit_42195"):
                        if r.get(_fk) is None and (s.get(_fk) is not None or det.get(_fk) is not None):
                            r[_fk] = s.get(_fk) if s.get(_fk) is not None else det.get(_fk)
                except Exception:
                    pass
            bar.progress((i + 1) / len(runs_api), text=f"Ressentis… {i+1}/{len(runs_api)}")
        bar.empty()

    hrz_api, hrz_ok = _api_hr_zones(client)
    run_dates = [str(a.get("startTimeLocal", ""))[:10] for a in acts or []
                 if _api_to_export(a)["sportType"] == "RUNNING"]
    vo2 = _api_vo2(client, start, end, run_dates)

    # Écriture dans un dossier temporaire puis remplacement de Data_Garmin
    os.makedirs(BASE_DIR, exist_ok=True)
    tmp = tempfile.mkdtemp(dir=BASE_DIR)
    new_dir = os.path.join(tmp, "Data_Garmin")
    for sub, fn, content in [
        ("DI-Connect-Fitness", "api_summarizedActivities.json", [{"summarizedActivitiesExport": export}]),
        ("DI-Connect-User", "api_heartRateZones.json", hrz_api),
        ("DI-Connect-Metrics", "MetricsMaxMetData_api.json", vo2),
    ]:
        os.makedirs(os.path.join(new_dir, sub), exist_ok=True)
        with open(os.path.join(new_dir, sub, fn), "w", encoding="utf-8") as fh:
            json.dump(content, fh, ensure_ascii=False, default=str)

    if os.path.exists(DATA_DIR):
        shutil.rmtree(DATA_DIR)
    shutil.move(new_dir, DATA_DIR)
    shutil.rmtree(tmp, ignore_errors=True)
    return len(runs_api), len(vo2), hrz_ok


with st.sidebar.expander("🔄 Synchroniser via Garmin Connect", expanded=False):
    has_token = os.path.exists(os.path.join(TOKEN_DIR, "garmin_tokens.json"))
    if has_token:
        st.caption("✅ Session Garmin enregistrée : pas besoin d'identifiants.")
    g_mail = st.text_input("E-mail Garmin", value=os.getenv("GARMIN_EMAIL", ""),
                           disabled=has_token)
    g_pwd = st.text_input("Mot de passe", type="password", disabled=has_token)
    g_start = st.date_input("Depuis le", value=date(2015, 1, 1), format="DD/MM/YYYY")
    g_feel = st.checkbox("Récupérer aussi le ressenti (plus lent)", value=True)

    if st.button("🔄 Télécharger mes données", use_container_width=True):
        try:
            with st.spinner("Connexion à Garmin Connect…"):
                client = _garmin_client(g_mail, g_pwd)
            with st.spinner("Téléchargement des activités…"):
                n_runs, n_vo2, hrz_ok = sync_garmin(client, g_start, g_feel)
            st.cache_data.clear()
            st.success(f"✅ {n_runs} courses · {n_vo2} valeurs VO2max synchronisées.")
            if not hrz_ok:
                st.warning(f"FC max introuvable via l'API → {HR_MAX_DEFAULT} bpm utilisé.")
            st.rerun()
        except ImportError:
            st.error("❌ Package manquant : `pip install -U garminconnect`")
        except Exception as e:
            st.error(f"❌ Échec de la synchro : {e}")

    if has_token and st.button("🚪 Oublier la session", use_container_width=True):
        shutil.rmtree(TOKEN_DIR, ignore_errors=True)
        st.rerun()

# --- Recherche du fichier JSON (comme avant : le premier trouvé) ---
JSON_FILE = None
if os.path.exists(DATA_DIR):
    for root, dirs, files in os.walk(DATA_DIR):
        for file in files:
            if file.endswith("_summarizedActivities.json"):
                JSON_FILE = os.path.join(root, file)
                break
        if JSON_FILE is not None:
            break

if JSON_FILE is None:
    st.markdown(
        '<div class="hero"><h1>🏃 Run Analytics</h1>'
        '<p>⚠️ Aucune donnée Garmin trouvée. Chargez une sauvegarde ZIP dans la barre latérale.</p>'
        '<p>Voici le lien pour télécharger vos données depuis le site de Garmin : '
        '<a href="https://www.garmin.com/fr-FR/account/datamanagement/exportdata" '
        'target="_blank">📥 Télécharger mes données Garmin</a></p>'
        "<p>Cliquez simplement sur le bouton : 'DEMANDEZ l'EXPORT DE DONNEES' </p>"
        "<p>Un lien sera disponible dans votre boite mail sous quelques heures en général. Il suffira de le charger dans la barre latéral.</p>"
        '</div>',
        unsafe_allow_html=True
    )
    st.stop()


@st.cache_data(show_spinner="Lecture de l'export Garmin…")
def load_runs(json_path, mtime):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    df = pd.DataFrame(data[0]["summarizedActivitiesExport"])
    df = df[df.get("sportType", "").astype(str).str.upper() == "RUNNING"].copy()
    if df.empty:
        return df

    df["Date"] = pd.to_datetime(num(df, "startTimeLocal"), unit="ms")
    df["Distance (km)"] = num(df, "distance") / 100_000
    df["Temps (min)"] = num(df, "duration") / 60_000
    df["Allure (min/km)"] = df["Temps (min)"] / df["Distance (km)"]
    df["Vitesse (km/h)"] = 60 / df["Allure (min/km)"]
    df["BPM moyen"] = num(df, "avgHr")
    df["BPM max"] = num(df, "maxHr")
    df["Température"] = (num(df, "minTemperature") + num(df, "maxTemperature")) / 2
    df["Indice efficacité"] = df["Vitesse (km/h)"] / df["BPM moyen"] * 100
    df["Allure txt"] = df["Allure (min/km)"].map(fmt_pace)
    df["Effet entraînement"] = df["trainingEffectLabel"].fillna("Non renseigné")

    rpe_map = {0: "Non renseigné", 10: "Très facile", 20: "Facile", 30: "Plutôt facile",
               40: "Modéré", 50: "Assez difficile", 60: "Difficile", 70: "Très difficile",
               80: "Éprouvant", 90: "Maximal", 100: "Échec"}
    df["RPE"] = num(df, "workoutRpe")
    df["Sensation"] = df["RPE"].map(rpe_map).fillna("Non renseigné")
    
    feel = pd.Series(np.nan, index=df.index)
    for c in ("directWorkoutFeel", "workoutFeel", "feel"):
        if c in df.columns:
            feel = feel.fillna(num(df, c))
    df["Feel"] = feel.round(-1).where(feel.isna() | feel.between(0, 100))
    df["Feel"] = (df["Feel"] / 25).round() * 25          # cale sur 0/25/50/75/100
    df["Ressenti"] = df["Feel"].map(FEEL_NAME)

    # --- Biomécanique : Cadence (ppm) & Longueur de foulée (m) ---
    cad = pd.Series(np.nan, index=df.index)
    for c in ("avgRunCadence", "averageRunningCadenceInStepsPerMinute",
              "avgDoubleCadence", "runCadence", "avgCadence"):
        if c in df.columns:
            v = num(df, c).where(lambda s: s > 0)
            # Certains exports Garmin stockent les cycles/min (~85) au lieu des pas/min (~170)
            if v.notna().any() and v.median() < 120:
                v = v * 2.0
            cad = cad.fillna(v)
    df["Cadence (ppm)"] = cad.where(cad.between(110, 240))

    stride = pd.Series(np.nan, index=df.index)
    for c in ("avgStrideLength", "strideLength", "averageStrideLength"):
        if c in df.columns:
            v = num(df, c).where(lambda s: s > 0)
            # Conversion auto cm / mm -> mètres
            med_s = v.median() if v.notna().any() else np.nan
            if pd.notna(med_s):
                if med_s > 500:       # millimètres (ex. 1150)
                    v = v / 1000.0
                elif med_s > 20:      # centimètres (ex. 115)
                    v = v / 100.0
            stride = stride.fillna(v)
    # Secours : Vitesse (m/min) = Cadence (pas/min) × Foulée (m)
    calc_stride = (df["Vitesse (km/h)"] * 1000.0 / 60.0) / df["Cadence (ppm)"]
    stride = stride.fillna(calc_stride)
    df["Foulée (m)"] = stride.where(stride.between(0.45, 2.50))

    return df[df["Distance (km)"] > 0.3].sort_values("Date").reset_index(drop=True)


runs = load_runs(JSON_FILE, os.path.getmtime(JSON_FILE))

if runs.empty:
    st.error("Aucune course trouvée dans cet export.")
    st.stop()
    

Hrz_File = None

for root, dirs, files in os.walk(DATA_DIR):
    for fn in files:
        if fn.lower().endswith('heartratezones.json'):
            Hrz_File = os.path.join(root, fn)
            break

    if Hrz_File is not None:
        break


@st.cache_data(show_spinner="Lecture des zones FC Garmin…")
def load_json_file(json_file, mtime):
    """Aplatit un seul fichier JSON en un df Fichier/Champ/Chemin/Valeur."""
    rows = []

    def flat(obj, fichier, chemin=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                flat(v, fichier, f"{chemin}.{k}" if chemin else str(k))

        elif isinstance(obj, list):
            for i, v in enumerate(obj[:100]):
                flat(v, fichier, f"{chemin}[{i}]")

        elif obj is not None and obj != "":
            rows.append({
                "Fichier": fichier,
                "Champ": chemin.split(".")[-1].split("[")[0],
                "Chemin": chemin,
                "Valeur": str(obj)
            })

    if not json_file or not os.path.exists(json_file):
        return pd.DataFrame(
            columns=["Fichier", "Champ", "Chemin", "Valeur"]
        )

    try:
        with open(json_file, "r", encoding="utf-8") as f:
            raw = json.load(f)

        if isinstance(raw, str):
            raw = json.loads(raw)

        flat(raw, os.path.basename(json_file))

    except Exception:
        pass

    return pd.DataFrame(rows)


hrz = load_json_file(
    Hrz_File,
    os.path.getmtime(Hrz_File) if Hrz_File else 0
)

HR_MAX_GARMIN = int(hrz.loc[hrz["Champ"] == "maxHeartRateUsed", "Valeur"].iloc[0])
HR_MAX = HR_MAX_GARMIN if HR_MAX_GARMIN else HR_MAX_DEFAULT

VO2_FIELD_PRIO = ("vo2maxprecisevalue", "maxmet", "vo2maxvalue", "vo2max")
VO2_DATE_KEYS = ("calendardate", "calendarday", "date", "timestamp", "startdate")
VO2_FILE_HINTS = ("maxmet", "metric", "vo2", "fitnessage")


def _vo2_key(k):
    return str(k).lower().replace("_", "").replace(" ", "")


def _vo2_collect(node, out):
    """Parcourt un JSON quelconque et récupère (date, champ, valeur, sport)."""
    if isinstance(node, dict):
        keys = {_vo2_key(k): k for k in node}
        present = [k for k in VO2_FIELD_PRIO if k in keys]
        if present:
            dk = next((keys[k] for k in VO2_DATE_KEYS if k in keys), None)
            sport = node.get(keys.get("sport")) if "sport" in keys else None
            for nk in present:
                out.append((node.get(dk) if dk else None, nk,
                            node.get(keys[nk]), str(sport or "")))
        for v in node.values():
            _vo2_collect(v, out)
    elif isinstance(node, list):
        for v in node:
            _vo2_collect(v, out)
    return out


@st.cache_data(show_spinner="Lecture de la VO2max Garmin…")
def load_vo2_profile(data_dir, sig):
    """Série quotidienne de la VO2max course à pied telle que Garmin l'affiche."""
    empty = pd.DataFrame(columns=["Date", "VO2", "Champ"])
    rows, srcs = [], []

    for root, _dirs, files in os.walk(data_dir):
        for fn in files:
            low = fn.lower()
            if not low.endswith(".json") or not any(h in low for h in VO2_FILE_HINTS):
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8") as f:
                    blob = json.load(f)
            except Exception:
                continue
            got = _vo2_collect(blob, [])
            if got:
                rows += got
                srcs.append(fn)

    if not rows:
        return empty, []

    v = pd.DataFrame(rows, columns=["raw", "Champ", "Valeur", "Sport"])
    sp = v["Sport"].astype(str).str.upper()
    v = v[sp.str.contains("RUN") | (sp.str.strip() == "")]        # course à pied only
    v["Valeur"] = pd.to_numeric(v["Valeur"], errors="coerce")
    v = v[v["Valeur"] > 0]
    if v.empty:
        return empty, sorted(set(srcs))

    # dates : "2026-09-03", "2026-09-03T07:12:00" ou epoch en ms
    ms = pd.to_numeric(v["raw"], errors="coerce")
    dt = pd.to_datetime(v["raw"].astype(str), errors="coerce", format="ISO8601")
    dt = dt.where(ms.isna(), pd.to_datetime(ms, unit="ms", errors="coerce"))
    v["Date"] = dt.dt.normalize()
    v = v.dropna(subset=["Date"])
    if v.empty:
        return empty, sorted(set(srcs))

    val = v["Valeur"].where(v["Champ"] != "maxmet", v["Valeur"] * 3.5)   # 1 MET = 3,5
    for _ in range(3):                                   # certains exports encodent ×10
        val = val.where(val <= 100, val / 10)
    v["VO2"] = val.round(3)

    v["prio"] = v["Champ"].map({k: i for i, k in enumerate(VO2_FIELD_PRIO)})
    v = (v.sort_values(["Date", "prio"])
          .groupby("Date", as_index=False).first()
          .sort_values("Date"))
    return v[["Date", "VO2", "Champ"]].reset_index(drop=True), sorted(set(srcs))


# --- Extraction des Records Personnels (1 km -> Marathon) ---
PR_SPECS = [
    ("1 km",     1.0,    1000,  ("fastestsplit_1000", "fastestsplit1000")),
    ("5 km",     5.0,    5000,  ("fastestsplit_5000", "fastestsplit5000")),
    ("10 km",    10.0,   10000, ("fastestsplit_10000", "fastestsplit10000")),
    ("Semi",     21.0975, 21098, ("fastestsplit_21098", "fastestsplit_21097",
                                  "fastestsplit21098", "fastestsplit21097",
                                  "fastestsplit_21100", "fastestsplit_half")),
    ("Marathon", 42.195, 42195, ("fastestsplit_42195", "fastestsplit42195",
                                 "fastestsplit_42200", "fastestsplit_marathon")),
]


def extract_pr_history(df_all):
    """Extrait pour chaque distance cible tous les chronos valides et la progression en escalier.

    Utilise en priorité `fastestSplit_*` (s ou ms convertis automatiquement),
    et complète par le temps équivalent sur la séance lorsque la distance courue >= distance cible.
    """
    col_map = {str(c).lower().replace(" ", ""): c for c in df_all.columns}
    records = {}

    for label, dist_km, dist_m, keys in PR_SPECS:
        split_sec = pd.Series(np.nan, index=df_all.index, dtype=float)
        found_col = None
        for k in keys:
            # recherche exacte ou par sous-chaîne contenant le métrage
            c_match = col_map.get(k)
            if c_match is None:
                c_match = next((orig for low, orig in col_map.items()
                                if "fastestsplit" in low and str(dist_m) in low), None)
            if c_match is not None:
                raw = num(df_all, c_match).where(lambda s: s > 0)
                if raw.notna().any():
                    # Détection auto de l'unité : secondes vs millisecondes
                    # Un record réaliste a une allure comprise entre 2:00/km (120 s/km) et 15:00/km (900 s/km)
                    med_per_km = float(raw.median()) / dist_km
                    if med_per_km > 2000:          # millisecondes (ex. 240_000 ms/km)
                        raw = raw / 1000.0
                    elif med_per_km > 25000:       # centièmes / micro
                        raw = raw / 10000.0
                    # Filtre anti-aberrations GPS (< 2:10/km ou > 12:00/km)
                    valid_mask = (raw / dist_km).between(130.0, 720.0)
                    # Cohérence avec la distance de la séance (tolérance GPS de 3 %)
                    dist_ok = df_all["Distance (km)"] >= (dist_km * 0.97)
                    raw = raw.where(valid_mask & dist_ok)
                    if raw.notna().any():
                        split_sec = split_sec.fillna(raw)
                        found_col = c_match

        # Complément / secours : temps projeté sur les courses couvrant au moins la distance cible
        # (sur une course >= dist_km, le meilleur passage sur dist_km est au plus égal au temps à l'allure moyenne)
        cover_mask = df_all["Distance (km)"] >= (dist_km * 0.995)
        est_sec = (df_all["Allure (min/km)"] * 60.0 * dist_km).where(cover_mask)
        est_sec = est_sec.where((est_sec / dist_km).between(130.0, 720.0))

        # Si fastestSplit est présent sur la séance, on prend le meilleur des deux ; sinon secours sur l'estimation
        best_run_sec = pd.concat([split_sec, est_sec], axis=1).min(axis=1)
        is_exact_split = split_sec.notna()

        sub = pd.DataFrame({
            "Date": df_all["Date"],
            "sec": best_run_sec,
            "exact": is_exact_split,
            "run_km": df_all["Distance (km)"],
            "bpm": df_all["BPM moyen"],
        }).dropna(subset=["sec"]).sort_values("Date").reset_index(drop=True)

        if sub.empty:
            continue

        # Construction de l'historique des records battus (strictement décroissant)
        pr_rows = []
        cur_best = np.inf
        for _, row in sub.iterrows():
            val = float(row["sec"])
            if val < cur_best - 0.5:   # battu d'au moins 0.5 s
                gain = (cur_best - val) if np.isfinite(cur_best) else np.nan
                cur_best = val
                pr_rows.append({
                    "Date": row["Date"],
                    "sec": val,
                    "pace": (val / 60.0) / dist_km,
                    "gain": gain,
                    "exact": bool(row["exact"]),
                    "run_km": float(row["run_km"]),
                    "bpm": row["bpm"],
                })
        pr_df = pd.DataFrame(pr_rows)
        records[label] = {
            "dist_km": dist_km,
            "source_col": found_col,
            "attempts": sub,
            "prs": pr_df,
            "best_sec": float(pr_df["sec"].iloc[-1]),
            "best_pace": float(pr_df["pace"].iloc[-1]),
            "best_date": pr_df["Date"].iloc[-1],
            "first_sec": float(pr_df["sec"].iloc[0]),
            "n_broken": len(pr_df) - 1,
        }
    return records


# --- Filtres ----------------------------------------------
with st.sidebar:
    period = st.radio("Période", ["30 jours", "3 mois", "Tout"], index=2, horizontal=True)
    dmin = st.slider("Distance minimale (km)", 0.0, 15.0, 1.0, 0.5)
    hrmax = st.number_input("FC max (bpm)", 140, 230, HR_MAX, 1,
                            help="Base de calcul des zones d'intensité et de la charge.")
    if HR_MAX_GARMIN:
        st.caption(f"✅ Lue dans le profil Garmin : **{HR_MAX} bpm**")
    else:
        st.caption(f"⚠️ Introuvable dans l'export → valeur par défaut **{HR_MAX_DEFAULT} bpm**")

    smooth = st.slider("Lissage des tendances (nb séances)", 3, 15, 7, 2)
    st.caption(f"📄 {os.path.basename(JSON_FILE)} · {len(runs)} courses · "
               f"maj {pd.to_datetime(os.path.getmtime(JSON_FILE), unit='s'):%d/%m/%Y}")

days = {"30 jours": 30, "3 mois": 92, "Tout": 100_000}[period]
tmax = runs["Date"].max()
d = runs[(runs["Date"] >= tmax - timedelta(days=days)) &
         (runs["Distance (km)"] >= dmin)].copy()

if d.empty:
    st.warning("Aucune séance ne correspond aux filtres.")
    st.stop()

# --- Zones d'intensité calculées sur la FC max -------------
Z_PCT = [0, 60, 70, 80, 87, 200]           # bornes en % FCmax
Z_NAME = ["Z1 · Récupération", "Z2 · Endurance fondamentale", "Z3 · Endurance active",
          "Z4 · Tempo / Seuil", "Z5 · VMA"]
Z_HEX = ["#38BDF8", C["ok"], C["warn"], "#FB923C", C["bad"]]
bpm_lim = [round(p / 100 * hrmax) for p in Z_PCT]
zlabs = [f"{Z_NAME[i]}  ({bpm_lim[i]}–{bpm_lim[i+1] if i < 4 else hrmax}+ bpm)" if i == 4
         else f"{Z_NAME[i]}  ({bpm_lim[i]}–{bpm_lim[i+1]} bpm)" for i in range(5)]
zcols = dict(zip(zlabs, Z_HEX))

d["%FCmax"] = d["BPM moyen"] / hrmax * 100
d["Zone"] = pd.cut(d["%FCmax"], bins=Z_PCT, labels=zlabs, right=False)

inten = 1 + 4 * np.clip((d["%FCmax"] - 60) / 30, 0, 1)      # intensité 1 → 5
d["Charge"] = d["Temps (min)"] * inten.fillna(2.0)

daily = d.set_index("Date").resample("D").agg({"Distance (km)": "sum", "Charge": "sum"})
d["Semaine"] = d["Date"].dt.to_period("W-SUN").dt.start_time


# ----------------------------------------------------------
# 4. HERO + KPI
# ----------------------------------------------------------
st.markdown(
    f'<div class="hero"><h1>🏃 Run Analytics  -- Données Running uniquement </h1>'
    f'<p>{len(d)} séances · {d["Distance (km)"].sum():.0f} km · '
    f'{d["Temps (min)"].sum()/60:.0f} h · FC max référence {hrmax} bpm · '
    f'du {d["Date"].min():%d/%m/%Y} au {d["Date"].max():%d/%m/%Y}</p></div>',
    unsafe_allow_html=True,
)

cur = d[d["Date"] >= tmax - timedelta(days=28)]
prev = d[(d["Date"] < tmax - timedelta(days=28)) & (d["Date"] >= tmax - timedelta(days=56))]

r1 = st.columns(3)
kpi(r1[0], "Volume 28 j", f'{cur["Distance (km)"].sum():.0f}', "km",
    pct(cur["Distance (km)"].sum(), prev["Distance (km)"].sum()), color=C["dist"])
kpi(r1[1], "Allure moyenne 28 j",
    fmt_pace(cur["Temps (min)"].sum() / max(cur["Distance (km)"].sum(), 1e-9)), "/km",
    pct(cur["Allure (min/km)"].mean(), prev["Allure (min/km)"].mean()), color=C["pace"], reverse=True)
kpi(r1[2], "FC moyenne 28 j", f'{cur["BPM moyen"].mean():.0f}', "bpm",
    pct(cur["BPM moyen"].mean(), prev["BPM moyen"].mean()), color=C["hr"], reverse=True)

st.write("")
r2 = st.columns(3)
kpi(r2[0], "Indice efficacité cardiaque", f'{cur["Indice efficacité"].mean():.2f}', "",
    pct(cur["Indice efficacité"].mean(), prev["Indice efficacité"].mean()), color=C["eff"])
kpi(r2[1], "Séances 28 j", f'{len(cur)}', "runs", pct(len(cur), len(prev)), color=C["load"])
kpi(r2[2], "Plus longue sortie 28 j", f'{cur["Distance (km)"].max():.1f}', "km",
    pct(cur["Distance (km)"].max(), prev["Distance (km)"].max() if len(prev) else None),
    color="#94A3B8")

st.write("")
tab1, tab2, tab_rec, tab3, tab4, tab5 = st.tabs([
    "  📈 Vue d'ensemble  ", "  ⚡ Performance  ", "  🏆 Records  ",
    "  🏋️ Charge & volume  ", "  😊 Ressenti  ", "  🗂️ Séances  "
])


# ==========================================================
# TAB 1 · VUE D'ENSEMBLE
# ==========================================================
with tab1:

    # ==========================================================
    #  [AJOUT] Heatmap calendrier · 30 jours glissants
    # ==========================================================
    st.markdown("#### 🗓️ Calendrier des 30 derniers jours")

    HM_DAYS = 30
    hm_end = tmax.normalize()
    hm_start = hm_end - timedelta(days=HM_DAYS - 1)

    hm_src = d[(d["Date"] >= hm_start) & (d["Date"] < hm_end + timedelta(days=1))].copy()

    if hm_src.empty:
        st.info("Aucune séance sur les 30 derniers jours avec les filtres actuels.")
    else:
        hm_src["Jour"] = hm_src["Date"].dt.normalize()
        full_idx = pd.date_range(hm_start, hm_end, freq="D")
        hm_day = (hm_src.groupby("Jour")
                        .agg(km=("Distance (km)", "sum"), mn=("Temps (min)", "sum"),
                             n=("Distance (km)", "size"), bpm=("BPM moyen", "mean"))
                        .reindex(full_idx))
        hm_day["pace"] = hm_day["mn"] / hm_day["km"].replace(0, np.nan)


        # ---- grille semaines × jours ----
        wk_of = {day: day - timedelta(days=int(day.weekday())) for day in full_idx}
        weeks = sorted(set(wk_of.values()))
        wmap = {w: i for i, w in enumerate(weeks)}

        nrow = len(weeks)
        z = np.full((nrow, 7), np.nan)
        cells = []                                   # (row, col, jour, km)
        hov = np.full((nrow, 7), "", dtype=object)

        for day in full_idx:
            r, c = wmap[wk_of[day]], int(day.weekday())
            km = hm_day.at[day, "km"]
            if pd.isna(km):
                z[r, c] = 0.0
                hov[r, c] = f"<b>{day:%a %d/%m}</b><br>😴 repos"
                cells.append((r, c, day, np.nan))
            else:
                z[r, c] = float(km)
                row = hm_day.loc[day]
                extra = f" · ❤️ {row['bpm']:.0f} bpm" if pd.notna(row["bpm"]) else ""
                multi = f"<br>{int(row['n'])} séances cumulées" if row["n"] > 1 else ""
                hov[r, c] = (f"<b>{day:%a %d/%m}</b><br>📏 {km:.1f} km · ⏱️ {row['mn']:.0f} min"
                             f"<br>🏃 {fmt_pace(row['pace'])} /km{extra}{multi}")
                cells.append((r, c, day, float(km)))

        zmax = max(float(np.nanmax(z)), 1.0)
        HM_SCALE = [[0.00, "#141C27"], [0.01, "#14343F"], [0.35, "#177F86"],
                    [0.70, "#36CFC9"], [1.00, "#B6F5E9"]]

        fhm = go.Figure(go.Heatmap(
            z=z, x=["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"],
            y=[f"sem. {w:%d/%m}" for w in weeks],
            customdata=hov, hovertemplate="%{customdata}<extra></extra>", hoverongaps=False,
            colorscale=HM_SCALE, zmin=0, zmax=zmax, xgap=5, ygap=5,
            colorbar=dict(title="km", thickness=11, len=.85, outlinewidth=0,
                          tickfont=dict(size=11))))

        for r, c, day, km in cells:
            xr, yr = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"][c], f"sem. {weeks[r]:%d/%m}"
            if np.isnan(km):
                fhm.add_annotation(x=xr, y=yr, text=f"<span style='font-size:10px'>{day.day}</span>",
                                  showarrow=False, font=dict(color="rgba(230,233,239,.30)", size=10),
                                  yshift=0)
            else:
                txt_col = "#0B1220" if km / zmax > .55 else C["txt"]
                fhm.add_annotation(x=xr, y=yr, showarrow=False,
                                  text=(f"<span style='font-size:9.5px;opacity:.75'>{day.day}</span>"
                                        f"<br><b>{km:.1f}</b>"),
                                  font=dict(color=txt_col, size=12.5), align="center")

        fhm.update_xaxes(side="top", showgrid=False, tickfont=dict(size=12, color=C["muted"]))
        fhm.update_yaxes(autorange="reversed", showgrid=False,
                         tickfont=dict(size=11, color=C["muted"]))
        fhm.update_layout(title="<i>Plus la case est claire, plus la sortie est longue</i>",
                          margin=dict(l=20, r=20, t=80, b=30))
        show(fhm, 95 + 78 * nrow)
    
    dsz = d["Distance (km)"]
    sizes = 8 + 13 * (dsz - dsz.min()) / max(dsz.max() - dsz.min(), 1e-9)
    cd = np.stack([d["Allure txt"], d["Distance (km)"], d["BPM moyen"],
                   d["Ressenti"], d["Température"].round(0)], axis=-1)

    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_trace(go.Scatter(
        x=d["Date"], y=d["Allure (min/km)"], mode="markers", name="Allure (séance)",
        marker=dict(size=sizes, color=C["pace"], opacity=.45,
                    line=dict(width=1, color="rgba(255,255,255,.25)")),
        customdata=cd,
        hovertemplate="<b>%{x|%d/%m/%Y}</b><br>🏃 Allure <b>%{customdata[0]}</b> /km"
                      "<br>📏 %{customdata[1]:.1f} km · ❤️ %{customdata[2]:.0f} bpm"
                      "<br>😊 %{customdata[3]} · 🌡️ %{customdata[4]}°C<extra></extra>"))
    # --- [CORRECTIF] Tendances calculées sur 1 point par JOUR -------------
    #  Plusieurs séances le même jour = plusieurs x très proches (quelques heures)
    #  avec des y différents -> la courbe "spline" faisait des traits verticaux.
    #  On agrège donc d'abord par jour, puis on lisse la série quotidienne.
    tr = d[["Date", "Distance (km)", "Temps (min)", "BPM moyen"]].copy()
    tr["Jour"] = tr["Date"].dt.normalize()
    tr["hr_x_t"] = tr["BPM moyen"] * tr["Temps (min)"]                 # FC pondérée par la durée
    tr["t_hr"] = tr["Temps (min)"].where(tr["BPM moyen"].notna())       # durée des séances avec FC
    tday = (tr.groupby("Jour")
              .agg(km=("Distance (km)", "sum"), mn=("Temps (min)", "sum"),
                   hr_x_t=("hr_x_t", "sum"), t_hr=("t_hr", "sum"))
              .sort_index())
    tday["pace"] = tday["mn"] / tday["km"].replace(0, np.nan)            # allure du jour = temps total / km total
    tday["bpm"] = tday["hr_x_t"] / tday["t_hr"].replace(0, np.nan)      # FC moyenne pondérée du jour

    f.add_trace(go.Scatter(
        x=tday.index, y=tday["pace"].rolling(smooth, min_periods=2, center=True).mean(),
        mode="lines", name=f"Tendance allure ({smooth} j. couru)",
        line=dict(color=C["pace"], width=3.5, shape="spline", smoothing=0.8),
        connectgaps=True, hoverinfo="skip"))
    f.add_trace(go.Scatter(
        x=tday.index, y=tday["bpm"].rolling(smooth, min_periods=2, center=True).mean(),
        mode="lines", name=f"Tendance FC ({smooth} j. couru)",
        line=dict(color=C["hr"], width=3.5, shape="spline", smoothing=0.8, dash="dot"),
        connectgaps=True, hoverinfo="skip"), secondary_y=True)

    tv, tt = pace_ticks(d["Allure (min/km)"])
    f.update_yaxes(title_text="Allure (min/km)", autorange="reversed",
                   tickvals=tv, ticktext=tt, secondary_y=False)
    f.update_yaxes(title_text="FC moyenne (bpm)", showgrid=False,
                   automargin=True, tickfont=dict(color=C["muted"], size=11.5),
                   title_font=dict(color=C["muted"], size=12), secondary_y=True)
    f.update_xaxes(title_text="Date", tickformat="%d %b")
    f.update_layout(title="Allure & fréquence cardiaque · <i>objectif : la bleue monte, la rouge descend</i>",
                    hovermode="closest")
    show(f, 480)
    st.caption("💡 Taille des points bleus = distance de la séance. "
               "Une allure qui s'améliore **à FC égale ou plus basse** = vraie progression.")

    # ---- Volume hebdo -------------------------------------
    st.markdown("#### 📅 Volume hebdomadaire")
    wkly = (d.groupby("Semaine")
              .agg(km=("Distance (km)", "sum"), n=("Distance (km)", "size"),
                   mn=("Temps (min)", "sum")).reset_index()
              .set_index("Semaine").asfreq("7D").fillna(0).reset_index())
    wkly["ma4"] = wkly["km"].rolling(4, min_periods=1).mean()

    fv = go.Figure()
    fv.add_bar(x=wkly["Semaine"], y=wkly["km"], name="Volume de la semaine",
               marker=dict(color=C["dist"], opacity=.8, line_width=0),
               text=wkly["km"].map(lambda v: f"{v:.0f}" if v > 0 else ""),
               textposition="outside", textfont=dict(color=C["muted"], size=11),
               customdata=np.stack([wkly["n"], wkly["mn"] / 60], -1),
               hovertemplate="Semaine du %{x|%d/%m}<br><b>%{y:.1f} km</b>"
                             "<br>%{customdata[0]:.0f} séances · %{customdata[1]:.1f} h<extra></extra>")
    fv.add_trace(go.Scatter(x=wkly["Semaine"], y=wkly["ma4"], name="Moyenne 4 semaines",
                            line=dict(color=C["eff"], width=3, shape="spline"), hoverinfo="skip"))
    fv.update_xaxes(title_text="Semaine", tickformat="%d %b", dtick=7 * 86400000)
    fv.update_layout(yaxis_title="km", bargap=.3)
    show(fv, 400)

# ==========================================================
# TAB 2 · PERFORMANCE
# ==========================================================
with tab2:
    e = d.dropna(subset=["Indice efficacité"])
    ma = e["Indice efficacité"].rolling(smooth, min_periods=2, center=True).mean()
    fe = go.Figure()
    fe.add_trace(go.Scatter(x=e["Date"], y=e["Indice efficacité"], mode="markers", name="Séance",
                            marker=dict(size=9, color=e["Distance (km)"], colorscale="Teal",
                                        showscale=True, opacity=.8,
                                        colorbar=dict(title="km", thickness=10, len=.55,
                                                      outlinewidth=0, y=.5)),
                            customdata=np.stack([e["Allure txt"], e["BPM moyen"],
                                                 e["Distance (km)"], d["Ressenti"], d["Température"].round(0)], -1),
                            hovertemplate=(
                                "<b>%{x|%d/%m/%Y}</b><br>"
                                "⚡ %{y:.2f} · 📏 %{customdata[2]:.1f} km<br>"
                                "🏃 %{customdata[0]} /km · ❤️ %{customdata[1]:.0f} bpm<br>"
                                "😊 %{customdata[3]} · 🌡️ %{customdata[4]:.0f}°C"
                                "<extra></extra>"
                            )
                            ))
    fe.add_trace(go.Scatter(x=e["Date"], y=ma, name="Tendance", fill="tonexty",
                            fillcolor="rgba(255,197,61,.08)",
                            line=dict(color=C["eff"], width=3, shape="spline"), hoverinfo="skip"))
    fe.update_xaxes(title_text="Date", tickformat="%d %b")
    fe.update_layout(title="Indice d'efficacité cardiaque (vitesse / FC × 100)", yaxis_title="Indice")
    show(fe, 430)
    st.caption("💡 Plus l'indice monte, plus tu vas vite pour un même coût cardiaque.")
    
    # ==========================================================
        #  [AJOUT] Évolution de la VO2max  (valeur montre + estimations séance)
    # ==========================================================

    st.markdown("#### 🫁 VO2max")

    vprof, vsrc = load_vo2_profile(DATA_DIR, os.path.getmtime(JSON_FILE))
    if len(vprof):
        vp = vprof[(vprof["Date"] >= d["Date"].min().normalize()) &
                   (vprof["Date"] <= tmax.normalize())].copy()
    else:
        vp = vprof.copy()

    # --- estimations brutes séance par séance (champ des activités) ---
    vcol = next((c for c in d.columns if "vo2max" in str(c).lower().replace("_", "")), None)
    vact = pd.DataFrame(columns=["Date", "VO2", "km", "Allure txt"])
    if vcol is not None:
        vser = pd.to_numeric(d[vcol], errors="coerce")
        vser = vser.where(vser > 0)
        for _ in range(3):                               # exports encodés ×10
            if vser.notna().any() and vser.median() > 100:
                vser = vser / 10.0
        vact = (pd.DataFrame({"Date": d["Date"], "VO2": vser, "km": d["Distance (km)"],
                              "Allure txt": d["Allure txt"]})
                .dropna(subset=["VO2"]).sort_values("Date"))

    if vp.empty and vact.empty:
        st.info("Ton export ne contient aucune VO2max exploitable "
                "(ni `MetricsMaxMetData_*.json`, ni champ `vO2MaxValue` dans les activités).")
    else:
        official = not vp.empty
        ref = vp if official else vact
        v_now, v_first = float(ref["VO2"].iloc[-1]), float(ref["VO2"].iloc[0])
        v_lo, v_hi = float(ref["VO2"].min()), float(ref["VO2"].max())
        if not vact.empty:
            v_lo, v_hi = min(v_lo, float(vact["VO2"].min())), max(v_hi, float(vact["VO2"].max()))
        vma = v_now / 3.5                                # VMA ≈ VO2max / 3,5 (km/h)

        q1, q2, q3 = st.columns(3)
        kpi(q1, "VO2max actuelle" if official else "VO2max (estim. séance)",
            f"{v_now:.0f}", "ml/kg/min", pct(v_now, v_first),
            delta_txt="vs début de période", color=C["ok"] if official else C["warn"])
        kpi(q2, "Pic sur la période", f"{float(ref['VO2'].max()):.0f}", "ml/kg/min",
            None, color=C["eff"])
        kpi(q3, "VMA estimée", f"{vma:.1f}", f"km/h · {fmt_pace(60/vma)} /km",
            None, color=C["pace"])
        st.write("")

        fvo = go.Figure()
        if not vact.empty:
            fvo.add_trace(go.Scatter(
                x=vact["Date"], y=vact["VO2"], mode="markers",
                name="Estimation brute de la séance",
                marker=dict(size=7, color=C["muted"], opacity=.55,
                            line=dict(width=.5, color="rgba(255,255,255,.2)")),
                customdata=np.stack([vact["km"], vact["Allure txt"]], -1),
                hovertemplate="<b>%{x|%d/%m/%Y}</b><br>estimation séance "
                              "<b>%{y:.1f}</b> ml/kg/min<br>📏 %{customdata[0]:.1f} km · "
                              "🏃 %{customdata[1]} /km<extra></extra>"))
        if official:
            fvo.add_trace(go.Scatter(
                x=vp["Date"], y=vp["VO2"], mode="lines+markers",
                name="VO2max Garmin (celle de ta montre)",
                line=dict(color=C["ok"], width=3, shape="spline", smoothing=1.2),
                marker=dict(size=6, color=C["ok"],
                            line=dict(width=1, color="rgba(255,255,255,.3)")),
                hovertemplate="<b>%{x|%d/%m/%Y}</b><br>🫁 <b>%{y:.1f}</b> ml/kg/min"
                              "<extra></extra>"))

        pad = max((v_hi - v_lo) * .18, 1.0)
        fvo.update_yaxes(title_text="VO2max (ml/kg/min)", range=[v_lo - pad, v_hi + pad])
        fvo.update_xaxes(title_text="Date", tickformat="%d %b")
        fvo.update_layout(title=f"<i>{v_first:.1f} → {v_now:.1f} ml/kg/min "
                                f"({v_now - v_first:+.1f} sur la période)</i>")
        show(fvo, 400)

        if official:
            st.caption(
                "💡 La **ligne verte** est la VO2max de ton profil Garmin : c'est exactement "
                "le chiffre affiché sur la montre. Les **points gris** "
                "sont l'estimation brute calculée séance par séance : elle est "
                "quasi toujours plus basse, car Garmin lisse et ne retient que les séances "
                "de qualité.")
        else:
            st.warning(
                "⚠️ Aucun fichier `MetricsMaxMetData_*.json` trouvé dans l'export : "
                "seule l'estimation **séance par séance** est affichée, et elle est "
                "typiquement 1 à 3 points **sous** la valeur de ta montre. Vérifie que le "
                "dossier `DI_CONNECT/DI-Connect-Metrics` est bien présent dans le ZIP.")

    # ---- Allure × FC -------------------------------------
    st.markdown("#### 🎯 Allure × fréquence cardiaque")
    sc = d.dropna(subset=["BPM moyen", "Allure (min/km)"])
    fs = go.Figure(go.Scatter(
        x=sc["BPM moyen"], y=sc["Allure (min/km)"], mode="markers", name="Séance",
        marker=dict(size=10 + 10 * (sc["Distance (km)"] / sc["Distance (km)"].max()),
                    color=sc["Date"].astype("int64"), colorscale="Plasma", opacity=.85,
                    line=dict(width=.5, color="rgba(255,255,255,.3)"),
                    colorbar=dict(title="Ancien → Récent", thickness=10, len=.55,
                                  outlinewidth=0, tickvals=[], y=.5)),
        customdata=np.stack([sc["Date"].dt.strftime("%d/%m/%Y"), sc["Allure txt"],
                             sc["Distance (km)"]], -1),
        hovertemplate="<b>%{customdata[0]}</b><br>❤️ %{x:.0f} bpm · 🏃 %{customdata[1]} /km"
                      "<br>📏 %{customdata[2]:.1f} km<extra></extra>"))
    mid = sc["Date"].quantile(.5)
    for label, sub, col in [("Début de période", sc[sc["Date"] <= mid], C["muted"]),
                            ("Période récente", sc[sc["Date"] > mid], C["ok"])]:
        if len(sub) > 3:
            a, b = np.polyfit(sub["BPM moyen"], sub["Allure (min/km)"], 1)
            xs = np.linspace(sub["BPM moyen"].min(), sub["BPM moyen"].max(), 20)
            fs.add_trace(go.Scatter(x=xs, y=a * xs + b, mode="lines", name=label,
                                    line=dict(color=col, width=2.5, dash="dash"), hoverinfo="skip"))
    tv, tt = pace_ticks(sc["Allure (min/km)"])
    fs.update_yaxes(autorange="reversed", tickvals=tv, ticktext=tt, title_text="Allure (min/km)")
    fs.update_xaxes(title_text="FC moyenne (bpm)")
    fs.update_layout(title="<i>La droite verte doit passer au-dessus de la grise</i>")
    show(fs, 430)

    # ---- Distributions -----------------------------------
    st.markdown("#### 📐 Répartition des allures")
    
    p = d["Allure (min/km)"].replace([np.inf, -np.inf], np.nan).dropna()

    if len(p) >= 2:
        BIN = 15 / 60                                   # paquets de 15 secondes
        lo = np.floor(p.min() / BIN) * BIN
        hi = np.ceil(p.max() / BIN) * BIN + BIN / 2
        edges = np.arange(lo, hi, BIN)
        
        if len(edges) < 2:
            edges = np.array([lo, lo + BIN])
            
        idx = np.clip(np.digitize(p, edges) - 1, 0, len(edges) - 2)
        counts = np.bincount(idx, minlength=len(edges) - 1)
        kms = np.bincount(idx, weights=d.loc[p.index, "Distance (km)"].values,
                          minlength=len(edges) - 1)
        centers = edges[:-1] + BIN / 2
        ranges = [f"{fmt_pace(edges[i])} – {fmt_pace(edges[i+1])}" for i in range(len(counts))]
        med = p.median()
        pace_txt = np.array([fmt_pace(c) for c in centers])
        
        fh = go.Figure(go.Bar(
            x=centers, y=counts, width=BIN * 0.9,
            marker=dict(color=counts, colorscale=[[0, "#2A4A8C"], [1, C["pace"]]],
                        line_width=0, showscale=False),
            customdata=np.stack([ranges, kms], -1),
            hovertemplate="🏃 Allure <b>%{customdata[0]}</b> /km<br>"
                          "%{y} séance(s) · %{customdata[1]:.1f} km<extra></extra>",
            text=[str(c) if c > 0 else "" for c in counts],
            textposition="outside", textfont=dict(color=C["muted"], size=11),
        ))
        # repère sur l'allure médiane
        fh.add_vline(x=med, line=dict(color=C["eff"], width=2, dash="dash"),
                     annotation_text=f"médiane {fmt_pace(med)}/km",
                     annotation_position="top right",
                     annotation_font=dict(color=C["eff"], size=11))
        tv, tt = pace_ticks(p, .25)                     # étiquettes toutes les 15 s
        fh.update_xaxes(tickvals=tv, ticktext=tt, title_text="Allure (min/km)")
        fh.update_yaxes(title_text="Nb de séances",
                        range=[0, max(counts.max() * 1.18, 1)])
        show(fh, 340)
        st.caption(f"💡 Allure médiane **{fmt_pace(med)}/km** · la plus rapide "
                   f"**{fmt_pace(p.min())}/km** · la plus lente **{fmt_pace(p.max())}/km**.")
                   
    
    st.markdown("#### 📏 Allure selon la distance")
    fd = go.Figure(go.Scatter(
        x=d["Distance (km)"], y=d["Allure (min/km)"], mode="markers",
        marker=dict(size=11, color=d["BPM moyen"], colorscale="Inferno", 
                    reversescale = True, opacity=.85,
                    line=dict(width=.5, color="rgba(255,255,255,.25)"),
                    colorbar=dict(title="bpm", thickness=10, len=.55, outlinewidth=0, y=.5)),
        customdata=np.stack([d["Allure txt"], d["Date"].dt.strftime("%d/%m/%Y")], -1),
        hovertemplate="%{x:.1f} km · %{customdata[0]} /km<br>%{customdata[1]}<extra></extra>"))
    tv, tt = pace_ticks(d["Allure (min/km)"], .25)
    fd.update_yaxes(autorange="reversed", tickvals=tv, ticktext=tt, title_text="Allure (min/km)")
    fd.update_xaxes(title_text="Distance (km)")
    show(fd, 330)

    # ==========================================================
    #  [AJOUT] Duo Cadence × Longueur de foulée selon l'allure
    # ==========================================================
    st.divider()
    st.markdown("#### 👟 Biomécanique · Cadence × longueur de foulée selon l'allure")

    bio = d.dropna(subset=["Cadence (ppm)", "Foulée (m)", "Allure (min/km)"]).copy()
    # On retire les valeurs d'allure extrêmes (marche / pauses non coupées) pour garder une lecture nette
    if len(bio) >= 5:
        p_lo, p_hi = bio["Allure (min/km)"].quantile([0.01, 0.98])
        bio = bio[bio["Allure (min/km)"].between(max(p_lo - 0.15, 2.2), min(p_hi + 0.25, 9.5))]

    if len(bio) < 4:
        st.info("Pas assez de données de cadence / longueur de foulée dans cet export Garmin "
                "(champs `avgRunCadence` et `avgStrideLength`).")
    else:
        b1, b2, b3 = st.columns(3)
        kpi(b1, "Cadence médiane", f"{bio['Cadence (ppm)'].median():.0f}", "ppm",
            None, color=C["pace"])
        kpi(b2, "Foulée médiane", f"{bio['Foulée (m)'].median():.2f}", "m",
            None, color=C["dist"])
        # Gain relatif entre le quart le plus lent et le quart le plus rapide
        q_slow = bio[bio["Allure (min/km)"] >= bio["Allure (min/km)"].quantile(0.75)]
        q_fast = bio[bio["Allure (min/km)"] <= bio["Allure (min/km)"].quantile(0.25)]
        if len(q_slow) >= 2 and len(q_fast) >= 2:
            d_cad = (q_fast["Cadence (ppm)"].mean() / q_slow["Cadence (ppm)"].mean() - 1) * 100
            d_str = (q_fast["Foulée (m)"].mean() / q_slow["Foulée (m)"].mean() - 1) * 100
            tot_gain = max(abs(d_cad) + abs(d_str), 1e-6)
            part_str = abs(d_str) / tot_gain * 100
            style_lbl = ("Foulée dominante" if part_str > 62
                         else "Cadence dominante" if part_str < 38
                         else "Équilibré foulée / cadence")
            kpi(b3, "Levier d'accélération", f"{d_str:+.0f}% foulée",
                f"· {d_cad:+.0f}% cad. ({style_lbl})", None, color=C["eff"])
        else:
            kpi(b3, "Séances analysées", f"{len(bio)}", "runs", None, color=C["eff"])
        st.write("")

        # Découpage en tranches d'allure de 15 s/km (du plus lent à gauche vers le plus rapide à droite)
        STEP_P = 0.25   # 15 secondes
        p_min_b = np.floor(bio["Allure (min/km)"].min() / STEP_P) * STEP_P
        p_max_b = np.ceil(bio["Allure (min/km)"].max() / STEP_P) * STEP_P + 1e-9
        bins_p = np.arange(p_min_b, p_max_b + STEP_P, STEP_P)
        bio["p_bin"] = pd.cut(bio["Allure (min/km)"], bins=bins_p, right=False)
        grp_b = (bio.groupby("p_bin", observed=True)
                    .agg(pace=("Allure (min/km)", "mean"),
                         cad=("Cadence (ppm)", "mean"),
                         cad_sd=("Cadence (ppm)", "std"),
                         stride=("Foulée (m)", "mean"),
                         n=("Cadence (ppm)", "size"))
                    .reset_index())
        # Tranches ayant au moins 2 séances pour une courbe de tendance propre (ou 1 si peu de séances)
        min_n = 2 if len(bio) >= 12 else 1
        grp_b = grp_b[grp_b["n"] >= min_n].sort_values("pace", ascending=False)

        fbio = make_subplots(specs=[[{"secondary_y": True}]])

        # Nuages de points en arrière-plan (séances individuelles)
        cd_bio = np.stack([
            bio["Date"].dt.strftime("%d/%m/%Y"),
            bio["Allure txt"],
            bio["Cadence (ppm)"],
            bio["Foulée (m)"],
            bio["Distance (km)"],
        ], axis=-1)

        fbio.add_trace(go.Scatter(
            x=bio["Allure (min/km)"], y=bio["Cadence (ppm)"],
            mode="markers", name="Cadence (séance)",
            marker=dict(size=7, color=C["pace"], opacity=0.30),
            customdata=cd_bio,
            hovertemplate="<b>%{customdata[0]}</b> · 📏 %{customdata[4]:.1f} km<br>"
                          "🏃 Allure <b>%{customdata[1]}</b> /km<br>"
                          "👟 Cadence <b>%{customdata[2]:.0f}</b> ppm · "
                          "📐 Foulée <b>%{customdata[3]:.2f}</b> m<extra></extra>",
        ), secondary_y=False)

        fbio.add_trace(go.Scatter(
            x=bio["Allure (min/km)"], y=bio["Foulée (m)"],
            mode="markers", name="Foulée (séance)",
            marker=dict(size=7, color=C["dist"], opacity=0.30, symbol="diamond"),
            customdata=cd_bio,
            hovertemplate="<b>%{customdata[0]}</b> · 📏 %{customdata[4]:.1f} km<br>"
                          "🏃 Allure <b>%{customdata[1]}</b> /km<br>"
                          "📐 Foulée <b>%{customdata[3]:.2f}</b> m · "
                          "👟 Cadence <b>%{customdata[2]:.0f}</b> ppm<extra></extra>",
        ), secondary_y=True)

        # Courbes moyennes par tranche d'allure
        if len(grp_b) >= 2:
            grp_b["pace_lbl"] = grp_b["pace"].map(fmt_pace)
            fbio.add_trace(go.Scatter(
                x=grp_b["pace"], y=grp_b["cad"],
                mode="lines+markers", name="Cadence moyenne (ppm)",
                line=dict(color=C["pace"], width=3.5, shape="spline", smoothing=0.7),
                marker=dict(size=9, color=C["pace"],
                            line=dict(width=1.5, color="rgba(255,255,255,.6)")),
                customdata=np.stack([grp_b["pace_lbl"], grp_b["stride"], grp_b["n"]], axis=-1),
                hovertemplate="Tranche ~<b>%{customdata[0]}</b> /km (%{customdata[2]:.0f} séances)<br>"
                              "👟 Cadence moy. : <b>%{y:.0f} ppm</b><br>"
                              "📐 Foulée moy. : %{customdata[1]:.2f} m<extra></extra>",
            ), secondary_y=False)

            fbio.add_trace(go.Scatter(
                x=grp_b["pace"], y=grp_b["stride"],
                mode="lines+markers", name="Foulée moyenne (m)",
                line=dict(color=C["dist"], width=3.5, shape="spline", smoothing=0.7),
                marker=dict(size=9, symbol="diamond", color=C["dist"],
                            line=dict(width=1.5, color="rgba(255,255,255,.6)")),
                customdata=np.stack([grp_b["pace_lbl"], grp_b["cad"], grp_b["n"]], axis=-1),
                hovertemplate="Tranche ~<b>%{customdata[0]}</b> /km (%{customdata[2]:.0f} séances)<br>"
                              "📐 Foulée moy. : <b>%{y:.2f} m</b><br>"
                              "👟 Cadence moy. : %{customdata[1]:.0f} ppm<extra></extra>",
            ), secondary_y=True)

        # Repère cadence 180 ppm si pertinent dans la plage
        if bio["Cadence (ppm)"].max() >= 172 and bio["Cadence (ppm)"].min() <= 185:
            fbio.add_hline(y=180, line=dict(color="rgba(91,143,249,.30)", width=1.2, dash="dot"),
                           annotation_text="repère 180 ppm", annotation_position="top left",
                           annotation_font=dict(color=C["pace"], size=10.5),
                           secondary_y=False)

        tv_b, tt_b = pace_ticks(bio["Allure (min/km)"], 0.25)
        # Axe X inversé : lent à gauche -> rapide à droite
        fbio.update_xaxes(autorange="reversed", tickvals=tv_b, ticktext=tt_b,
                          title_text="Allure (min/km)  —  lent ⟶ rapide")
        fbio.update_yaxes(title_text="Cadence (pas / min)", secondary_y=False,
                          title_font=dict(color=C["pace"], size=12),
                          tickfont=dict(color=C["pace"], size=11.5))
        fbio.update_yaxes(title_text="Longueur de foulée (m)", showgrid=False, secondary_y=True,
                          title_font=dict(color=C["dist"], size=12),
                          tickfont=dict(color=C["dist"], size=11.5))
        fbio.update_layout(
            title="<i>De gauche à droite, comment tu accélères : fréquence des pas (bleue) vs amplitude (turquoise)</i>",
            hovermode="closest",
        )
        show(fbio, 450)
        st.caption("💡 **Vitesse = Cadence × Longueur de foulée.** "
                   "Idéalement, les deux courbes montent ensemble vers la droite : "
                   "si seule la foulée s'allonge à haute vitesse tandis que la cadence plafonne bas (< 165 ppm), "
                   "attention au risque de *sur-foulée* (attaque talon devant le centre de gravité).")


# ==========================================================
# TAB RECORDS · RECORDS & LEUR PROGRESSION
# ==========================================================
with tab_rec:
    # Les records se lisent toujours sur l'intégralité de l'historique running (`runs`)
    pr_data = extract_pr_history(runs)

    if not pr_data:
        st.info("Aucun record exploitable trouvé dans l'historique (distances insuffisantes ou données absentes).")
    else:
        # ---- Recherche du dernier record battu (toutes distances confondues) ----
        latest_events = []
        for dist_lbl, info in pr_data.items():
            prs_df = info["prs"]
            # Si le record a été établi ou battu, on prend sa date actuelle
            last_row = prs_df.iloc[-1]
            latest_events.append({
                "label": dist_lbl,
                "date": last_row["Date"],
                "sec": last_row["sec"],
                "pace": last_row["pace"],
                "gain": last_row["gain"],
                "n_broken": info["n_broken"],
            })
        latest_events.sort(key=lambda x: x["date"], reverse=True)
        last_pr = latest_events[0]

        ref_today = pd.Timestamp(date.today())
        # Si l'export est plus récent ou dans le futur/passé, on calcule par rapport à aujourd'hui
        days_since = max(int((ref_today - last_pr["date"].normalize()).days), 0)
        days_vs_last_run = max(int((runs["Date"].max().normalize() - last_pr["date"].normalize()).days), 0)

        if days_since <= 30:
            rec_col, rec_ico = C["ok"], "🔥"
        elif days_since <= 120:
            rec_col, rec_ico = C["eff"], "⚡"
        else:
            rec_col, rec_ico = C["pace"], "🏆"

        gain_str = (f" · gain −{fmt_chrono(last_pr['gain'])}"
                    if pd.notna(last_pr["gain"]) and last_pr["gain"] > 0 else " · record inaugural")
        when_txt = ("Aujourd'hui !" if days_since == 0
                    else "Hier !" if days_since == 1
                    else f"Il y a {days_since} jours")

        # ---- Carte mise en avant : Dernier record battu + synthèse ----
        c_last, c_tot, c_src = st.columns([1.8, 1.1, 1.1])
        c_last.markdown(
            f'<div class="kpi" style="--acc:{rec_col}">'
            f'<div class="kpi-lab">Dernier record battu</div>'
            f'<div class="kpi-val" style="color:{rec_col}">{rec_ico} {when_txt} '
            f'<small>· sur {last_pr["label"]} ({fmt_chrono(last_pr["sec"])})</small></div>'
            f'<div class="kpi-dlt" style="color:{C["muted"]}">'
            f'Le {last_pr["date"]:%d/%m/%Y} à {fmt_pace(last_pr["pace"])}/km{gain_str} '
            f'({days_vs_last_run} j avant ta dernière sortie)</div></div>',
            unsafe_allow_html=True,
        )

        total_improvements = sum(v["n_broken"] for v in pr_data.values())
        kpi(c_tot, "Records améliorés", f"{total_improvements}", "fois au total",
            None, color=C["eff"])

        n_exact_cols = sum(1 for v in pr_data.values() if v["source_col"] is not None)
        src_label = ("Splits Garmin" if n_exact_cols == len(pr_data)
                     else f"{n_exact_cols}/{len(pr_data)} splits Garmin" if n_exact_cols > 0
                     else "Séances complètes")
        c_src.markdown(
            f'<div class="kpi" style="--acc:{C["dist"]}">'
            f'<div class="kpi-lab">Source de détection</div>'
            f'<div class="kpi-val">{src_label}</div>'
            f'<div class="kpi-dlt" style="color:{C["muted"]}">'
            f'Historique complet ({len(runs)} courses analysées)</div></div>',
            unsafe_allow_html=True,
        )
        st.write("")

        # ---- Cartes des 5 distances phares (1 km, 5 km, 10 km, Semi, Marathon) ----
        st.markdown("#### 🥇 Tes meilleures marques actuelles")
        pr_cols = st.columns(len(PR_SPECS))
        PR_PALETTE = {
            "1 km": "#38BDF8",
            "5 km": "#5B8FF9",
            "10 km": "#36CFC9",
            "Semi": "#FFC53D",
            "Marathon": "#FF6B6B",
        }

        for col_ui, (lbl, d_km, _, _) in zip(pr_cols, PR_SPECS):
            p_col = PR_PALETTE.get(lbl, C["pace"])
            if lbl not in pr_data:
                col_ui.markdown(
                    f'<div class="kpi" style="--acc:{C["muted"]};opacity:.55">'
                    f'<div class="kpi-lab">{lbl}</div>'
                    f'<div class="kpi-val">—</div>'
                    f'<div class="kpi-dlt flat">Aucune distance ≥ {d_km:g} km</div></div>',
                    unsafe_allow_html=True,
                )
            else:
                inf = pr_data[lbl]
                tot_gain_sec = inf["first_sec"] - inf["best_sec"]
                sub_txt = (f"▼ −{fmt_chrono(tot_gain_sec)} depuis le 1er ({inf['n_broken']}× battu)"
                           if inf["n_broken"] > 0 else "1re marque de référence")
                cls_g = "up" if inf["n_broken"] > 0 else "flat"
                col_ui.markdown(
                    f'<div class="kpi" style="--acc:{p_col}">'
                    f'<div class="kpi-lab">{lbl} · {inf["best_date"]:%d/%m/%Y}</div>'
                    f'<div class="kpi-val">{fmt_chrono(inf["best_sec"])}'
                    f'<small> ({fmt_pace(inf["best_pace"])}/km)</small></div>'
                    f'<div class="kpi-dlt {cls_g}">{sub_txt}</div></div>',
                    unsafe_allow_html=True,
                )

        st.write("")
        st.divider()

        # ---- Graphique 1 : Vue d'ensemble en escalier de TOUTES les distances (en allure ou gain %) ----
        st.markdown("#### 🪜 Progression en escalier de tes records")

        ctrl1, ctrl2 = st.columns([1.4, 2.0])
        view_mode = ctrl1.radio(
            "Mode d'affichage",
            ["Vue globale (allure /km)", "Détail chrono d'une distance"],
            horizontal=True,
        )

        end_line_dt = runs["Date"].max()

        if view_mode == "Vue globale (allure /km)":
            avail_dists = list(pr_data.keys())
            sel_dists = ctrl2.multiselect(
                "Distances affichées",
                options=avail_dists,
                default=avail_dists,
            )

            f_step = go.Figure()
            all_paces = []

            for lbl in sel_dists:
                inf = pr_data[lbl]
                prs_df = inf["prs"].copy()
                col_l = PR_PALETTE.get(lbl, C["pace"])

                # Marche d'escalier prolongée jusqu'à la dernière date connue (record toujours actif)
                xs = list(prs_df["Date"])
                ys = list(prs_df["pace"])
                all_paces.extend(ys)

                # Trace des points où un record tombe
                cd_pr = np.stack([
                    prs_df["Date"].dt.strftime("%d/%m/%Y"),
                    prs_df["sec"].map(fmt_chrono),
                    prs_df["pace"].map(fmt_pace),
                    prs_df["gain"].map(lambda g: f"−{fmt_chrono(g)}" if pd.notna(g) and g > 0 else "1er record"),
                    prs_df["run_km"],
                    np.where(prs_df["exact"], "Split Garmin exact", "Allure moy. séance"),
                ], axis=-1)

                # Escalier prolongé jusqu'à aujourd'hui / dernière course
                xs_ext = xs + ([end_line_dt] if end_line_dt > xs[-1] else [])
                ys_ext = ys + ([ys[-1]] if end_line_dt > xs[-1] else [])

                f_step.add_trace(go.Scatter(
                    x=xs_ext, y=ys_ext,
                    mode="lines",
                    name=f"{lbl} ({fmt_chrono(inf['best_sec'])})",
                    line=dict(color=col_l, width=3, shape="hv"),
                    hoverinfo="skip",
                    legendgroup=lbl,
                ))

                f_step.add_trace(go.Scatter(
                    x=xs, y=ys,
                    mode="markers",
                    name=lbl,
                    showlegend=False,
                    legendgroup=lbl,
                    marker=dict(size=10, color=col_l, symbol="star-diamond",
                                line=dict(width=1.5, color="#0E1117")),
                    customdata=cd_pr,
                    hovertemplate=(f"<b>🏆 Record {lbl}</b> · %{{customdata[0]}}<br>"
                                   "⏱️ Chrono : <b>%{customdata[1]}</b> (%{customdata[2]} /km)<br>"
                                   "📉 Progression : <b>%{customdata[3]}</b><br>"
                                   "📏 Sortie de %{customdata[4]:.1f} km · <i>%{customdata[5]}</i>"
                                   "<extra></extra>"),
                ))

            if all_paces:
                tv_p, tt_p = pace_ticks(pd.Series(all_paces), 0.25)
                f_step.update_yaxes(autorange="reversed", tickvals=tv_p, ticktext=tt_p,
                                    title_text="Allure record (min/km)")
            f_step.update_xaxes(title_text="Date", tickformat="%b %Y")
            f_step.update_layout(
                title="<i>Chaque marche vers le haut correspond à un nouveau record personnel battu</i>",
                hovermode="closest",
            )
            show(f_step, 460)
            st.caption("💡 L'axe vertical est exprimé en **allure (min/km)** pour superposer du 1 km au marathon "
                       "sur le même graphique : plus la marche monte, plus le record est rapide. "
                       "Passe en mode *Détail chrono d'une distance* pour voir tes temps exacts et toutes tes tentatives.")

        else:
            avail_dists = list(pr_data.keys())
            chosen = ctrl2.selectbox("Choisis la distance à inspecter", options=avail_dists,
                                     index=min(1, len(avail_dists) - 1))
            inf = pr_data[chosen]
            prs_df = inf["prs"].copy()
            att_df = inf["attempts"].copy()
            col_l = PR_PALETTE.get(chosen, C["pace"])

            f_det = go.Figure()

            # Toutes les séances / splits sur cette distance en arrière-plan (en minutes pour l'axe Y)
            att_min = att_df["sec"] / 60.0
            cd_att = np.stack([
                att_df["Date"].dt.strftime("%d/%m/%Y"),
                att_df["sec"].map(fmt_chrono),
                ((att_df["sec"] / 60.0) / inf["dist_km"]).map(fmt_pace),
                att_df["run_km"],
            ], axis=-1)
            f_det.add_trace(go.Scatter(
                x=att_df["Date"], y=att_min,
                mode="markers", name=f"Meilleur passage {chosen} de la séance",
                marker=dict(size=7, color=C["muted"], opacity=0.38),
                customdata=cd_att,
                hovertemplate=f"<b>%{{customdata[0]}}</b> (sortie de %{{customdata[3]:.1f}} km)<br>"
                              f"⏱️ Passage {chosen} : <b>%{{customdata[1]}}</b> (%{{customdata[2]}} /km)"
                              "<extra></extra>",
            ))

            # Escalier du record personnel
            xs = list(prs_df["Date"])
            ys = list(prs_df["sec"] / 60.0)
            xs_ext = xs + ([end_line_dt] if end_line_dt > xs[-1] else [])
            ys_ext = ys + ([ys[-1]] if end_line_dt > xs[-1] else [])

            f_det.add_trace(go.Scatter(
                x=xs_ext, y=ys_ext,
                mode="lines", name=f"Record {chosen} (escalier)",
                line=dict(color=col_l, width=3.5, shape="hv"),
                hoverinfo="skip",
            ))

            cd_pr = np.stack([
                prs_df["Date"].dt.strftime("%d/%m/%Y"),
                prs_df["sec"].map(fmt_chrono),
                prs_df["pace"].map(fmt_pace),
                prs_df["gain"].map(lambda g: f"−{fmt_chrono(g)}" if pd.notna(g) and g > 0 else "1er record"),
                prs_df["run_km"],
            ], axis=-1)

            f_det.add_trace(go.Scatter(
                x=xs, y=ys,
                mode="markers+text", name="Record battu",
                marker=dict(size=12, color=col_l, symbol="star-diamond",
                            line=dict(width=1.5, color="#0E1117")),
                text=prs_df["sec"].map(fmt_chrono),
                textposition="top right",
                textfont=dict(color=col_l, size=11),
                customdata=cd_pr,
                hovertemplate=(f"<b>🏆 Nouveau record {chosen}</b> · %{{customdata[0]}}<br>"
                               "⏱️ Chrono : <b>%{customdata[1]}</b> (%{customdata[2]} /km)<br>"
                               "📉 Gain : <b>%{customdata[3]}</b> · sortie de %{customdata[4]:.1f} km"
                               "<extra></extra>"),
            ))

            # Ticks formatés en chrono (mm:ss ou h:mm:ss) sur l'axe Y, orienté vers le haut quand le chrono baisse
            y_all = pd.concat([prs_df["sec"] / 60.0,
                               att_min[att_min <= (prs_df["sec"].max() / 60.0) * 1.25]])
            y_lo, y_hi = float(y_all.min()), float(y_all.max())
            span_m = max(y_hi - y_lo, 0.5)
            raw_ticks = np.linspace(max(y_lo - span_m * 0.12, 0.1), y_hi + span_m * 0.10, 7)
            f_det.update_yaxes(
                autorange="reversed",
                range=[y_hi + span_m * 0.12, max(y_lo - span_m * 0.18, 0.05)],
                tickvals=list(raw_ticks),
                ticktext=[fmt_chrono(v * 60.0) for v in raw_ticks],
                title_text=f"Chrono {chosen}",
            )
            f_det.update_xaxes(title_text="Date", tickformat="%b %Y")
            f_det.update_layout(
                title=f"<i>{chosen} : de {fmt_chrono(inf['first_sec'])} à {fmt_chrono(inf['best_sec'])} "
                      f"({len(prs_df)} jalon(s) record sur {len(att_df)} séances éligibles)</i>",
                hovermode="closest",
            )
            show(f_det, 450)

        # ---- Tableau récapitulatif de l'historique des records battus ----
        with st.expander("📜 Historique complet de tous les records battus", expanded=False):
            hist_rows = []
            for lbl, inf in pr_data.items():
                for idx_r, r_pr in inf["prs"].iterrows():
                    hist_rows.append({
                        "Date": r_pr["Date"],
                        "Distance": lbl,
                        "Chrono": fmt_chrono(r_pr["sec"]),
                        "Allure /km": fmt_pace(r_pr["pace"]),
                        "Gain": (f"−{fmt_chrono(r_pr['gain'])}"
                                 if pd.notna(r_pr["gain"]) and r_pr["gain"] > 0 else "1re référence"),
                        "Distance séance": f"{r_pr['run_km']:.1f} km",
                        "FC moy": f"{r_pr['bpm']:.0f} bpm" if pd.notna(r_pr["bpm"]) else "—",
                        "Source": "Split Garmin" if r_pr["exact"] else "Séance complète",
                    })
            if hist_rows:
                hist_df = pd.DataFrame(hist_rows).sort_values("Date", ascending=False)
                st.dataframe(
                    hist_df, use_container_width=True, hide_index=True,
                    column_config={
                        "Date": st.column_config.DatetimeColumn("Date", format="DD/MM/YYYY"),
                    },
                )


# ==========================================================
# TAB 3 · CHARGE & VOLUME
# ==========================================================
with tab3:

    dl = daily.copy()

    dl["aigue"] = dl["Charge"].rolling(7, min_periods=1).sum()

    dl["chronique"] = dl["Charge"].rolling(28, min_periods=7).sum() / 4

    dl["ratio"] = dl["aigue"] / dl["chronique"].replace(0, np.nan)

 

    # ---------- Verdict du jour ----------

    valid = dl.dropna(subset=["ratio"])

    if len(valid):

        r = valid["ratio"].iloc[-1]

        a, ch = valid["aigue"].iloc[-1], valid["chronique"].iloc[-1]

        if r < 0.8:

            verdict, vc, ico = "Semaine allégée — récupération ou baisse de régime", C["muted"], "😴"

        elif r <= 1.3:

            verdict, vc, ico = "Zone optimale — tu progresses sans te cramer", C["ok"], "✅"

        elif r <= 1.5:

            verdict, vc, ico = "Grosse semaine — prévois une semaine plus light après", C["warn"], "⚠️"

        else:

            verdict, vc, ico = "Surcharge — augmentation trop brutale, risque de blessure", C["bad"], "🚨"

 

        v1, v2, v3 = st.columns([1, 1, 2])

        kpi(v1, "Cette semaine (7 j)", f"{a:.0f}", "UA", None, color=C["load"])

        kpi(v2, "Semaine habituelle", f"{ch:.0f}", "UA", None, color=C["dist"])

        v3.markdown(

            f'<div class="kpi" style="--acc:{vc}"><div class="kpi-lab">Ratio actuel</div>'

            f'<div class="kpi-val" style="color:{vc}">{ico} {r:.2f}</div>'

            f'<div class="kpi-dlt" style="color:{C["muted"]}">{verdict}</div></div>',

            unsafe_allow_html=True)

        st.write("")

 

    # ---------- 1. Les deux charges, MÊME axe ----------

    st.markdown("#### 🏋️ Ta charge : cette semaine vs ton habitude")

    fc = go.Figure()

    fc.add_trace(go.Scatter(x=dl.index, y=dl["aigue"], name="Cette semaine (7 derniers jours)",

                            line=dict(color=C["load"], width=2.5), fill="tozeroy",

                            fillcolor="rgba(159,122,234,.18)",

                            hovertemplate="%{x|%d/%m}<br>Semaine : <b>%{y:.0f} UA</b><extra></extra>"))

    fc.add_trace(go.Scatter(x=dl.index, y=dl["chronique"],

                            name="Semaine habituelle (moyenne sur 28 j)",

                            line=dict(color=C["dist"], width=3, dash="dot"),

                            hovertemplate="Habituel : %{y:.0f} UA<extra></extra>"))

    fc.update_xaxes(title_text="Date", tickformat="%d %b")

    fc.update_yaxes(title_text="Charge (UA ≈ min de footing facile)")

    fc.update_layout(hovermode="x unified",

                     title="<i>Violet au-dessus du pointillé = semaine plus dure que d'habitude</i>")

    show(fc, 380)

 

    # ---------- 2. Le ratio seul, avec zones nommées ----------

    st.markdown("#### 🚦 Rythme de progression")

    fr2 = go.Figure()

    for y0, y1, col, lab in [(0, .8, C["muted"], "Sous-charge"),

                             (.8, 1.3, C["ok"], "Optimal"),

                             (1.3, 1.5, C["warn"], "Attention"),

                             (1.5, 2.5, C["bad"], "Risque de blessure")]:

        fr2.add_hrect(y0=y0, y1=y1, line_width=0, fillcolor=col, opacity=.10,

                      annotation_text=lab, annotation_position="right",

                      annotation_font=dict(color=col, size=11))

    fr2.add_trace(go.Scatter(x=dl.index, y=dl["ratio"], name="Ratio",

                             mode="lines", line=dict(color=C["eff"], width=3),

                             hovertemplate="%{x|%d/%m}<br>Ratio : <b>%{y:.2f}</b><extra></extra>"))

    fr2.add_hline(y=1, line=dict(color="rgba(255,255,255,.25)", width=1))

    fr2.update_xaxes(title_text="Date", tickformat="%d %b")

    fr2.update_yaxes(title_text="Semaine actuelle ÷ semaine habituelle", range=[0, 2.2])

    fr2.update_layout(showlegend=False, margin=dict(l=20, r=120, t=40, b=60))

    show(fr2, 330)

    st.caption(f"💡 **1 UA ≈ 1 minute de footing facile.** Charge = durée × intensité "

               f"(×1 à 126 bpm, ×2,3 à 147, ×3,7 à 168, ×5 au-delà de 189 — base FC max {hrmax}). "

               "Les 4 premières semaines de l'historique ne sont pas fiables : "

               "la « semaine habituelle » a besoin de 28 jours pour se calibrer.")

  # ---- Ressenti ------------------------------------------

    if d["Feel"].notna().any():
        st.markdown("#### 😊 Ressenti déclaré")

        cnt = (d.dropna(subset=["Feel"]).groupby("Feel").size().reindex(FEEL_ORDER, fill_value=0))          # ← ordre garanti
        tot = cnt.sum()

        fr = go.Figure(go.Bar(
            x=[f"{FEEL_EMO[v]}<br>{FEEL_NAME[v]}" for v in FEEL_ORDER],
            y=cnt.values,
            marker=dict(color=[FEEL_COL[v] for v in FEEL_ORDER],
                        opacity=.88, line_width=0),
            text=[f"{n}<br><span style='font-size:10px'>{n/tot*100:.0f} %</span>"
                  if n else "" for n in cnt.values],
            textposition="outside", textfont=dict(color=C["muted"], size=12),
            cliponaxis=False,
            hovertemplate="<b>%{x}</b><br>%{y} séance(s)<extra></extra>"))

        fr.update_xaxes(tickfont=dict(size=12), showgrid=False, title_text=None)
        fr.update_yaxes(title_text="Nb de séances",
                        range=[0, max(cnt.max() * 1.28, 1)])
        fr.update_layout(bargap=.45, margin=dict(l=25, r=30, t=50, b=70))
        show(fr, 340)

        moy = (d["Feel"] * 1).mean()
        st.caption(f"💡 Ressenti moyen : **{moy:.0f}/100** · "
                   f"{cnt.loc[[75, 100]].sum()} séance(s) en 🙂/🤩 contre "
                   f"{cnt.loc[[0, 25]].sum()} en 😵/😕.")

    # ==========================================================
    #  [AJOUT] Répartition mensuelle du temps par zone d'intensité
    # ==========================================================
    st.divider()
    st.markdown("#### 🎚️ Où passes-tu ton temps ? · zones d'intensité par mois")

    ZS_SHORT = ["Z1", "Z2", "Z3", "Z4", "Z5"]
    ZS_COL = ["#94A3B8",   # Z1 · gris
              "#3B82F6",   # Z2 · bleu
              "#4ADE80",   # Z3 · vert
              "#FB923C",   # Z4 · orange
              "#EF4444"]   # Z5 · rouge


    def _z_suffix(c):
        s = "".join(ch for ch in str(c) if ch.isdigit())
        return int(s) if s else -1


    def zone_minutes(df):
        """Minutes par zone (Z1..Z5) pour chaque séance.

        1) champs Garmin `hrTimeInZone_*` s'ils existent → répartition intra-séance (précise)
        2) sinon : toute la durée de la séance est affectée à sa zone de FC moyenne (approx.)
        """
        cols = sorted([c for c in df.columns if str(c).lower().startswith("hrtimeinzone")],
                      key=_z_suffix)
        if len(cols) >= 5:
            raw = df[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
            tot = raw.sum(axis=1)
            ref = pd.to_numeric(df["Temps (min)"], errors="coerce") * 60.0
            m = (tot > 0) & ref.gt(0)
            if int(m.sum()) >= 3:
                k = float(np.nanmedian((tot[m] / ref[m]).to_numpy()))
                div = 60.0 if 0.5 < k < 2.5 else (60_000.0 if k > 100 else 1.0)   # s / ms / min
                mins = raw / div
                if _z_suffix(cols[0]) == 0 and len(cols) >= 6:      # zone 0 fusionnée dans Z1
                    z = pd.concat([mins[cols[0]] + mins[cols[1]]] +
                                  [mins[c] for c in cols[2:6]], axis=1)
                else:
                    z = mins[cols[:5]].copy()
                z.columns = ZS_SHORT
                return z, "garmin"

        z = pd.DataFrame(0.0, index=df.index, columns=ZS_SHORT)
        lab2short = {lab: ZS_SHORT[i] for i, lab in enumerate(zlabs)}
        for i in df.index:
            sh = lab2short.get(df.at[i, "Zone"])
            t = df.at[i, "Temps (min)"]
            if sh is not None and pd.notna(t):
                z.at[i, sh] = float(t)
        return z, "fcmax"


    zmin, zsrc = zone_minutes(d)
    mois = d["Date"].dt.to_period("M").dt.to_timestamp()

    g = zmin.groupby(mois)[ZS_SHORT].sum()
    tot_m = g.sum(axis=1)
    g, tot_m = g[tot_m > 0], tot_m[tot_m > 0]

    if g.empty:
        st.info("Pas assez de données de fréquence cardiaque pour répartir le temps par zone.")
    else:
        nse = d.groupby(mois).size().reindex(g.index).fillna(0)
        share = g.div(tot_m, axis=0) * 100

        MOIS_FR = {1: "janv.", 2: "févr.", 3: "mars", 4: "avr.", 5: "mai", 6: "juin", 7: "juil.",
                   8: "août", 9: "sept.", 10: "oct.", 11: "nov.", 12: "déc."}
        xlab = [f"{MOIS_FR[m.month]} {m.year}<br>"
                f"<span style='font-size:10px;color:{C['muted']}'>"
                f"{int(nse.loc[m])} séances · {tot_m.loc[m]/60:.1f} h</span>" for m in g.index]

        fz = go.Figure()
        for i, zs in enumerate(ZS_SHORT):
            pc, mn = share[zs].to_numpy(), g[zs].to_numpy()
            fz.add_bar(
                x=xlab, y=pc, name=Z_NAME[i],
                #marker=dict(color=Z_HEX[i], opacity=.92, line=dict(width=0)),
                marker=dict(color=ZS_COL[i], opacity=.92, line=dict(width=0)),
                text=[f"{v:.0f} %" if v >= 6 else "" for v in pc],
                textposition="inside", insidetextanchor="middle",
                textfont=dict(color="#0B1220", size=11.5),
                customdata=np.stack([mn, mn / 60], -1),
                hovertemplate=(f"<b>{Z_NAME[i]}</b><br>%{{y:.1f}} % du temps"
                               "<br>%{customdata[0]:.0f} min (%{customdata[1]:.1f} h)<extra></extra>"))

        #fz.add_hline(y=80, line=dict(color="rgba(255,255,255,.45)", width=1.5, dash="dash"),
                     #annotation_text="objectif ≈ 80 % en Z1–Z2-Z3", annotation_position="top right",
         #            annotation_font=dict(color=C["txt"], size=11))
        fz.update_yaxes(title_text="% du temps couru", range=[0, 104],
                        ticksuffix=" %", dtick=20)
        fz.update_xaxes(title_text=None, showgrid=False, tickfont=dict(size=12))
        fz.update_layout(barmode="stack", bargap=.45, hovermode="x unified",
                         #title="<i>Le bas des barres (Z1+Z2+Z3) doit atteindre ~80 % : la base aérobie</i>",
                         margin=dict(l=25, r=30, t=80, b=70))
        show(fz, 470)
        
        st.caption("Temps réel passé dans chaque zone, pas de temps estimé les bornes sont celle de ta montre")


# ==========================================================
# TAB 4 · RESSENTI
# ==========================================================
with tab4:
    # ---- Socle commun à tous les graphiques de l'onglet ----
    fdf = d.dropna(subset=["Feel", "Indice efficacité"]).copy()
    n_tot, n_ok = len(d), len(fdf)

    if n_tot == 0 or n_ok == 0:
        st.info("😶 Aucune séance avec un ressenti renseigné sur la période sélectionnée."
                "Sur ta montre, note ton ressenti en fin de séance "
                "(*Comment vous sentez-vous ?*) : Garmin l'enregistre dans le champ "
                "`Feel` et cet onglet s'activera automatiquement.")
        st.stop()

    if n_ok < 4:
        st.warning(f"⚠️ Seulement **{n_ok} séance(s)** avec un ressenti sur cette période "
                   "— les tendances ne sont pas encore interprétables. "
                   "Élargis la période dans la barre latérale ou continue à renseigner "
                   "ton ressenti (compte ~15 séances pour des conclusions fiables).")

    rho = (fdf[["Feel", "Indice efficacité"]].corr(method="spearman").iloc[0, 1]
           if n_ok >= 4 and fdf["Feel"].nunique() > 1 else np.nan)

    st.caption(f"😊 {n_ok} séance(s) renseignée(s) sur {n_tot} "
               f"({n_ok/n_tot*100:.0f} %) · du {fdf['Date'].min():%d/%m/%Y} "
               f"au {fdf['Date'].max():%d/%m/%Y}")
    st.write("")

    # ==========================================================
    #  Indice d'efficacité × Ressenti
    # ==========================================================
    st.markdown("#### 🤝 Efficacité cardiaque selon le ressenti")

    fdf = d.dropna(subset=["Feel", "Indice efficacité"]).copy()
    n_tot, n_ok = len(d), len(fdf)

    if n_ok < 4:
        st.info(f"Seulement {n_ok} séance(s) avec un ressenti renseigné — "
                "renseigne le champ *Feel* sur ta montre pour activer cette analyse.")
    else:
        rho = fdf[["Feel", "Indice efficacité"]].corr(method="spearman").iloc[0, 1]
        med_all = fdf["Indice efficacité"].median()
        hi = fdf.loc[fdf["Feel"] >= 75, "Indice efficacité"].median()
        lo = fdf.loc[fdf["Feel"] <= 25, "Indice efficacité"].median()

        # ---- KPI de synthèse ----
        q = st.columns(2)
        lab_rho = ("forte" if abs(rho) >= .5 else "modérée" if abs(rho) >= .3 else "faible")
        kpi(q[0], "Corrélation ressenti ↔ efficacité", f"{rho:+.2f}", f"· {lab_rho}",
            None, color=C["ok"] if rho > .3 else C["warn"])
        if pd.notna(hi) and pd.notna(lo) and lo:
            kpi(q[1], "Écart Fort vs Faible", f"{(hi-lo)/lo*100:+.1f}", "%",
                None, color=C["eff"])
        else:
            kpi(q[1], "Écart Fort vs Faible", "—", "", None, color=C["muted"])
        st.write("")

        xpos = {v: i for i, v in enumerate(FEEL_ORDER)}
        rng = np.random.default_rng(7)                  # jitter stable entre 2 reruns
        fig = go.Figure()
        meds, mx = [], []

        for v in FEEL_ORDER:
            sub = fdf[fdf["Feel"] == v]
            if sub.empty:
                meds.append(np.nan)
                continue
            col = FEEL_COL[v]

            # boîte (distribution)
            fig.add_trace(go.Box(
                y=sub["Indice efficacité"], x0=xpos[v], width=.55,
                boxpoints=False, notched=False, whiskerwidth=.5,
                line=dict(color=col, width=2),
                fillcolor=f"rgba({int(col[1:3],16)},{int(col[3:5],16)},{int(col[5:7],16)},.14)",
                hoveron="boxes", showlegend=False,
                name=f"{FEEL_EMO[v]} {FEEL_NAME[v]}",
                hovertemplate=f"<b>{FEEL_EMO[v]} {FEEL_NAME[v]}</b><br>"
                              "médiane %{median:.2f}<br>Q1 %{q1:.2f} · Q3 %{q3:.2f}"
                              "<extra></extra>"))

            # points individuels
            jit = rng.uniform(-.17, .17, len(sub))
            fig.add_trace(go.Scatter(
                x=xpos[v] + jit, y=sub["Indice efficacité"], mode="markers",
                showlegend=False,
                marker=dict(size=7 + 8 * (sub["Distance (km)"] / max(fdf["Distance (km)"].max(), 1e-9)),
                            color=col, opacity=.8,
                            line=dict(width=.8, color="rgba(255,255,255,.35)")),
                customdata=np.stack([sub["Date"].dt.strftime("%d/%m/%Y"), sub["Allure txt"],
                                     sub["Distance (km)"], sub["BPM moyen"]], -1),
                hovertemplate="<b>%{customdata[0]}</b><br>⚡ %{y:.2f}<br>"
                              "🏃 %{customdata[1]} /km · 📏 %{customdata[2]:.1f} km<br>"
                              "❤️ %{customdata[3]:.0f} bpm<extra></extra>"))

            meds.append(sub["Indice efficacité"].median())
            mx.append(len(sub))

        # ligne des médianes = la tendance
        ok = ~np.isnan(meds)
        fig.add_trace(go.Scatter(
            x=np.arange(5)[ok], y=np.array(meds)[ok], mode="lines+markers",
            name="Médiane", line=dict(color=C["txt"], width=2.5, dash="dot"),
            marker=dict(size=11, symbol="diamond", color=C["txt"],
                        line=dict(width=1.5, color=C["bg"])),
            hovertemplate="médiane %{y:.2f}<extra></extra>"))

        fig.add_hline(y=med_all, line=dict(color="rgba(255,255,255,.22)", width=1),
                      annotation_text=f"médiane globale {med_all:.2f}",
                      annotation_position="bottom right",
                      annotation_font=dict(color=C["muted"], size=10.5))

        counts = fdf["Feel"].value_counts()
        fig.update_xaxes(
            tickvals=list(range(5)), range=[-.6, 4.6], showgrid=False,
            ticktext=[f"{FEEL_EMO[v]}<br>{FEEL_NAME[v]}<br>"
                      f"<span style='font-size:10px;color:{C['muted']}'>"
                      f"n = {int(counts.get(v, 0))}</span>" for v in FEEL_ORDER],
            title_text=None)
        fig.update_yaxes(title_text="Indice d'efficacité (vitesse / FC × 100)")
        fig.update_layout(
            title=f"<i>La ligne pointillée doit monter vers la droite — ρ de Spearman = {rho:+.2f}</i>",
            showlegend=False, margin=dict(l=20, r=30, t=75, b=85))
        show(fig, 470)

    st.divider()

    # ==================================================
    #  C · Profil moyen des séances par ressenti
    # ==================================================
    st.markdown("#### 🧩 Profil moyen des séances selon le ressenti")
    if len(fdf) >= 6:
        specs = [("Distance (km)", "km",  "%.1f", False),
                 ("Allure (min/km)", "/km", None, True),
                 ("BPM moyen", "bpm", "%.0f", False),
                 ("Charge", "UA", "%.0f", False)]

        fp = make_subplots(rows=2, cols=2,
                           vertical_spacing=.30, horizontal_spacing=.10,
                           subplot_titles=[f"{s[0]}" for s in specs])

        for i, (m, unit, f_, is_pace) in enumerate(specs):
            r, c = i // 2 + 1, i % 2 + 1
            g = fdf.groupby("Feel")[m].mean().reindex(FEEL_ORDER)
            vals = g.values.astype(float)

            lab = [fmt_pace(v) if is_pace else ("" if pd.isna(v) else f_ % v)
                   for v in vals]

            fp.add_trace(go.Bar(
                x=[FEEL_EMO[v] for v in FEEL_ORDER], y=vals,
                marker=dict(color=[FEEL_COL[v] for v in FEEL_ORDER],
                            opacity=.85, line_width=0),
                text=lab, textposition="outside",
                textfont=dict(color=C["muted"], size=11.5),
                cliponaxis=False,  
                showlegend=False,
                hovertemplate="%{x} → <b>%{text}</b> " + unit + "<extra></extra>"),
                row=r, col=c)

            # ---- plage Y avec marge pour les étiquettes ----
            vmin, vmax = np.nanmin(vals), np.nanmax(vals)
            if not np.isfinite(vmin):
                continue
            span = max(vmax - vmin, vmax * .05, 1e-6)

            if is_pace:
                # axe inversé : le "haut" du graphique = allure rapide
                fp.update_yaxes(range=[vmax + span * .45, vmin - span * .55],
                                row=r, col=c)
            else:
                base = 0 if vmin / max(vmax, 1e-9) < .35 else vmin - span * .55
                fp.update_yaxes(range=[base, vmax + span * .45], row=r, col=c)

            fp.update_yaxes(title_text=unit, showticklabels=False,
                            title_font=dict(color=C["muted"], size=11),
                            row=r, col=c)

            fp.update_xaxes(tickfont=dict(size=19), showgrid=False, row=r, col=c)

        fp.update_layout(bargap=.35,
                         margin=dict(l=25, r=30, t=70, b=50))
        fp.update_annotations(font=dict(size=13.5, color=C["txt"]), yshift=8)
        show(fp, 600)                                   # 520 → 600

        st.caption("💡 De gauche à droite : 😵 très faible → 🤩 très fort. "
                   "Sur le graphique **Allure**, plus la barre est haute, plus tu cours vite. "
                   "Si tes 😵 correspondent aux séances les plus longues ou intenses, c'est normal. "
                   "Si tes 😵 arrivent sur des footings courts et faciles, regarde du côté de la "
                   "récupération (sommeil, charge cumulée).")


# ==========================================================
# TAB 5 · SÉANCES
# ==========================================================
with tab5:
    _extra_cols = [c for c in ("Cadence (ppm)", "Foulée (m)") if c in d.columns and d[c].notna().any()]
    tbl = d.sort_values("Date", ascending=False)[[
        "Date", "Distance (km)", "Temps (min)", "Allure txt", "BPM moyen",
        "%FCmax", "Zone", "Indice efficacité"] + _extra_cols + [
        "Température", "Ressenti", "Effet entraînement"]].rename(
        columns={"Allure txt": "Allure /km"})
    tbl["Zone"] = tbl["Zone"].astype(str).str.split("  ").str[0]

    st.dataframe(
        tbl, use_container_width=True, hide_index=True, height=600,
        column_config={
            "Date": st.column_config.DatetimeColumn("Date", format="DD/MM/YYYY HH:mm"),
            "Distance (km)": st.column_config.ProgressColumn(
                "Distance", format="%.1f km", min_value=0,
                max_value=float(tbl["Distance (km)"].max())),
            "Temps (min)": st.column_config.NumberColumn("Durée", format="%.0f min"),
            "BPM moyen": st.column_config.NumberColumn("FC moy", format="%.0f bpm"),
            "%FCmax": st.column_config.NumberColumn("% FCmax", format="%.0f %%"),
            "Indice efficacité": st.column_config.NumberColumn("Indice", format="%.2f"),
            "Cadence (ppm)": st.column_config.NumberColumn("Cadence", format="%.0f ppm"),
            "Foulée (m)": st.column_config.NumberColumn("Foulée", format="%.2f m"),
            "Température": st.column_config.NumberColumn("Temp.", format="%.0f °C"),
        })