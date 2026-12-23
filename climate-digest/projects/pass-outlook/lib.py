"""Shared pieces: predictors known on each forecast date, and the leave-one-year-out models."""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D, O = os.path.join(HERE, "data"), os.path.join(HERE, "out")
ROADS = ["babusar", "deosai", "shandur", "burzil", "khunjerab"]
POOLED = ["babusar", "deosai", "shandur", "burzil"]            # snow-governed roads; Khunjerab is context only
# forecast date -> (month, day, ENSO season published by then, year offset of that season from the winter's end year)
FDATES = {"23 Dec": (12, 23, "SON", -1), "1 Feb": (2, 1, "OND", -1), "1 Mar": (3, 1, "NDJ", -1), "1 Apr": (4, 1, "DJF", 0)}
DELAY_MODIS, DELAY_ERA5 = 6, 9      # days of delay measured on 23 Dec 2026: Aqua to 17 Dec, ERA5-Land to 14 Dec
PRED_LABEL = {"sf": "ERA5-Land snowfall since 1 Oct", "swe": "ERA5-Land snow water now", "scf_sofar": "MODIS snow cover since 1 Oct",
              "scf_30": "MODIS snow cover, last 30 days", "oni": "ONI", "roni": "RONI"}


def fdate_of(name, winter):
    m, d, _, _ = FDATES[name]
    return pd.Timestamp(winter - 1 if m >= 10 else winter, m, d)


def meltout_table(e):
    """Does ERA5-Land snow water melt out in late summer at each road's cells? (median of the Aug-Sep minimum, mm)"""
    s = e[e.date.dt.month.isin([8, 9])].groupby(["road", "winter"]).swe_mm.min().groupby("road").median()
    return s.rename("median_aug_sep_min_swe_mm")


def build_predictors():
    e = pd.read_csv(os.path.join(D, "era5land_daily.csv"), parse_dates=["date"])
    c = pd.read_csv(os.path.join(D, "snow_daily_circles.csv"), parse_dates=["date"])
    en = pd.read_csv(os.path.join(D, "enso.csv"))
    melt = meltout_table(e)
    rows = []
    for road in ROADS:
        er = e[e.road == road].set_index("date").sort_index(); cr = c[c.road == road].set_index("date").sort_index()
        for winter in range(2001, int(e.winter.max()) + 1):
            for name, (_, _, seas, off) in FDATES.items():
                f = fdate_of(name, winter); ce, cm = f - pd.Timedelta(days=DELAY_ERA5), f - pd.Timedelta(days=DELAY_MODIS)
                start = pd.Timestamp(winter - 1, 10, 1)
                r = dict(road=road, winter=winter, fdate=name)
                ew = er.loc[start:ce]
                if len(ew) and ew.index.max() == ce:                                  # data must reach the cut-off
                    r["sf"] = ew.sf_mm.sum()
                    r["swe"] = er.swe_mm.loc[ce] - (er.swe_mm.loc[start] if melt[road] > 5 else 0.0)
                cw = cr.loc[start:cm]
                if len(cw) and cw.index.max() >= cm - pd.Timedelta(days=2) and winter >= 2003:
                    r["scf_sofar"] = 100 * cw.s10.sum() / cw.valid.sum()
                    c30 = cr.loc[cm - pd.Timedelta(days=29):cm]
                    r["scf_30"] = 100 * c30.s10.sum() / c30.valid.sum()
                q = en[(en.season == seas) & (en.year == winter + off)]
                if len(q):
                    r["oni"], r["roni"] = q.oni.iloc[0], q.roni.iloc[0]
                rows.append(r)
    return pd.DataFrame(rows)


def targets(definition="D1", source="merged"):
    t = pd.read_csv(os.path.join(O, "snow_free_dates.csv"))
    t = t[(t.definition == definition) & (t.source == source)]
    return t.set_index(["road", "year"]).doy


# ---------- models (all return the prediction for each year left out) ----------
def _fit(X, y):
    A = np.c_[np.ones(len(X)), X]
    return np.linalg.lstsq(A, y, rcond=None)[0]


def loo_clim(y):
    n = len(y)
    return (y.sum() - y) / (n - 1)


def loo_ols(X, y):
    X = np.asarray(X, float).reshape(len(y), -1); p = np.empty(len(y))
    for i in range(len(y)):
        k = np.arange(len(y)) != i
        p[i] = np.r_[1, X[i]] @ _fit(X[k], y[k])
    return p


def analog_predict(Xtr, ytr, x, k=5):
    mu, sd = Xtr.mean(0), Xtr.std(0, ddof=1)
    d = np.sqrt((((Xtr - mu) / sd - (x - mu) / sd) ** 2).sum(1))
    idx = np.argsort(d)[:k]
    return ytr[idx].mean(), idx


def loo_analog(X, y, k=5):
    X = np.asarray(X, float).reshape(len(y), -1); p = np.empty(len(y))
    for i in range(len(y)):
        m = np.arange(len(y)) != i
        p[i] = analog_predict(X[m], y[m], X[i], k)[0]
    return p


def loo_pick(Xd, y):
    """Pick the single predictor with the lowest inner leave-one-out error in the training years, then predict the year left out."""
    names = list(Xd); p = np.empty(len(y)); chosen = []
    for i in range(len(y)):
        m = np.arange(len(y)) != i
        inner = {nm: np.abs(loo_ols(Xd[nm][m], y[m]) - y[m]).mean() for nm in names}
        best = min(inner, key=inner.get); chosen.append(best)
        p[i] = np.r_[1, Xd[best][i]] @ _fit(Xd[best][m].reshape(-1, 1), y[m])
    return p, chosen


def boot_gain(em, ec, B=10000, seed=1):
    """em, ec: absolute errors (years x roads, or years). Years resampled jointly. Returns gain, 5th and 95th percentile."""
    em, ec = np.atleast_2d(em.T).T, np.atleast_2d(ec.T).T
    rng = np.random.default_rng(seed); n = em.shape[0]
    idx = rng.integers(0, n, (B, n))
    g = 1 - np.nanmean(em[idx], axis=(1, 2)) / np.nanmean(ec[idx], axis=(1, 2))
    return 1 - np.nanmean(em) / np.nanmean(ec), np.percentile(g, 5), np.percentile(g, 95)


def verdict(gain, lo):
    if gain >= 0.15 and lo > 0:
        return "useful"
    if gain < 0.05:
        return "not useful"
    return "unclear"


def doy_to_date(doy, year=2027):
    return pd.Timestamp(year, 1, 1) + pd.Timedelta(days=float(doy) - 1)


def dm(doy, year=2027):
    return doy_to_date(round(float(doy)), year).strftime("%-d %b") if np.isfinite(doy) else ""
