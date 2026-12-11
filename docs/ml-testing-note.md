# Testing an ML Recommendation Feature

CampusShop's pricing is deterministic: each rule has a single expected total, so
decision tables, boundary tests and exact assertions work. A recommended-items
model has no single oracle. Instead, testing must combine data validation,
offline evaluation and production monitoring.

Data quality is the first test layer. Verify event and catalogue schemas, label
and feedback integrity, missing and duplicate interactions, time-based splits,
cold-start users and items, popularity and selection bias, and privacy. Test that
the feature recommends only in-stock, permitted products and that serving
features match training features.

Model evaluation differs from conventional testing. Offline evaluation estimates
quality with ranking metrics (precision@k, recall@k, NDCG, coverage and
diversity) against baselines and acceptance thresholds. This is statistical
evidence, not a pass/fail proof; choose a holdout or rolling time split that
reflects deployment. Also test the surrounding software contract: API shape,
latency, fallback to popular items, empty recommendations and filtering.

Non-determinism must be controlled. Outputs depend on model version, sampling,
embeddings and live catalogue changes. Seed or pin versions where possible; use
tolerance bands and statistical tests rather than exact equality; run repeated
trials and watch for flaky behaviour. A canary or shadow deployment limits
exposure.

Shift-right monitoring is essential. Track click-through and conversion,
recommendation coverage, latency and errors, data drift, feature skew, cold-start
rate and fallback usage. Guardrails should detect degraded or unsafe
recommendations and roll back or serve a deterministic fallback. Close the loop:
monitor feedback, retrain, re-evaluate offline, then re-run software and model
tests before promotion.

In short, the pricing strategy proves each rule; the ML strategy validates data,
estimates model quality, tolerates controlled variation and monitors behaviour in
production.
