#!/usr/bin/env python3
# ------------------------------------------------------------
# BRISTAR DATA 2025 - Panel de Performance Social
# Python + Streamlit + pandas + plotly.express
# ------------------------------------------------------------
# Requisitos:
#   pip install streamlit pandas plotly
# Ejecución:
#   streamlit run app.py
# ------------------------------------------------------------

import io
import re
import math
import base64
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# =========================
# CONFIG & THEME
# =========================
st.set_page_config(
    page_title="BRISTAR DATA 2025 – Panel de Performance Social",
    page_icon="🧼",
    layout="wide",
)

# Plotly dark
px.defaults.template = "plotly_dark"

# =========================
# CONSTANTES
# =========================
CSV_URL_DEFAULT = "https://docs.google.com/spreadsheets/d/1wZlbY-avED0K6WfsQNcKaMcSAThtYtuIyI4HsG4nOPg/export?format=csv&gid=0"

MONTHS_ORDER = [
    "ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO",
    "JULIO", "AGOSTO", "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"
]
MONTH_REGEX = re.compile(r"^(ENERO|FEBRERO|MARZO|ABRIL|MAYO|JUNIO|JULIO|AGOSTO|SEPTIEMBRE|OCTUBRE|NOVIEMBRE|DICIEMBRE)$", re.IGNORECASE)

CANONICAL_COLS = [
    "PLATAFORMA", "IMPORTE GASTADO", "ALCANCE", "IMPRESIONES", "FRECUENCIA",
    "CPM", "CPA", "REACCIONES NOTABLES", "REACCIONES X PERSONA",
    "REACCIONES X IMPRESIONES", "REACCIONES", "COMENTARIOS",
    "COMPARTIDAS", "GUARDADAS", "FOLLOWERS"
]

# Sinónimos a canónicos (por si vinieran pequeñas variaciones)
HEADER_ALIASES = {
    "PLATAFORMA": "PLATAFORMA",
    "IMPORTE GASTADO": "IMPORTE GASTADO",
    "IMPORTE": "IMPORTE GASTADO",
    "ALCANCE": "ALCANCE",
    "IMPRESIONES": "IMPRESIONES",
    "FRECUENCIA": "FRECUENCIA",
    "CPM": "CPM",
    "CPA": "CPA",
    "REACCIONES NOTABLES": "REACCIONES NOTABLES",
    "REACCIONES X PERSONA": "REACCIONES X PERSONA",
    "REACCIONES POR PERSONA": "REACCIONES X PERSONA",
    "REACCIONES X IMPRESIONES": "REACCIONES X IMPRESIONES",
    "REACCIONES POR IMPRESIONES": "REACCIONES X IMPRESIONES",
    "REACCIONES": "REACCIONES",
    "COMENTARIOS": "COMENTARIOS",
    "COMPARTIDAS": "COMPARTIDAS",
    "GUARDADAS": "GUARDADAS",
    "FOLLOWERS": "FOLLOWERS",
    "SEGUIDORES": "FOLLOWERS",
}

NUMERIC_COLS = [
    "IMPORTE GASTADO", "ALCANCE", "IMPRESIONES", "FRECUENCIA", "CPM", "CPA",
    "REACCIONES NOTABLES", "REACCIONES X PERSONA", "REACCIONES X IMPRESIONES",
    "REACCIONES", "COMENTARIOS", "COMPARTIDAS", "GUARDADAS", "FOLLOWERS"
]

