# Revisions after supervisor comments (L. Simula, December 2026)

Tracks every change to data, code and thesis text requested in the commented
version (`Thesis_Kolb_LS.docx`) and still open in `MASTER_THESIS.docx`.
Tick items as they are done; each code change is committed separately.

## A. Data recodes (build script → `termination_dataset_v36.csv`, v35 kept unchanged)

- [x] **120140** (defence pécule, score 2): recode as *not ended*. Loi ASAP of 7 Dec 2020, art. 111, extended it retroactively for 2020–2025 with no gap.
      Effect: endings 137 → 136; scored 99 → 98; endings from annex dates 111 → 110; score 2 ended 10/42 → 9/42; frozen-date measures 7 → 6; postponed 44 → 45.
- [x] **920202** (reduced rate, tax on TV advertising, score 3): kept as ended 2011. The reduced rate was fixed in law for 2010–2011 only (until the analogue switch-off); the later annex dates are not extensions. Added to the pre-report list.
- [x] **Pre-report closure flag** `pre_report_end` replaces `sched_end_2011`. 14 scored measures (13 + 920202) ended on a date decided before June 2011:
      090103, 110255, 110221, 540101, 550101, 110247 (score 0); 230204, 120209, 130211, 110251, 110252 (score 1); 200216 (score 2); 560104, 920202 (score 3).
      Excluded from the old flag (end date postponed after the report, or never ended): 110244, 200309, 210305, 050108, 090107, 800107, 220102.
      Sources: 2011 edition end dates; LF 2011 (loi 2010-1657) art. 90 (110247) and art. 21 (560104); LFR 2010 (loi 2010-1658) checked, nothing to add.

## B. Model reruns (new script `2_methods/2_2_cox_model/02_robustness.py`, one pass after A)

- [x] Main Cox model and model with controls (update HR 0.77 / 0.79, CIs, p-values)
- [x] Score as categories (dummies, reference 0) and 0–1 vs 2–3 → rewrite the "half the risk" sentence in 5.3
- [x] Interaction score × years from 2015 (episodes split at 2015) → p-value for 5.3
- [x] Separate estimates 2011–2014 and 2015–2026 (update 0.62 / 0.85)
- [x] Without the 14 pre-report closures
- [x] Without wealth-tax measures (12, codes 40xxxx)
- [x] Without VAT measures (28)
- [x] Clustered standard errors by tax (`cluster_col`)
- [x] Schoenfeld test (update p = 0.72 / 0.46)
- [x] Log-rank tests (update p = 0.030 / 0.003 / 0.064)
- [x] Censored exits by score (appendix table) after recode
- [x] Optional: discrete-time logit with year terms; censoring the 6 frozen-date measures
- [x] Control "income tax": kept in the main model; tax handled by stratification and leave-one-tax-out checks
- [x] **Results table**: one column per check (main, controls, categories, 0–1 vs 2–3, without pre-report 13, without wealth tax, without VAT, clustered SEs, interaction)
- [x] Redraw figures with new counts (KM curves, endings per year: note says 137 terminations)

### Results (v3.6, `2_methods/2_2_cox_model/tables/robustness_table.csv`)

| Check | HR (score per point) | 95% CI | p |
|---|---|---|---|
| Main (278 measures, 98 endings) | 0.765 | 0.634–0.922 | 0.005 |
| With controls | 0.777 | 0.644–0.936 | 0.008 |
| Controls with tax groups instead of income-tax dummy | 0.723 | 0.594–0.879 | 0.001 |
| Without 14 pre-report endings | 0.764 | 0.624–0.934 | 0.009 |
| Without wealth tax (10) | 0.709 | 0.578–0.870 | 0.001 |
| Without VAT (28) | 0.798 | 0.664–0.960 | 0.017 |
| SEs clustered by inventory family (41) | 0.765 | 0.614–0.953 | 0.017 |
| SEs clustered by tax (7) | 0.765 | 0.635–0.921 | 0.005 |
| Frozen endings censored | 0.756 | 0.624–0.916 | 0.004 |
| Stratified by tax (own baseline per tax) | 0.733 | 0.600–0.895 | 0.002 |
| Stratified by tax, with controls | 0.720 | 0.589–0.880 | 0.001 |
| Discrete-time logit (odds ratio) | 0.760 | 0.620–0.932 | 0.008 |
| 2011–2014 | 0.623 | 0.437–0.889 | 0.009 |
| 2015–2026 | 0.839 | 0.671–1.048 | 0.12 |
| Interaction score × 2015+ (ratio) | 1.345 | 0.884–2.047 | 0.17 |

