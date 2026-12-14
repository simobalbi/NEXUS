# ============================================================
#  NEXUS — Universo investibile (via Fineco) e istantanea dei fondamentali
#  L'analisi usa SEMPRE il titolo reale nella sua borsa e valuta;
#  la colonna "acquisto" dice con quale strumento lo compri da Fineco.
# ============================================================
from __future__ import annotations
import io, time, pickle, datetime as dt
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "data" / "universo.pkl"
ADR_CSV = ROOT / "config" / "adr_map.csv"
EXTRA_CSV = ROOT / "config" / "universo_extra.csv"   # facoltativo: colonna 'ticker'
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

# Borse su cui Fineco permette l'acquisto diretto (suffisso Yahoo → nome). Da verificare sulla lista mercati Fineco.
BORSE_FINECO = {"": "USA", "MI": "Milano", "DE": "Xetra", "F": "Francoforte", "PA": "Parigi", "AS": "Amsterdam",
                "MC": "Madrid", "L": "Londra", "SW": "Zurigo", "BR": "Bruxelles", "LS": "Lisbona", "HE": "Helsinki",
                "VI": "Vienna", "CO": "Copenaghen", "ST": "Stoccolma", "OL": "Oslo", "IR": "Dublino"}

INDICI = {"S&P 500": "sp500", "Russell 2000": "r2000", "FTSE MIB": "ftsemib", "Euro Stoxx 50": "sx5e",
          "DAX": "dax", "CAC 40": "cac", "Asia (via ADR)": "asia", "Lista personale": "extra"}


def _suffix(t: str) -> str:
    return t.rsplit(".", 1)[1] if "." in t and not t.split(".")[-1].isdigit() and len(t.split(".")[-1]) <= 2 else ""


def adr_map() -> pd.DataFrame:
    try:
        m = pd.read_csv(ADR_CSV, dtype=str).fillna("")
    except Exception:
        m = pd.DataFrame(columns=["home", "adr", "nome", "nota"])
    return m


def acquisto(ticker: str, amap: pd.DataFrame | None = None) -> tuple[str, str]:
    """(stato, strumento): 'Diretto' / 'ADR' / 'Da verificare'."""
    amap = adr_map() if amap is None else amap
    row = amap[amap["home"] == ticker]
    if len(row) and row.iloc[0]["adr"]:
        return "ADR", f"{row.iloc[0]['adr']} (USA)"
    suf = _suffix(ticker)
    if suf in BORSE_FINECO and not (len(row) and not row.iloc[0]["adr"]):
        return "Diretto", f"{ticker} ({BORSE_FINECO[suf]})"
    return "Da verificare", (row.iloc[0]["nota"] if len(row) else "borsa non coperta da Fineco")


# ── Composizione degli indici (scaricata sul tuo Mac) ─────────────────────────
def _wiki(url, col_cands, suffix=""):
    import requests
    html = requests.get(url, headers=UA, timeout=20).text
    for tb in pd.read_html(io.StringIO(html)):
        cols = {str(c).strip().lower(): c for c in tb.columns}
        for c in col_cands:
            if c in cols:
                s = tb[cols[c]].astype(str).str.strip().str.replace(" ", "", regex=False)
                s = s[s.str.len().between(1, 12)]
                if len(s) >= 20:
                    return [x if ("." in x or not suffix) else x + suffix for x in s]
    return []


def membri(indice: str) -> list[str]:
    try:
        if indice == "sp500":
            return [t.replace(".", "-") for t in _wiki("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", ["symbol"])]
        if indice == "r2000":
            import requests
            u = ("https://www.ishares.com/us/products/239710/ishares-russell-2000-etf/1467271812596.ajax"
                 "?fileType=csv&fileName=IWM_holdings&dataType=fund")
            txt = requests.get(u, headers=UA, timeout=30).text
            df = pd.read_csv(io.StringIO(txt), skiprows=9)
            df = df[df.get("Asset Class", "Equity") == "Equity"]
            return [str(t).replace(".", "-").strip() for t in df["Ticker"] if isinstance(t, str) and t.strip() not in ("-", "")]
        if indice == "ftsemib":
            return _wiki("https://en.wikipedia.org/wiki/FTSE_MIB", ["ticker"], ".MI")
        if indice == "sx5e":
            return _wiki("https://en.wikipedia.org/wiki/EURO_STOXX_50", ["ticker"])
        if indice == "dax":
            return _wiki("https://en.wikipedia.org/wiki/DAX", ["ticker"], ".DE")
        if indice == "cac":
            return _wiki("https://en.wikipedia.org/wiki/CAC_40", ["ticker"], ".PA")
        if indice == "asia":
            return list(adr_map()["home"])
        if indice == "extra" and EXTRA_CSV.exists():
            return list(pd.read_csv(EXTRA_CSV, dtype=str)["ticker"].dropna().str.strip())
    except Exception as e:
        print(f"[universo] {indice}: composizione non scaricata ({e})")
    return []


