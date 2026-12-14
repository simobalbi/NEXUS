# ============================================================
#  NEXUS — Value Screener a cascata
#  Universo comprabile da Fineco → filtri in sequenza → lista corta → analisi completa
# ============================================================
from __future__ import annotations
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules import universo as U
from modules.nexus_style import polish, BLUE, BLUE_RGB, INK, SOFT, FAINT, AMBER

# chiave: (etichetta, formato, più alto è meglio)
METRICHE = {
    "pe": ("P/E", "x", False), "fpe": ("P/E prospettico", "x", False), "peg": ("PEG", "x", False),
    "pb": ("P/B", "x", False), "ev_ebit": ("EV/EBIT", "x", False), "ev_ebitda": ("EV/EBITDA", "x", False),
    "ey": ("Rendimento utili (EBIT/EV)", "%", True), "fcf_yield": ("Rendimento free cash flow", "%", True),
    "div_yield": ("Dividendo", "%", True), "graham_mos": ("Sconto su numero di Graham", "%", True),
    "ncav_mcap": ("NCAV / capitalizzazione", "x", True),
    "roic": ("ROIC ultimo anno", "%", True), "roic_avg": ("ROIC medio", "%", True), "roic_min": ("ROIC minimo", "%", True),
    "roe": ("ROE", "%", True), "roc_greenblatt": ("Rendimento sul capitale (Greenblatt)", "%", True),
    "gm": ("Margine lordo", "%", True), "opm": ("Margine operativo", "%", True), "nm": ("Margine netto", "%", True),
    "gm_std": ("Instabilità margine lordo", "%", False), "opm_trend": ("Tendenza margine operativo", "%", True),
    "rev_cagr": ("Crescita ricavi (annua)", "%", True), "eps_cagr": ("Crescita utili per azione (annua)", "%", True),
    "eps_min": ("Utile per azione minimo", "n", True),
    "de": ("Debito / patrimonio", "x", False), "nd_ebitda": ("Debito netto / EBITDA", "x", False),
    "current": ("Current ratio", "x", True), "altman": ("Altman Z", "n", True), "fscore": ("Piotroski F-score", "n", True),
    "mom6": ("Momentum 6 mesi", "%", True), "mom12": ("Momentum 12 mesi", "%", True), "dal_max": ("Distanza dal massimo 52 sett.", "%", True),
    "beta": ("Beta", "n", False), "mcap_usd": ("Capitalizzazione (mld $)", "b", True),
    "quota_ind": ("Quota ricavi nel settore", "%", True), "hhi": ("Concentrazione settore (HHI)", "n", True),
    "moat": ("Punteggio fossato", "n", True), "fragile": ("Punteggio fragilità", "n", False),
    "gb_rank": ("Rango formula magica", "n", False),
}
OPS = {">": lambda s, v: s > v, "≥": lambda s, v: s >= v, "<": lambda s, v: s < v, "≤": lambda s, v: s <= v}


def _lab(k):
    return METRICHE.get(k, (k,))[0]


def _scala(k, v, verso="in"):
    """Il valore scritto dall'utente (es. 15 per 15%) → valore interno (0,15) e viceversa."""
    f = METRICHE.get(k, ("", "n"))[1]
    m = {"%": 100, "b": 1e-9}.get(f, 1)
    return v / m if verso == "in" else v * m