Leave one tax out (`robustness_leave_one_tax_out.csv`): HR 0.71–0.81; significant except without income tax (136 measures, HR 0.81, p 0.10); income tax only 0.71, p 0.019.
Decisions (10 Dec): main model keeps the income-tax dummy; stratified-by-tax model in the results table; leave-one-out in the appendix; clustered SEs reported by inventory family (41 groups), tax (7 groups) in a footnote.

Categories (ref. score 0): score 1 0.90 (p 0.66), score 2 0.41 (p 0.017), score 3 0.51 (p 0.025).
Scores 2–3 vs 0–1: 0.49 (0.31–0.78), p 0.003; with controls 0.48, p 0.002.
Log-rank: 4 groups χ² 9.98, p 0.019; 0–1 vs 2–3 χ² 9.58, p 0.002; 5 groups p 0.041.
Schoenfeld: score p 0.78; global (controls) p 0.44.
Endings: 136 (98 scored); by score 41/33/9/15, not scored 38; annex end date 110, law 26.

## C. Thesis text that depends on the rerun

- [ ] 5.2: 111 of 137, 99 endings, shares by score, log-rank p-values, pre-report split (6/5/1/1)
- [ ] 5.3: hazard ratios, categories result, interaction p-value, wealth tax / VAT / clustered results; fix garbled sentence "Over a measure scored 3 faced…"
- [ ] 5.4, 5.6, 8.1, 8.2 (limitations), abstract/introduction: any figure repeated there
- [ ] Appendix: list of the 13 pre-report closures; censored exits by score

## D. Thesis text independent of the rerun

- [ ] 6.4: footnotes with the sitting or amendment for every quotation or figure (comment 141)
- [ ] Replace Senioractu (2026) and France Épargne (2026) with the finance law for 2026 + article, and BOFiP if useful (comment 197)
- [ ] 6.4 heading: "same score" → "same or almost the same score"
- [ ] Table 2 (image): add the row "Other: 12" so reasons sum to 131
- [ ] H2: check that 6.5 applies the stated criterion for a "key reference" (comment 183)
- [ ] Chapter 7: check draft against supervisor's outline (Weiss 1979; Howard 1997; Haselswerdt 2014; Bardach 1976; Bauer & Knill 2012; consolidation 2011–2014 as a confounder; periodic evaluation in Germany / Netherlands; sunset clauses with evaluation)
- [ ] Optional boxes: 3.1 (scoring), 4.1 (survival analysis), 4.2 (search of debates — own note: wanted for 4.2.3)
- [ ] Pairs B and C: decide whether to look at the Senate stage (own note)
- [ ] Bibliography: Assemblée nationale (2025) RALF n° 1888; Cour des comptes (2019, 2024b); Ecalle (2020); Box-Steffensmeier & Jones (2004); George & Bennett (2005); Haselswerdt (2014); André & Nass (2025); IGF & IGAS (2021); Sénat (2013); Kysar (2006) if cited
- [ ] Check George & Bennett page numbers against the print edition
- [ ] Beer et al. (2022): kept for the institutional chapter only — check it is no longer cited in the Chapter 4 opening
- [ ] Optional: confirm that 800207 / 800208 (fuel rates, left the annex 2019/2020) belong to the 2020 reclassification
- [ ] Earlier open items: 2016 bug in the evaluation-bodies search script; 49.3 use for every year