# ── Fondamentali di un titolo ─────────────────────────────────────────────────
def _row(df, *names):
    if df is None or df.empty:
        return None
    for n in names:
        if n in df.index:
            s = pd.to_numeric(df.loc[n], errors="coerce")
            s = s.iloc[:, 0] if isinstance(s, pd.DataFrame) else s
            return s.sort_index()          # dal più vecchio al più recente
    return None


def _cagr(s):
    if s is None:
        return np.nan
    s = s.dropna()
    if len(s) < 3 or s.iloc[0] <= 0 or s.iloc[-1] <= 0:
        return np.nan
    return (s.iloc[-1] / s.iloc[0]) ** (1 / (len(s) - 1)) - 1


def _last(s, k=-1):
    try:
        v = s.dropna().iloc[k]
        return float(v)
    except Exception:
        return np.nan


def fondamentali(tk: str) -> dict | None:
    import yfinance as yf
    t = yf.Ticker(tk)
    info = t.info or {}
    if not info.get("marketCap"):
        return None
    inc, bal, cf = t.income_stmt, t.balance_sheet, t.cashflow
    rev = _row(inc, "Total Revenue")
    ebit = _row(inc, "EBIT", "Operating Income")
    ni = _row(inc, "Net Income", "Net Income Common Stockholders")
    gp = _row(inc, "Gross Profit")
    eps = _row(inc, "Diluted EPS", "Basic EPS")
    rnd = _row(inc, "Research And Development")
    ta = _row(bal, "Total Assets")
    tl = _row(bal, "Total Liabilities Net Minority Interest")
    eq = _row(bal, "Stockholders Equity", "Common Stock Equity")
    debt = _row(bal, "Total Debt")
    cash = _row(bal, "Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments")
    ca = _row(bal, "Current Assets")
    cl = _row(bal, "Current Liabilities")
    re_ = _row(bal, "Retained Earnings")
    ppe = _row(bal, "Net PPE")
    sh = _row(bal, "Ordinary Shares Number", "Share Issued")
    if eps is None and ni is not None:     # yfinance 1.x spesso non dà la riga EPS: utile netto / azioni medie
        nsh = _row(inc, "Diluted Average Shares", "Basic Average Shares")
        nsh = nsh if nsh is not None else _row(bal, "Ordinary Shares Number", "Share Issued")
        if nsh is not None:
            eps = (ni / nsh.where(nsh > 0)).dropna()
    cfo = _row(cf, "Operating Cash Flow")
    fcf = _row(cf, "Free Cash Flow")

    def sdiv(a, b):
        try:
            return a / b if b not in (0, None) and np.isfinite(a) and np.isfinite(b) else np.nan
        except Exception:
            return np.nan

    # ROIC per anno = EBIT·(1−21%) / (debito + patrimonio − cassa)
    roic_y = None
    if ebit is not None and eq is not None:
        ic = eq.add(debt if debt is not None else 0, fill_value=0).sub(cash if cash is not None else 0, fill_value=0)
        roic_y = (ebit * 0.79 / ic.where(ic > 0)).dropna()
    opm_y = (ebit / rev).dropna() if ebit is not None and rev is not None else None
    gm_y = (gp / rev).dropna() if gp is not None and rev is not None else None

    mcap = float(info.get("marketCap"))
    ev = float(info.get("enterpriseValue") or np.nan)
    price = float(info.get("currentPrice") or info.get("regularMarketPrice") or np.nan)
    cur, fcur = info.get("currency") or "USD", info.get("financialCurrency") or info.get("currency") or "USD"

    # Piotroski F-score (9 controlli, ultimo anno vs precedente)
    f = np.nan
    try:
        roa = (ni / ta).dropna()
        tests = [roa.iloc[-1] > 0, _last(cfo) > 0, roa.iloc[-1] > roa.iloc[-2], _last(cfo) > _last(ni),
                 sdiv(_last(debt), _last(ta)) < sdiv(_last(debt, -2), _last(ta, -2)) if debt is not None else False,
                 sdiv(_last(ca), _last(cl)) > sdiv(_last(ca, -2), _last(cl, -2)),
                 _last(sh) <= _last(sh, -2) if sh is not None else False,
                 gm_y.iloc[-1] > gm_y.iloc[-2] if gm_y is not None and len(gm_y) > 1 else False,
                 sdiv(_last(rev), _last(ta)) > sdiv(_last(rev, -2), _last(ta, -2))]
        f = int(sum(bool(x) for x in tests))
    except Exception:
        pass

    # Altman Z (versione originale; poco adatta a banche)
    z = np.nan
    try:
        A = _last(ta)
        z = (1.2 * (_last(ca) - _last(cl)) / A + 1.4 * _last(re_) / A + 3.3 * _last(ebit) / A
             + 0.6 * mcap / _last(tl) + 1.0 * _last(rev) / A)
    except Exception:
        pass

    eps_c = _cagr(eps) if eps is not None else np.nan
    pe = info.get("trailingPE") or np.nan
    peg = info.get("trailingPegRatio") or info.get("pegRatio")
    if not peg and pe and np.isfinite(eps_c) and eps_c > 0:
        peg = pe / (eps_c * 100)
    bvps, teps = info.get("bookValue"), info.get("trailingEps")
    graham = np.sqrt(22.5 * teps * bvps) if teps and bvps and teps > 0 and bvps > 0 else np.nan
    nwc_ppe = (_last(ca) - _last(cl)) + (_last(ppe) if ppe is not None else 0)
    opm_slope = np.polyfit(range(len(opm_y)), opm_y.values, 1)[0] if opm_y is not None and len(opm_y) >= 3 else np.nan

    return dict(
        ticker=tk, nome=info.get("shortName") or info.get("longName") or tk,
        settore=info.get("sector") or "n.d.", industria=info.get("industry") or "n.d.",
        paese=info.get("country") or "n.d.", valuta=cur, valuta_bil=fcur, prezzo=price,
        mcap_loc=mcap, ev_loc=ev, ricavi_loc=_last(rev),
        pe=pe, fpe=info.get("forwardPE") or np.nan, peg=peg if peg else np.nan,
        pb=info.get("priceToBook") or np.nan, ev_ebitda=info.get("enterpriseToEbitda") or np.nan,
        ev_ebit=sdiv(ev, _last(ebit)) if ebit is not None else np.nan,
        ey=sdiv(_last(ebit), ev) if ebit is not None else np.nan,
        fcf_yield=sdiv(_last(fcf), mcap) if fcf is not None else np.nan,
        div_yield=(info.get("dividendYield") or 0) / (100 if (info.get("dividendYield") or 0) > 1 else 1),
        roe=info.get("returnOnEquity") or np.nan,
        roic=_last(roic_y) if roic_y is not None else np.nan,
        roic_avg=float(roic_y.mean()) if roic_y is not None and len(roic_y) else np.nan,
        roic_min=float(roic_y.min()) if roic_y is not None and len(roic_y) else np.nan,
        roc_greenblatt=sdiv(_last(ebit), nwc_ppe) if ebit is not None else np.nan,
        gm=_last(gm_y) if gm_y is not None else np.nan,
        gm_std=float(gm_y.std()) if gm_y is not None and len(gm_y) > 2 else np.nan,
        opm=_last(opm_y) if opm_y is not None else np.nan,
        opm_std=float(opm_y.std()) if opm_y is not None and len(opm_y) > 2 else np.nan,
        opm_trend=opm_slope,
        nm=info.get("profitMargins") or np.nan,
        de=(info.get("debtToEquity") or np.nan) / 100,
        nd_ebitda=sdiv(_last(debt) - _last(cash), info.get("ebitda") or np.nan) if debt is not None and cash is not None else np.nan,
        current=info.get("currentRatio") or np.nan,
        rev_cagr=_cagr(rev), eps_cagr=eps_c,
        eps_min=float(eps.dropna().min()) if eps is not None and len(eps.dropna()) else np.nan,
        anni=int(len(rev.dropna())) if rev is not None else 0,
        rnd_sales=sdiv(_last(rnd), _last(rev)) if rnd is not None else 0.0,
        fscore=f, altman=z, graham=graham,
        graham_mos=sdiv(graham, price) - 1 if np.isfinite(graham) else np.nan,
        ncav_mcap=sdiv(_last(ca) - _last(tl), mcap),
        beta=info.get("beta") or np.nan,
        mom12=info.get("52WeekChange") or np.nan,
        dal_max=sdiv(price, info.get("fiftyTwoWeekHigh") or np.nan) - 1,
    )