# =========================
# STYLES (Dark + glassmorphism)
# =========================
DARK_CSS = """
<style>
/* App background */
[data-testid="stAppViewContainer"] {
  background: radial-gradient(1200px circle at 10% 10%, rgba(70,70,80,0.25) 0%, rgba(20,20,30,1) 35%),
              linear-gradient(135deg, #0e1016 0%, #0b0d12 100%);
  color: #e8eaf2;
  font-family: "Inter", system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: rgba(20, 22, 30, 0.75);
  backdrop-filter: blur(10px);
  border-right: 1px solid rgba(150, 150, 180, 0.1);
}

/* Glass cards */
.card {
  background: linear-gradient(180deg, rgba(255,255,255,0.06), rgba(255,255,255,0.03));
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 16px;
  padding: 18px 18px 14px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.25);
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}
.card:hover {
  transform: translateY(-1px);
  border-color: rgba(255,255,255,0.12);
  box-shadow: 0 10px 28px rgba(0,0,0,0.3);
}

/* KPI number */
.kpi {
  font-weight: 700;
  font-size: 1.35rem;
  letter-spacing: 0.2px;
}
.kpi-sub {
  font-size: 0.85rem;
  color: #aab2d0;
}

/* Header */
.header-wrap {
  display: flex;
  gap: 14px;
  align-items: center;
  padding: 8px 12px 4px;
  margin-bottom: 6px;
}
.logo {
  padding: 10px 14px;
  font-weight: 800;
  font-size: 1.0rem;
  letter-spacing: 1.5px;
  border-radius: 12px;
  background: linear-gradient(180deg, rgba(255,255,255,0.14), rgba(255,255,255,0.06));
  border: 1px solid rgba(255,255,255,0.12);
}
.subtitle {
  color: #b8bfd9;
}

/* Small badges */
.badge {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 0.75rem;
  border: 1px solid rgba(255,255,255,0.15);
  background: rgba(255,255,255,0.05);
  color: #cfd6ff;
}

/* Table tweaks */
.styled-table td, .styled-table th {
  color: #e8eaf2 !important;
}
</style>
"""
st.markdown(DARK_CSS, unsafe_allow_html=True)

# =========================
# UTILIDADES
# =========================
def clean_header_value(x: str) -> str:
    if x is None:
        return ""
    s = str(x).replace("\u00A0", " ").strip().upper()
    s = re.sub(r"\s+", " ", s)
    s = s.replace(" POR ", " X ")
    return HEADER_ALIASES.get(s, s)


def detect_month_in_row(row: pd.Series) -> str | None:
    for val in row:
        if pd.isna(val):
            continue
        s = str(val).strip().upper()
        if MONTH_REGEX.match(s):
            return s
    return None


def normalize_es_number(x):
    """Convierte strings estilo es-BO ('15.289,44', 'Bs. 1.200,00') a float."""
    if x is None:
        return np.nan
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip()
    if s == "" or s.upper() in ["NA", "N/A", "NONE", "NULL", "-"]:
        return np.nan
    s = s.replace("\u00A0", " ")  # NBSP
    # Quita prefijo 'Bs.' u otros textos
    s = re.sub(r"(?i)\bbs\.?\s*", "", s)
    s = re.sub(r"(?i)\busd\.?\s*", "", s)
    s = s.replace("%", "")
    # Deja sólo dígitos, . , y - (por seguridad)
    s = re.sub(r"[^0-9\-,\.]", "", s)
    # Quita puntos de miles y cambia coma por punto decimal
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except Exception:
        return np.nan


def fmt_es(n, dec=2):
    """Formatea número con miles '.' y decimales ','."""
    if n is None or (isinstance(n, float) and (math.isnan(n) or math.isinf(n))):
        return "–"
    try:
        s = f"{float(n):,.{dec}f}"
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
        return s
    except Exception:
        return str(n)


def weighted_avg(df, value_col, weight_col):
    if value_col not in df.columns or weight_col not in df.columns:
        return np.nan
    sub = df[[value_col, weight_col]].copy()
    sub = sub.replace([np.inf, -np.inf], np.nan).dropna()
    if sub.empty:
        return np.nan
    w = sub[weight_col].astype(float)
    v = sub[value_col].astype(float)
    ww = w.where(w > 0, 0)
    denom = ww.sum()
    if denom <= 0:
        return np.nan
    return float((v * ww).sum() / denom)


