"""Robustness checks requested by the supervisor (Dec 2026), on the v3.6 dataset.

One results table with one column per check, plus the tests reported in the text.
See REVISIONS.md (section B) at the repository root.

Checks (scored measures; Cox, lifelines CoxPHFitter, Efron ties unless stated)
    main            score per point
    controls        score + households, log cost, no cost estimate, age, income tax
    controls_tax    score + same controls, with tax groups instead of the income-tax dummy
    categories      score as dummies (reference: score 0)
    grouped         scores 2-3 against 0-1
    no_pre_report   without the 14 measures ended on a date decided before June 2011
    no_wealth       without wealth-tax measures (codes 40xxxx)
    no_vat          without VAT measures
    cl_tax          standard errors clustered by tax
    cl_family       standard errors clustered by inventory family (first two digits of the code)
    stratified_tax  Cox stratified by tax (each tax has its own baseline hazard)
    leave-one-out   main model re-estimated leaving out each tax in turn
                    (tables/robustness_leave_one_tax_out.csv)
    interaction     score x years from 2015 (episodes split at the end of 2014;
                    lifelines CoxTimeVaryingFitter, Breslow ties)
    periods         separate models 2011-2014 and 2015-2026
    discrete        discrete-time logit, one row per measure-year, year dummies
    no_frozen       the 6 measures with a frozen end date censored at first closure
Also: log-rank tests (KM groups), proportional-hazards tests, censored exits by score.

Outputs (tables/)
    robustness_table.csv       one row per check: HR (score per point, or the term named), CI, p
    robustness_categories.csv  categories and grouped models in full
    logrank_tests.csv, ph_tests_v36.csv, censored_exits_by_score.csv, pre_report_end.csv
"""
import importlib.util
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from lifelines import CoxPHFitter, CoxTimeVaryingFitter
from lifelines.statistics import multivariate_logrank_test

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cox01", HERE / "01_cox_models.py")
cox01 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cox01)
INTERMEDIATE, TAB, ORDER, CONTROLS = cox01.INTERMEDIATE, cox01.TAB, cox01.ORDER, cox01.CONTROLS
DATASET = "termination_dataset_v36.csv"
SPLIT = 3          # duration 3 = end of 2014
warnings.filterwarnings("ignore")


def tax_group(impot):
    s = str(impot).lower()
    if "revenu" in s:
        return "income tax"            # incl. measures common to income and corporate tax
    if "sociétés" in s:
        return "corporate tax"
    if "valeur ajoutée" in s:
        return "VAT"
    if "enregistrement" in s:
        return "registration"
    if "énergétiques" in s:
        return "energy"
    if "fortune" in s:
        return "wealth"
    return "other"


def row(label, f, key, data, note=""):
    s = f.summary.loc[key]
    return dict(check=label, term=key, N=data["id"].nunique() if "id" in data else len(data),
                events=int(data["event"].sum()), HR=round(s["exp(coef)"], 3),
                CI_low=round(s["exp(coef) lower 95%"], 3), CI_high=round(s["exp(coef) upper 95%"], 3),
                p=round(s["p"], 4), note=note)


def fit(data, cols, **kw):
    return CoxPHFitter().fit(data[["duration", "event"] + cols + list(kw.get("extra", []))],
                             "duration", "event", **{k: v for k, v in kw.items() if k != "extra"})