def _fx(valute) -> dict:
    import yfinance as yf
    out = {"USD": 1.0}
    for v in set(valute) - {"USD"}:
        base, div = (v, 1)
        if v in ("GBp", "GBX"):
            base, div = "GBP", 100
        if v == "ILA":
            base, div = "ILS", 100
        px = np.nan
        for tk, inv in ((f"{base}USD=X", False), (f"USD{base}=X", True)):   # cambio diretto, poi inverso
            for per in ("5d", "1mo"):
                try:
                    s = yf.Ticker(tk).history(period=per)["Close"].dropna()
                    if len(s):
                        px = 1 / float(s.iloc[-1]) if inv else float(s.iloc[-1])
                        break
                except Exception:
                    pass
            if np.isfinite(px):
                break
        out[v] = px / div if np.isfinite(px) else np.nan
    return out


def _momentum6(tickers) -> dict:
    import yfinance as yf
    out = {}
    for i in range(0, len(tickers), 200):
        ch = tickers[i:i + 200]
        try:
            px = yf.download(ch, period="7mo", auto_adjust=True, progress=False, threads=True)["Close"]
            px = px.to_frame(ch[0]) if isinstance(px, pd.Series) else px
            for c in px.columns:
                s = px[c].dropna()
                if len(s) > 100:
                    out[c] = s.iloc[-1] / s.iloc[-126 if len(s) >= 126 else 0] - 1
        except Exception:
            pass
    return out