# ── Punteggi derivati (dipendono da tutto l'universo) ─────────────────────────
def arricchisci(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    rev = d["ricavi_usd"].clip(lower=0)
    tot = rev.groupby(d["industria"]).transform("sum")
    d["quota_ind"] = rev / tot.replace(0, np.nan)
    d["hhi"] = (d["quota_ind"] ** 2).groupby(d["industria"]).transform("sum") * 10000
    d["n_ind"] = d.groupby("industria")["ticker"].transform("count")
    lead = d.groupby("industria")["mcap_usd"].transform("max")
    d["vs_leader"] = d["mcap_usd"] / lead

    def pr(s, asc=True):          # percentile 0-1 nell'universo
        return s.rank(pct=True, ascending=asc).fillna(0.5)
    # Fossato: rendimenti alti e stabili, margini alti e stabili, peso nel proprio settore
    d["moat"] = 100 * (0.30 * pr(d["roic_avg"]) + 0.15 * pr(d["roic_min"]) + 0.20 * pr(d["gm"])
                       + 0.15 * pr(d["gm_std"], False) + 0.20 * pr(d["quota_ind"]))
    # Fragilità: piccola rispetto al leader, margini in calo, ricavi in calo, debito, poca ricerca dove serve
    tech = d["settore"].isin(["Technology", "Communication Services", "Healthcare"])
    rnd_gap = np.where(tech, pr(d["rnd_sales"], False), 0.5)
    d["fragile"] = 100 * (0.30 * pr(d["vs_leader"], False) + 0.20 * pr(d["opm_trend"], False)
                          + 0.15 * pr(d["rev_cagr"], False) + 0.20 * pr(d["nd_ebitda"]) + 0.15 * rnd_gap)
    ok = d["ey"].notna() & d["roc_greenblatt"].notna() & ~d["settore"].isin(["Financial Services", "Utilities"])
    d["gb_rank"] = np.nan
    d.loc[ok, "gb_rank"] = d.loc[ok, "ey"].rank(ascending=False) + d.loc[ok, "roc_greenblatt"].rank(ascending=False)
    return d


# ── Strategie pronte ──────────────────────────────────────────────────────────
def F(k, op, v):
    return {"tipo": "filtro", "col": k, "op": op, "val": v}


def T(k, n, alto=False):
    return {"tipo": "top", "col": k, "n": n, "alto": alto}


PRESET = {
    "— Costruisci da zero —": [],
    "Il tuo esempio · PEG < 1 → 5 P/E più bassi": [F("peg", ">", 0), F("peg", "<", 1), F("eps_cagr", ">", 0), T("pe", 5)],
    "Graham · investitore difensivo": [F("mcap_usd", "≥", 2), F("current", "≥", 2), F("eps_min", ">", 0), F("div_yield", ">", 0),
                                         F("pe", ">", 0), F("pe", "≤", 15), F("pb", "≤", 1.5), F("eps_cagr", "≥", 3)],
    "Graham · net-net (sotto il valore di liquidazione)": [F("ncav_mcap", "≥", 1), T("ncav_mcap", 30, True)],
    "Buffett e Munger · qualità a prezzo ragionevole": [F("roic_avg", "≥", 15), F("roic_min", "≥", 10), F("gm", "≥", 40),
                                                        F("de", "≤", 0.6), F("eps_cagr", "≥", 7), F("fcf_yield", "≥", 3), T("fcf_yield", 25, True)],
    "Lynch · crescita a prezzo giusto": [F("eps_cagr", "≥", 10), F("eps_cagr", "≤", 35), F("peg", ">", 0), F("peg", "≤", 1), F("de", "≤", 0.8), T("peg", 20)],
    "Greenblatt · formula magica": [F("mcap_usd", "≥", 1), F("gb_rank", ">", 0), T("gb_rank", 30)],
    "Piotroski · bilanci in miglioramento a sconto": [F("fscore", "≥", 8), F("pb", ">", 0), T("pb", 30)],
    "Fossato largo, poco fragile": [F("moat", "≥", 70), F("fragile", "≤", 40), F("altman", "≥", 3), T("ev_ebit", 25)],
    "Qualità con momentum": [F("roic_avg", "≥", 12), F("fscore", "≥", 6), F("mom6", ">", 0), F("dal_max", "≥", -15), T("mom12", 25, True)],
}


def applica(df: pd.DataFrame, passi: list) -> list[tuple[str, pd.DataFrame]]:
    out, cur = [], df
    for p in passi:
        s = cur[p["col"]] if p["col"] in cur else pd.Series(np.nan, index=cur.index)
        if p["tipo"] == "filtro":
            cur = cur[OPS[p["op"]](s, _scala(p["col"], p["val"])).fillna(False)]
            etich = f"{_lab(p['col'])} {p['op']} {p['val']:g}{'%' if METRICHE.get(p['col'], ('', 'n'))[1] == '%' else ''}"
        else:
            cur = cur.loc[s.dropna().sort_values(ascending=not p["alto"]).index[:p["n"]]]
            etich = f"I {p['n']} con {_lab(p['col'])} più {'alto' if p['alto'] else 'basso'}"
        out.append((etich, cur))
    return out


# ── Formattazione ─────────────────────────────────────────────────────────────
def _fmt(k, v):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "—"
    f = METRICHE.get(k, ("", "n"))[1]
    return {"%": f"{v*100:.1f}%", "x": f"{v:.1f}x", "b": f"{v/1e9:,.1f}"}.get(f, f"{v:,.1f}" if abs(v) < 1e5 else f"{v:,.0f}")


def _imbuto(livelli):
    fig = go.Figure(go.Funnel(
        y=[l for l, _ in livelli], x=[n for _, n in livelli], textinfo="value",
        marker=dict(color=[f"rgba({BLUE_RGB},{0.25 + 0.75 * i / max(1, len(livelli) - 1)})" for i in range(len(livelli))],
                    line=dict(width=0)),
        connector=dict(line=dict(color="rgba(140,160,210,0.15)", width=1)),
        textfont=dict(color=INK, size=13)))
    fig.update_layout(height=max(260, 52 * len(livelli)), margin=dict(l=10, r=10, t=10, b=10), title_text="")
    return polish(fig)


# ── Pagina ────────────────────────────────────────────────────────────────────
def render_value_screener():
    from modules.nexus_formula import guide_cards
    from modules.nexus_formule_value import CARTE_VALUE
    st.markdown("<h2 style='margin-bottom:0'>Value Screener</h2><div style='color:#8A96AB;font-size:0.85rem;margin-bottom:14px'>"
                "Universo comprabile da Fineco · filtri a cascata · dalla lista corta all'analisi completa</div>", unsafe_allow_html=True)
    guide_cards(CARTE_VALUE, title="Guida al value investing e al filtro")

    df0 = U.carica()
    with st.expander("⚙️ Universo e aggiornamento dati", expanded=df0 is None):
        sel = st.multiselect("Indici da scaricare", list(U.INDICI), default=["S&P 500", "FTSE MIB", "Euro Stoxx 50", "Asia (via ADR)"])
        st.caption("Il Russell 2000 aggiunge circa 2.000 titoli: il primo download richiede 30–60 minuti. "
                   "Puoi anche lanciarlo dal Terminale con `python aggiorna_universo.py`. I titoli asiatici e i loro ADR si gestiscono in `config/adr_map.csv`.")
        if st.button("Scarica / aggiorna l'universo", type="primary"):
            bar = st.progress(0.0, text="Composizione degli indici…")
            df0 = U.costruisci([U.INDICI[s] for s in sel],
                               progress=lambda i, n, t: bar.progress(i / max(n, 1), text=f"{i}/{n} · {t}"))
            st.success(f"Universo aggiornato: {len(df0)} titoli.")
    if df0 is None or df0.empty:
        st.info("Scarica l'universo per iniziare.")
        return
    st.caption(f"Istantanea del {df0['data'].max()} · {len(df0)} titoli")
    df = arricchisci(df0)

    # Filtri di base
    c1, c2, c3, c4 = st.columns([2, 2, 1.3, 1.3])
    ind = c1.multiselect("Indici", sorted({x for s in df["indici"] for x in s.split(", ") if x}), placeholder="tutti")
    sett = c2.multiselect("Settori", sorted(df["settore"].unique()), placeholder="tutti")
    acq = c3.selectbox("Acquistabile su Fineco", ["Diretto o ADR", "Tutti", "Solo diretto", "Solo ADR"])
    cap = c4.number_input("Capitalizzazione minima (mld $)", 0.0, 3000.0, 0.0, 0.5)
    base = df
    if ind:
        base = base[base["indici"].map(lambda s: any(i in s.split(", ") for i in ind))]
    if sett:
        base = base[base["settore"].isin(sett)]
    base = base[{"Diretto o ADR": base["acquisto"].isin(["Diretto", "ADR"]), "Tutti": base["acquisto"].notna(),
                 "Solo diretto": base["acquisto"] == "Diretto", "Solo ADR": base["acquisto"] == "ADR"}[acq]]
    base = base[base["mcap_usd"].fillna(0) >= cap * 1e9]

    # Passi
    st.markdown("#### Scaletta dei filtri")
    pre = st.selectbox("Parti da una strategia", list(PRESET))
    if st.session_state.get("vs_pre") != pre:
        st.session_state["vs_pre"], st.session_state["vs_passi"] = pre, [dict(p) for p in PRESET[pre]]
    passi = st.session_state.setdefault("vs_passi", [])
    chiavi = list(METRICHE)
    for i, p in enumerate(passi):
        a, b, c, d_, e = st.columns([0.4, 3, 1.1, 1.3, 0.5])
        a.markdown(f"<div style='padding-top:30px;color:{FAINT}'>{i+1}</div>", unsafe_allow_html=True)
        p["col"] = b.selectbox("Indicatore", chiavi, index=chiavi.index(p["col"]), format_func=_lab, key=f"vs_c{i}_{pre}")
        if p["tipo"] == "filtro":
            p["op"] = c.selectbox("Condizione", list(OPS), index=list(OPS).index(p["op"]), key=f"vs_o{i}_{pre}")
            p["val"] = d_.number_input("Valore" + (" (%)" if METRICHE[p["col"]][1] == "%" else " (mld $)" if METRICHE[p["col"]][1] == "b" else ""),
                                       value=float(p["val"]), key=f"vs_v{i}_{pre}", format="%g")
        else:
            p["alto"] = c.selectbox("Ordine", ["più bassi", "più alti"], index=int(p["alto"]), key=f"vs_a{i}_{pre}") == "più alti"
            p["n"] = int(d_.number_input("Quanti tenerne", 1, 500, int(p["n"]), key=f"vs_n{i}_{pre}"))
        if e.button("✕", key=f"vs_x{i}_{pre}_{len(passi)}"):
            passi.pop(i)
            st.rerun()
    a, b, _ = st.columns([1.2, 1.4, 4])
    if a.button("＋ Filtro"):
        passi.append(F("pe", "<", 20)); st.rerun()
    if b.button("＋ Tieni i migliori N"):
        passi.append(T("pe", 10)); st.rerun()

    livelli = [("Universo filtrato", base)] + applica(base, passi)
    g, t = st.columns([1, 1.4])
    with g:
        st.plotly_chart(_imbuto([(l, len(x)) for l, x in livelli]), use_container_width=True, config={"displayModeBar": False})
    fin = livelli[-1][1]
    with t:
        st.markdown(f"**Risultato · {len(fin)} titoli**")
        if fin.empty:
            st.info("Nessun titolo supera tutti i passi: allenta l'ultimo filtro.")
            return
        mostra = ["nome", "strumento", "settore", "mcap_usd", "pe", "peg", "ev_ebit", "fcf_yield", "roic_avg", "eps_cagr", "fscore", "moat", "fragile", "mom6"]
        extra = [p["col"] for p in passi if p["col"] not in mostra]
        tab = fin.set_index("ticker")[mostra + extra].copy()
        for k in mostra[3:] + extra:
            tab[k] = tab[k].map(lambda v, k=k: _fmt(k, v))
        tab.columns = ["Nome", "Come comprarlo", "Settore"] + [_lab(k) for k in mostra[3:] + extra]
        st.dataframe(tab.head(300), use_container_width=True, height=min(520, 38 + 35 * len(tab)))
        st.download_button("Scarica la lista (CSV)", fin.to_csv(index=False).encode(), "nexus_screener.csv")

    st.markdown("#### Dalla lista all'analisi")
    x, y = st.columns([3, 1])
    tk = x.selectbox("Titolo", list(fin["ticker"]), format_func=lambda k: f"{k} · {fin.set_index('ticker').loc[k, 'nome']}")
    r = fin.set_index("ticker").loc[tk]
    st.caption(f"Analisi sul titolo reale: {tk}, borsa d'origine, valuta {r['valuta']}. Acquisto: {r['acquisto']} · {r['strumento']}.")
    if y.button("Apri in NEXUS →", type="primary", use_container_width=True):
        st.session_state["screener_goto"] = tk
        st.session_state["nexus_page_req"] = "🔍 Analisi Singolo Titolo"
        st.rerun()