def main():
    d = pd.read_csv(INTERMEDIATE / DATASET, dtype={"code": str, "score": str})
    d["code"] = d["code"].str.zfill(6)
    d["group"] = d["group"].astype(str)
    sc = d[d["group"].isin(ORDER[:4])].copy()
    sc["score_num"] = sc["score"].astype(int)
    c = cox01.with_controls(sc)
    c["tax"] = c["impot"].map(tax_group)
    c["family"] = c["code"].str[:2]
    c["wealth"] = c["code"].str.startswith("40")
    for k in ["1", "2", "3"]:
        c[f"score_{k}"] = (c["score"] == k).astype(int)
    c["score_23"] = c["score"].isin(["2", "3"]).astype(int)
    tax_dummies = pd.get_dummies(c["tax"], prefix="tax", dtype=int).drop(columns="tax_income tax")
    c = pd.concat([c, tax_dummies], axis=1)
    TAXD = list(tax_dummies.columns)
    CONTROLS_TAX = [x for x in CONTROLS if x != "income_tax"] + TAXD

    R, FULL = [], []
    R.append(row("main", fit(c, ["score_num"]), "score_num", c))
    R.append(row("controls", fit(c, ["score_num"] + CONTROLS), "score_num", c))
    f = fit(c, ["score_num"] + CONTROLS_TAX)
    R.append(row("controls_tax", f, "score_num", c, "tax groups: " + ", ".join(TAXD) + " (ref. income tax)"))
    FULL.append(f.summary.assign(model="controls with tax groups"))
    f = fit(c, ["score_1", "score_2", "score_3"])
    for k in ["score_1", "score_2", "score_3"]:
        R.append(row("categories", f, k, c, "reference: score 0"))
    FULL.append(f.summary.assign(model="categories"))
    f = fit(c, ["score_23"])
    R.append(row("grouped", f, "score_23", c, "scores 2-3 vs 0-1"))
    FULL.append(f.summary.assign(model="grouped"))
    f = fit(c, ["score_23"] + CONTROLS)
    R.append(row("grouped_controls", f, "score_23", c, "scores 2-3 vs 0-1, with controls"))
    FULL.append(f.summary.assign(model="grouped with controls"))
    s = c[c["pre_report_end"] == 0]
    R.append(row("no_pre_report", fit(s, ["score_num"]), "score_num", s,
                 f"{int(c['pre_report_end'].sum())} measures left out"))
    R.append(row("no_pre_report_controls", fit(s, ["score_num"] + CONTROLS), "score_num", s))
    s = c[~c["wealth"]]
    R.append(row("no_wealth", fit(s, ["score_num"]), "score_num", s, f"{int(c['wealth'].sum())} measures left out"))
    R.append(row("no_wealth_controls", fit(s, ["score_num"] + CONTROLS), "score_num", s))
    s = c[c["tax"] != "VAT"]
    R.append(row("no_vat", fit(s, ["score_num"]), "score_num", s, f"{int((c['tax'] == 'VAT').sum())} measures left out"))
    R.append(row("no_vat_controls", fit(s, ["score_num"] + CONTROLS), "score_num", s))
    f = fit(c, ["score_num"], extra=["tax"], strata=["tax"])
    R.append(row("stratified_tax", f, "score_num", c, "separate baseline hazard for each tax"))
    f = fit(c, ["score_num"] + [x for x in CONTROLS if x != "income_tax"], extra=["tax"], strata=["tax"])
    R.append(row("stratified_tax_controls", f, "score_num", c, "controls except income tax (absorbed by strata)"))
    LOO = []
    for t in sorted(c["tax"].unique()):
        s_ = c[c["tax"] != t]
        LOO.append({**row(f"without {t}", fit(s_, ["score_num"]), "score_num", s_), "left_out": t,
                    "left_out_N": int((c["tax"] == t).sum())})
    s_ = c[c["tax"] == "income tax"]
    LOO.append({**row("income tax only", fit(s_, ["score_num"]), "score_num", s_), "left_out": "all but income tax",
                "left_out_N": int((c["tax"] != "income tax").sum())})
    pd.DataFrame(LOO).to_csv(TAB / "robustness_leave_one_tax_out.csv", index=False)
    print(pd.DataFrame(LOO).to_string(index=False))
    for g, lab in [("tax", "cl_tax"), ("family", "cl_family")]:
        n = c[g].nunique()
        R.append(row(lab, fit(c, ["score_num"], extra=[g], cluster_col=g), "score_num", c, f"{n} clusters"))
        R.append(row(lab + "_controls", fit(c, ["score_num"] + CONTROLS, extra=[g], cluster_col=g),
                     "score_num", c, f"{n} clusters"))

    # interaction: score x years from 2015 (time-varying, episodes split at end of 2014)
    ep = []
    for i, r in c.reset_index(drop=True).iterrows():
        dur, ev = r["duration"], r["event"]
        ep.append(dict(id=i, start=0.0, stop=min(dur, SPLIT), event=int(ev == 1 and dur <= SPLIT),
                       score_num=r["score_num"], post=0, tax=r["tax"]))
        if dur > SPLIT:
            ep.append(dict(id=i, start=float(SPLIT), stop=dur, event=int(ev), score_num=r["score_num"],
                           post=1, tax=r["tax"]))
    ep = pd.DataFrame(ep)
    ep["score_x_post"] = ep["score_num"] * ep["post"]
    ctv = CoxTimeVaryingFitter().fit(ep[["id", "start", "stop", "event", "score_num", "score_x_post"]],
                                     id_col="id", event_col="event", start_col="start", stop_col="stop")
    for k in ["score_num", "score_x_post"]:
        R.append(row("interaction", ctv, k, ep, "score_num = 2011-2014; score_x_post = change from 2015"))
    b = ctv.params_
    V = pd.DataFrame(np.asarray(ctv.variance_matrix_), index=b.index, columns=b.index)
    lin = b["score_num"] + b["score_x_post"]
    se = np.sqrt(V.loc["score_num", "score_num"] + V.loc["score_x_post", "score_x_post"]
                 + 2 * V.loc["score_num", "score_x_post"])
    from scipy import stats
    R.append(dict(check="interaction", term="score from 2015 (combined)", N=len(c), events=int(c["event"].sum()),
                  HR=round(np.exp(lin), 3), CI_low=round(np.exp(lin - 1.96 * se), 3),
                  CI_high=round(np.exp(lin + 1.96 * se), 3), p=round(2 * stats.norm.sf(abs(lin / se)), 4), note=""))

    # separate periods (as in 01_cox_models.py)
    early = c.copy()
    early["event"] = ((c["event"] == 1) & (c["duration"] <= SPLIT)).astype(int)
    early["duration"] = c["duration"].clip(upper=SPLIT)
    late = c[c["duration"] > SPLIT].copy()
    late["duration"] = late["duration"] - SPLIT
    R.append(row("period 2011-2014", fit(early, ["score_num"]), "score_num", early))
    R.append(row("period 2015-2026", fit(late, ["score_num"]), "score_num", late))

    # censor the frozen-date measures at their first closure (treat as still open)
    fz = pd.read_csv(HERE.parents[1] / "1_data" / "1_2_panel_2009_2026" / "tables" / "frozen_end_dates_v36.csv",
                     dtype={"code": str})
    fz_codes = set(fz["code"].str.zfill(6))
    s = c.copy()
    mask = s["code"].isin(fz_codes) & (s["event"] == 1) & s["basis"].str.startswith("end date frozen")
    s.loc[mask, "event"] = 0
    R.append(row("no_frozen", fit(s, ["score_num"]), "score_num", s, f"{int(mask.sum())} frozen endings censored"))

    # discrete-time logit: one row per measure-year at risk, year dummies
    py = []
    for _, r in c.iterrows():
        last = 2011 + int(np.floor(r["duration"])) if r["duration"] >= 1 else 2011
        last = min(last, 2026)
        for y in range(2011, last + 1):
            py.append(dict(year=y, score_num=r["score_num"], tax=r["tax"],
                           y=int(r["event"] == 1 and y == last)))
    py = pd.DataFrame(py)
    lg = smf.logit("y ~ score_num + C(year)", data=py).fit(disp=0, cov_type="cluster",
                                                            cov_kwds={"groups": py["tax"].astype("category").cat.codes})
    lo, hi = lg.conf_int().loc["score_num"]
    R.append(dict(check="discrete", term="score_num (odds ratio)", N=len(c), events=int(py["y"].sum()),
                  HR=round(np.exp(lg.params["score_num"]), 3), CI_low=round(np.exp(lo), 3),
                  CI_high=round(np.exp(hi), 3), p=round(lg.pvalues["score_num"], 4),
                  note=f"{len(py)} measure-years, year dummies, SE clustered by tax"))

    T = pd.DataFrame(R)
    T.to_csv(TAB / "robustness_table.csv", index=False)
    pd.concat(FULL).round(4).to_csv(TAB / "robustness_categories.csv")
    print(T.to_string(index=False))

    # log-rank tests
    L = []
    for lab, data, grp in [("4 score groups", c, c["score"]),
                           ("0-1 vs 2-3", c, c["score_23"]),
                           ("5 groups incl. not scored", d, d["group"])]:
        t = multivariate_logrank_test(data["duration"], grp, data["event"])
        L.append(dict(test=lab, chi2=round(t.test_statistic, 2), df=t.degrees_of_freedom, p=round(t.p_value, 4)))
    L = pd.DataFrame(L)
    L.to_csv(TAB / "logrank_tests.csv", index=False)
    print("\nLog-rank tests:\n", L.to_string(index=False))

    ph = pd.DataFrame(cox01.ph_tests(c, ["score_num"], "main") + cox01.ph_tests(c, ["score_num"] + CONTROLS, "with controls"))
    ph.to_csv(TAB / "ph_tests_v36.csv", index=False)
    print("\nProportional-hazards tests:\n", ph.to_string(index=False))

    # censored exits (left the inventory before 2026 without being ended), by score
    d["censored_exit"] = ((d["event"] == 0) & (d["event_year"] < 2026)).astype(int)
    ce = d.groupby("group").agg(measures=("code", "size"), censored_exits=("censored_exit", "sum")).reindex(ORDER)
    ce.loc["scores 0-1"] = ce.loc[["0", "1"]].sum()
    ce.loc["scores 2-3"] = ce.loc[["2", "3"]].sum()
    ce.loc["all"] = ce.loc[ORDER].sum()
    ce["share"] = (ce["censored_exits"] / ce["measures"]).round(3)
    ce.to_csv(TAB / "censored_exits_by_score.csv")
    print("\nCensored exits:\n", ce.to_string())

    pr = d[d["pre_report_end"] == 1][["code", "libelle", "score", "event_year", "pre_report_basis"]]
    pr.sort_values(["score", "code"]).to_csv(TAB / "pre_report_end.csv", index=False)
    print("\nPre-report endings by score:", pr["score"].value_counts().sort_index().to_dict())


if __name__ == "__main__":
    main()