def costruisci(indici: list[str], workers: int = 6, progress=None) -> pd.DataFrame:
    """Scarica (o riprende) l'istantanea. progress(i, n, tk) per la barra."""
    tick, origine = [], {}
    for k in indici:
        for t in membri(k):
            origine.setdefault(t, []).append(k)
    tick = list(origine)
    prev = carica()
    oggi = dt.date.today().isoformat()
    fatti = {} if prev is None else {r.ticker: r._asdict() for r in prev.itertuples(index=False) if r.data == oggi}
    rows, todo = list(fatti.values()), [t for t in tick if t not in fatti]
    n = len(todo)

    def job(t):
        for k in range(3):
            try:
                return fondamentali(t)
            except Exception:
                time.sleep(1.5 * (k + 1))
        return None
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(job, t): t for t in todo}
        for i, fu in enumerate(as_completed(futs), 1):
            r = fu.result()
            if r:
                r["data"] = oggi
                rows.append(r)
            if progress:
                progress(i, n, futs[fu])
            if i % 150 == 0:
                _salva(pd.DataFrame(rows))
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["indici"] = df["ticker"].map(lambda t: ", ".join(origine.get(t, [])))
    fx = _fx(df["valuta"].unique())
    df["mcap_usd"] = df["mcap_loc"] * df["valuta"].map(fx)
    fxb = _fx(df["valuta_bil"].unique())
    df["ricavi_usd"] = df["ricavi_loc"] * df["valuta_bil"].map(fxb)
    m6 = _momentum6(list(df["ticker"]))
    df["mom6"] = df["ticker"].map(m6)
    amap = adr_map()
    acq = df["ticker"].map(lambda t: acquisto(t, amap))
    df["acquisto"], df["strumento"] = acq.map(lambda x: x[0]), acq.map(lambda x: x[1])
    _salva(df)
    return df


def _salva(df):
    SNAP.parent.mkdir(parents=True, exist_ok=True)
    with open(SNAP, "wb") as fh:
        pickle.dump(df, fh)


def carica() -> pd.DataFrame | None:
    try:
        with open(SNAP, "rb") as fh:
            return pickle.load(fh)
    except Exception:
        return None