def cpm_from_totals(importe_gastado, impresiones):
    if impresiones and impresiones > 0:
        return (importe_gastado / impresiones) * 1000.0
    return np.nan


def order_months_cat(series):
    return pd.Categorical(series, categories=MONTHS_ORDER, ordered=True)


# =========================
# DATA LOAD & CLEAN
# =========================
@st.cache_data(show_spinner=True)
def load_csv(url: str) -> pd.DataFrame:
    try:
        raw = pd.read_csv(url, header=None, dtype=str, keep_default_na=False, encoding="utf-8")
    except Exception as e:
        try:
            raw = pd.read_csv(url, header=None, dtype=str, keep_default_na=False, encoding="latin-1")
        except Exception as e2:
            raise RuntimeError(f"No se pudo leer el CSV desde la URL.\n\nError: {e2}") from e2
    return raw


def clean_data(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["_month_detected"] = df.apply(detect_month_in_row, axis=1)
    df["Mes"] = df["_month_detected"].ffill()
    df.drop(columns=["_month_detected"], inplace=True)
    mask_header = df.apply(
        lambda r: any(str(x).strip().upper() == "PLATAFORMA" for x in r), axis=1
    )
    if not mask_header.any():
        raise RuntimeError("No se encontró la fila de encabezados (no aparece 'PLATAFORMA').")
    header_idx = mask_header.idxmax()
    header_row_values = df.loc[header_idx].tolist()
    header_clean = [clean_header_value(x) for x in header_row_values]
    header_clean = [h for h in header_clean if h != ""]
    data = df.loc[header_idx + 1:].copy()
    data_columns_slice = list(range(min(len(header_clean), data.shape[1])))
    data = data.iloc[:, data_columns_slice]
    data.columns = header_clean[: len(data.columns)]
    data["Mes"] = df.loc[data.index, "Mes"].astype(str).str.strip().str.upper()
    if "PLATAFORMA" in data.columns:
        data = data[data["PLATAFORMA"].str.strip().str.upper() != "PLATAFORMA"]
        data = data[~data["PLATAFORMA"].str.strip().str.upper().isin(MONTHS_ORDER)]
        data = data[data["PLATAFORMA"].str.strip().str.upper() != "TOTAL"]
    if "PLATAFORMA" in data.columns:
        data["PLATAFORMA"] = data["PLATAFORMA"].astype(str).str.strip().str.title()
    data["Mes"] = data["Mes"].astype(str).str.strip().str.upper()
    for col in CANONICAL_COLS:
        if col not in data.columns:
            data[col] = np.nan
    for col in NUMERIC_COLS:
        if col in data.columns:
            data[col] = data[col].apply(normalize_es_number)
    data["Mes"] = order_months_cat(data["Mes"])
    numeric_subset = [c for c in NUMERIC_COLS if c in data.columns]
    if numeric_subset:
        empty_mask = data[numeric_subset].isna().all(axis=1)
        data = data[~empty_mask]
    data = data.dropna(subset=["Mes"])
    data = data.reset_index(drop=True)
    return data


# =========================
# SIDEBAR: Controles y carga
# =========================
st.sidebar.subheader("📥 Datos")
st.sidebar.caption("Usa el CSV por defecto (Google Sheet) o sube un CSV alternativo con el mismo formato.")

uploaded = st.sidebar.file_uploader("Sube un CSV alternativo", type=["csv"])

with st.sidebar:
    st.divider()
    st.markdown("**Fuente Google Sheet (Hoja 1):**")
    st.code("https://docs.google.com/spreadsheets/d/1wZlbY-avED0K6WfsQNcKaMcSAThtYtuIyI4HsG4nOPg/edit?usp=sharing", language="text")
    st.caption("Lectura CSV: gid=0")

try:
    if uploaded is not None:
        raw_df = pd.read_csv(uploaded, header=None, dtype=str, keep_default_na=False, encoding_errors="ignore")
    else:
        raw_df = load_csv(CSV_URL_DEFAULT)
    df = clean_data(raw_df)
except Exception as e:
    st.error(f"❌ Error cargando/parseando datos.\n\n{e}\n\nVerifica que el CSV sea accesible y tenga los bloques por mes y el encabezado con 'PLATAFORMA'.")
    st.stop()

# =========================
# Sidebar: Filtros
# =========================
st.sidebar.subheader("🎛️ Filtros")
meses = sorted([m for m in df["Mes"].dropna().unique().tolist()], key=lambda x: MONTHS_ORDER.index(str(x)))
plataformas = sorted(df["PLATAFORMA"].dropna().unique().tolist())

sel_meses = st.sidebar.multiselect("Mes", meses, default=meses)
sel_plats = st.sidebar.multiselect("Plataforma", plataformas, default=plataformas)

def safe_minmax(series):
    if series.isna().all():
        return 0.0, 0.0
    return float(np.nanmin(series)), float(np.nanmax(series))

cpm_min, cpm_max = safe_minmax(df["CPM"]) if "CPM" in df.columns else (0.0, 0.0)
cpa_min, cpa_max = safe_minmax(df["CPA"]) if "CPA" in df.columns else (0.0, 0.0)

cpm_range = st.sidebar.slider("Rango CPM (Bs.)", min_value=float(0.0), max_value=float(max(cpm_max, 1.0)), value=(float(cpm_min or 0.0), float(cpm_max or 1.0)), step=0.1)
cpa_range = st.sidebar.slider("Rango CPA (Bs.)", min_value=float(0.0), max_value=float(max(cpa_max, 1.0)), value=(float(cpa_min or 0.0), float(cpa_max or 1.0)), step=0.1)

only_valid = st.sidebar.toggle("Mostrar sólo filas válidas (sin nulos/0 en CPM/CPA/Impresiones)", value=True)
tc = st.sidebar.number_input("Tipo de cambio Bs → USD", min_value=0.0001, value=11.30, step=0.01, help="Se usará para calcular importe_usd = importe_bs / tc")

fdf = df.copy()
fdf = fdf[fdf["Mes"].isin(sel_meses)]
fdf = fdf[fdf["PLATAFORMA"].isin(sel_plats)]
fdf = fdf[(fdf["CPM"].fillna(0) >= cpm_range[0]) & (fdf["CPM"].fillna(0) <= cpm_range[1])]
fdf = fdf[(fdf["CPA"].fillna(0) >= cpa_range[0]) & (fdf["CPA"].fillna(0) <= cpa_range[1])]
if only_valid:
    fdf = fdf[(fdf["CPM"].notna()) & (fdf["CPA"].notna()) & (fdf["IMPRESIONES"].fillna(0) > 0)]
fdf["IMPORTE USD"] = fdf["IMPORTE GASTADO"] / (tc if tc and tc > 0 else np.nan)

# =========================
# HEADER
# =========================
st.markdown(
    """
<div class="header-wrap">
  <div class="logo">BRISTAR DATA 2025</div>
  <div class="subtitle">Panel de Performance Social</div>
  <span class="badge">Dark • Tech • Glass</span>
</div>
""",
    unsafe_allow_html=True,
)

# =========================
# KPIs
# =========================
def kpi_cards(df_view: pd.DataFrame, tc_val: float):
    col1, col2, col3, col4 = st.columns(4)
    col5, col6, col7, col8 = st.columns(4)

    total_gasto_bs = float(df_view["IMPORTE GASTADO"].sum()) if "IMPORTE GASTADO" in df_view else 0.0
    total_gasto_usd = total_gasto_bs / (tc_val if tc_val else np.nan)
    total_alcance = float(df_view["ALCANCE"].sum()) if "ALCANCE" in df_view else 0.0
    total_imps = float(df_view["IMPRESIONES"].sum()) if "IMPRESIONES" in df_view else 0.0

    freq_w = np.nan
    if "FRECUENCIA" in df_view:
        if "ALCANCE" in df_view and df_view["ALCANCE"].fillna(0).sum() > 0:
            freq_w = weighted_avg(df_view, "FRECUENCIA", "ALCANCE")
        elif "IMPRESIONES" in df_view and df_view["IMPRESIONES"].fillna(0).sum() > 0:
            freq_w = weighted_avg(df_view, "FRECUENCIA", "IMPRESIONES")

    cpm_w = cpm_from_totals(total_gasto_bs, total_imps)

    cpa_w = np.nan
    if "CPA" in df_view:
        if "REACCIONES" in df_view and df_view["REACCIONES"].fillna(0).sum() > 0:
            cpa_w = weighted_avg(df_view, "CPA", "REACCIONES")
        elif "IMPRESIONES" in df_view and df_view["IMPRESIONES"].fillna(0).sum() > 0:
            cpa_w = weighted_avg(df_view, "CPA", "IMPRESIONES")

    total_reac = float(df_view["REACCIONES"].sum()) if "REACCIONES" in df_view else 0.0
    total_reac_not = float(df_view["REACCIONES NOTABLES"].sum()) if "REACCIONES NOTABLES" in df_view else 0.0
    total_follows = float(df_view["FOLLOWERS"].sum()) if "FOLLOWERS" in df_view else 0.0

    def card(col, title, value, sub=None, unit=""):
        with col:
            st.markdown(f"""
            <div class="card">
              <div class="kpi">{fmt_es(value)} {unit}</div>
              <div class="kpi-sub">{title}{f" · {sub}" if sub else ""}</div>
            </div>
            """, unsafe_allow_html=True)

    card(col1, "Imp. gastado", total_gasto_bs, "Total", "Bs")
    card(col2, "Imp. gastado (USD)", total_gasto_usd, f"TC: {fmt_es(tc_val,2)}", "USD")
    card(col3, "Alcance", total_alcance, "Aprox. único", "")
    card(col4, "Impresiones", total_imps, "Total", "")
    card(col5, "Frecuencia", freq_w, "Prom. ponderado", "")
    card(col6, "CPM", cpm_w, "Prom. ponderado", "Bs")
    card(col7, "CPA", cpa_w, "Prom. ponderado", "Bs")
    card(col8, "Reacciones / Notables / Followers", f"{fmt_es(total_reac)} / {fmt_es(total_reac_not)} / {fmt_es(total_follows)}", "", "")

kpi_cards(fdf, tc)

st.divider()

# =========================
# Tendencias por mes
# =========================
def monthly_rollup(df_view: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for mes, g in df_view.groupby("Mes", observed=True):
        if g.empty:
            continue
        importe = g["IMPORTE GASTADO"].sum()
        alcance = g["ALCANCE"].sum()
        imps = g["IMPRESIONES"].sum()
        cpm_val = cpm_from_totals(importe, imps)
        freq_val = weighted_avg(g, "FRECUENCIA", "ALCANCE") if g["ALCANCE"].fillna(0).sum() > 0 else weighted_avg(g, "FRECUENCIA", "IMPRESIONES")
        cpa_val = weighted_avg(g, "CPA", "REACCIONES") if g["REACCIONES"].fillna(0).sum() > 0 else weighted_avg(g, "CPA", "IMPRESIONES")
        reac = g["REACCIONES"].sum()
        foll = g["FOLLOWERS"].sum()
        rows.append({
            "Mes": mes,
            "IMPORTE GASTADO": importe,
            "ALCANCE": alcance,
            "IMPRESIONES": imps,
            "FRECUENCIA": freq_val,
            "CPM": cpm_val,
            "CPA": cpa_val,
            "REACCIONES": reac,
            "FOLLOWERS": foll,
        })
    mdf = pd.DataFrame(rows)
    if not mdf.empty:
        mdf = mdf.sort_values("Mes", key=lambda s: s.map({m:i for i,m in enumerate(MONTHS_ORDER)}))
    return mdf

st.subheader("📈 Tendencias por mes")
mdf = monthly_rollup(fdf)
metric_choices = ["IMPORTE GASTADO", "ALCANCE", "IMPRESIONES", "FRECUENCIA", "CPM", "CPA", "REACCIONES", "FOLLOWERS"]
sel_metric_trend = st.selectbox("Métrica", metric_choices, index=0, help="Serie temporal por Mes")
if mdf.empty:
    st.info("No hay datos para los filtros seleccionados.")
else:
    fig = px.line(
        mdf, x="Mes", y=sel_metric_trend, markers=True,
        title=f"Tendencia mensual: {sel_metric_trend.title()}",
    )
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# =========================
# Comparativa por plataforma
# =========================
st.subheader("🆚 Comparativa por plataforma")

def platform_rollup(df_view: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for plat, g in df_view.groupby("PLATAFORMA", observed=True):
        imp_gasto = g["IMPORTE GASTADO"].sum()
        imps = g["IMPRESIONES"].sum()
        alcance = g["ALCANCE"].sum()
        cpm_val = cpm_from_totals(imp_gasto, imps)
        freq_val = weighted_avg(g, "FRECUENCIA", "ALCANCE") if g["ALCANCE"].fillna(0).sum() > 0 else weighted_avg(g, "FRECUENCIA", "IMPRESIONES")
        cpa_val = weighted_avg(g, "CPA", "REACCIONES") if g["REACCIONES"].fillna(0).sum() > 0 else weighted_avg(g, "CPA", "IMPRESIONES")
        reac = g["REACCIONES"].sum()
        foll = g["FOLLOWERS"].sum()
        rows.append({
            "PLATAFORMA": plat,
            "IMPORTE GASTADO": imp_gasto,
            "ALCANCE": alcance,
            "IMPRESIONES": imps,
            "FRECUENCIA": freq_val,
            "CPM": cpm_val,
            "CPA": cpa_val,
            "REACCIONES": reac,
            "FOLLOWERS": foll,
        })
    return pd.DataFrame(rows)

pdf = platform_rollup(fdf)
sel_metric_bar = st.selectbox("Métrica a comparar", metric_choices, index=0)
bar_mode = st.radio("Modo de barras", ["Lado a lado", "Apiladas"], horizontal=True)
if pdf.empty:
    st.info("No hay datos para los filtros seleccionados.")
else:
    fig_bar = px.bar(pdf, x="PLATAFORMA", y=sel_metric_bar, title=f"Comparativa por Plataforma: {sel_metric_bar.title()}")
    fig_bar.update_layout(barmode="group" if bar_mode == "Lado a lado" else "stack",
                          height=420, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# =========================
# Eficiencia y engagement
# =========================
st.subheader("⚙️ Eficiencia y engagement")

if fdf.empty:
    st.info("No hay datos para los filtros seleccionados.")
else:
    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        fig_sc = px.scatter(
            fdf.dropna(subset=["CPM", "CPA", "IMPRESIONES"]),
            x="CPM", y="CPA", color="PLATAFORMA", size="IMPRESIONES",
            hover_data=["Mes", "IMPORTE GASTADO", "ALCANCE", "REACCIONES"],
            title="Dispersión: CPM vs CPA (tamaño = impresiones)"
        )
        fig_sc.update_layout(height=500, margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_sc, use_container_width=True)
    with c2:
        grp = fdf.groupby(["Mes", "PLATAFORMA"], observed=True).agg({
            "REACCIONES X PERSONA": "mean",
            "REACCIONES X IMPRESIONES": "mean"
        }).reset_index()
        if not grp.empty:
            fig_rp = px.bar(
                grp, x="Mes", y="REACCIONES X PERSONA", color="PLATAFORMA",
                title="Reacciones x Persona (prom.) por Mes/Plataforma"
            )
            fig_rp.update_layout(height=240, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_rp, use_container_width=True)

            fig_ri = px.bar(
                grp, x="Mes", y="REACCIONES X IMPRESIONES", color="PLATAFORMA",
                title="Reacciones x Impresiones (prom.) por Mes/Plataforma"
            )
            fig_ri.update_layout(height=240, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(fig_ri, use_container_width=True)
        else:
            st.info("Sin datos para Reacciones x Persona/Impresiones.")

if not fdf.empty:
    grp_cg = fdf.groupby("PLATAFORMA", observed=True).agg({
        "COMENTARIOS": "sum",
        "COMPARTIDAS": "sum",
        "GUARDADAS": "sum"
    }).reset_index()
    mlt = grp_cg.melt(id_vars="PLATAFORMA", var_name="Métrica", value_name="Valor")
    fig_cg = px.bar(mlt, x="PLATAFORMA", y="Valor", color="Métrica",
                    title="Comentarios / Compartidas / Guardadas por Plataforma")
    fig_cg.update_layout(height=380, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig_cg, use_container_width=True)

st.divider()

# =========================
# Chart Builder
# =========================
st.subheader("🧪 Chart Builder (personalizable)")
cols_available = ["Mes", "PLATAFORMA"] + [c for c in CANONICAL_COLS if c in fdf.columns]
x_sel = st.selectbox("Eje X", options=cols_available, index=0)
y_sel = st.selectbox("Eje Y", options=[c for c in CANONICAL_COLS if c in fdf.columns], index=0)
color_sel = st.selectbox("Desagregación (color)", options=["(Ninguno)"] + cols_available, index=0)
chart_type = st.radio("Tipo de gráfico", ["línea", "barras", "área", "scatter"], horizontal=True)

if fdf.empty:
    st.info("No hay datos para los filtros seleccionados.")
else:
    plot_df = fdf.dropna(subset=[x_sel, y_sel])
    color_arg = None if color_sel == "(Ninguno)" else color_sel
    if chart_type == "línea":
        fig_custom = px.line(plot_df, x=x_sel, y=y_sel, color=color_arg, markers=True)
    elif chart_type == "barras":
        fig_custom = px.bar(plot_df, x=x_sel, y=y_sel, color=color_arg)
    elif chart_type == "área":
        fig_custom = px.area(plot_df, x=x_sel, y=y_sel, color=color_arg)
    else:
        fig_custom = px.scatter(plot_df, x=x_sel, y=y_sel, color=color_arg)
    fig_custom.update_layout(height=440, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_custom, use_container_width=True)

st.divider()

# =========================
# Tabla dinámica + Descarga + Subtotales
# =========================
st.subheader("📄 Tabla dinámica")

search_txt = st.text_input("Buscar (Mes/Plataforma/contiene)", "")
sort_col = st.selectbox("Ordenar por", options=["(Ninguno)"] + cols_available + NUMERIC_COLS, index=0)
asc = st.toggle("Ascendente", value=False)

table_df = fdf.copy()
if search_txt.strip():
    mask = pd.Series(False, index=table_df.index)
    for col in ["Mes", "PLATAFORMA"]:
        mask = mask | table_df[col].astype(str).str.contains(search_txt, case=False, na=False)
    table_df = table_df[mask]

if sort_col != "(Ninguno)" and sort_col in table_df.columns:
    table_df = table_df.sort_values(sort_col, ascending=asc)


def styler_color(v, low=None, high=None, invert=False):
    try:
        x = float(v)
    except Exception:
        return ""
    if math.isnan(x):
        return ""
    if low is None or high is None or high == low:
        return ""
    t = (x - low) / (high - low)
    t = max(0.0, min(1.0, t))
    if invert:
        t = 1 - t
    r = int(30 + 160 * t)
    g = int(40 + 100 * (1 - t))
    b = 60
    return f"background-color: rgba({r},{g},{b},0.18);"

if not table_df.empty:
    q_cpm_low, q_cpm_high = table_df["CPM"].quantile(0.25), table_df["CPM"].quantile(0.75)
    q_cpa_low, q_cpa_high = table_df["CPA"].quantile(0.25), table_df["CPA"].quantile(0.75)
    def highlight_cols(s: pd.Series):
        styles = []
        for col in s.index:
            if col == "CPM":
                styles.append(styler_color(s[col], q_cpm_low, q_cpm_high, invert=False))
            elif col == "CPA":
                styles.append(styler_color(s[col], q_cpa_low, q_cpa_high, invert=True))
            else:
                styles.append("")
        return styles
    styled = table_df.style.apply(highlight_cols, axis=1).format(
        {c: lambda x: fmt_es(x, 2) for c in NUMERIC_COLS if c in table_df.columns}
    )
    st.dataframe(styled, use_container_width=True, height=420)
else:
    st.info("No hay filas para mostrar con los filtros actuales.")

csv_bytes = table_df.to_csv(index=False).encode("utf-8-sig")
st.download_button("⬇️ Descargar CSV (filtrado)", data=csv_bytes, file_name="panel_filtrado.csv", mime="text/csv")

st.markdown("**Subtotales por Plataforma**")
sub_plat = table_df.groupby("PLATAFORMA", observed=True).agg({
    "IMPORTE GASTADO": "sum",
    "ALCANCE": "sum",
    "IMPRESIONES": "sum",
    "REACCIONES": "sum",
    "FOLLOWERS": "sum"
}).reset_index()
st.dataframe(sub_plat, use_container_width=True)

st.markdown("**Subtotales por Mes**")
sub_mes = table_df.groupby("Mes", observed=True).agg({
    "IMPORTE GASTADO": "sum",
    "ALCANCE": "sum",
    "IMPRESIONES": "sum",
    "REACCIONES": "sum",
    "FOLLOWERS": "sum"
}).reset_index()
st.dataframe(sub_mes, use_container_width=True)

st.divider()

# =========================
# Análisis extra
# =========================
st.subheader("🧠 Análisis extra")

mo_cols = ["IMPORTE GASTADO", "ALCANCE", "IMPRESIONES", "REACCIONES", "FOLLOWERS"]
mdf2 = monthly_rollup(fdf)
if not mdf2.empty and len(mdf2) >= 2:
    mdf2 = mdf2.sort_values("Mes", key=lambda s: s.map({m:i for i,m in enumerate(MONTHS_ORDER)})).reset_index(drop=True)
    pct = {}
    for c in mo_cols:
        if c in mdf2.columns:
            pct[c] = mdf2[c].pct_change() * 100.0
    mom = pd.DataFrame(pct)
    mom["Mes"] = mdf2["Mes"]
    st.markdown("**MoM % (respecto al mes anterior)**")
    st.dataframe(mom.set_index("Mes").applymap(lambda x: f"{x:.2f}%" if pd.notna(x) else "–"), use_container_width=True)
else:
    st.info("Insuficiente historial para calcular MoM % con los filtros actuales.")

if "CLICKS" in fdf.columns:
    fdf["CPC ESTIMADO"] = fdf["IMPORTE GASTADO"] / fdf["CLICKS"].replace(0, np.nan)
    st.markdown("**CPC estimado** (importe/clicks)")
    st.dataframe(
        fdf[["Mes", "PLATAFORMA", "IMPORTE GASTADO", "CLICKS", "CPC ESTIMADO"]].copy(),
        use_container_width=True,
    )
else:
    st.caption("💡 CPC estimado no disponible (no hay columna 'CLICKS').")

st.text_area("📝 Notas / Insights", placeholder="Escribe aquí hallazgos, hipótesis y próximos pasos…", height=120)
