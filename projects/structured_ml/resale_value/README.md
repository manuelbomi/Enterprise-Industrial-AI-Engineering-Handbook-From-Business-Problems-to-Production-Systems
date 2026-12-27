# Equipment resale valuation — LightGBM

**Decision:** Set an appraisal range for a used industrial asset based on
data known before sale, with the final offer approved by the business.

![Workflow](architecture.svg)

Each synthetic appraisal has appraisal day, age in years, engine hours,
original price USD, condition score (2–10), service compliance (fraction)
and market index (dimensionless). Sale price is the label. Actual auction
price, later condition inspections and future demand are not features.
The generator assumes artificial depreciation and daily market variation;
real records require currency/date adjustments, condition standards,
equipment family, repeated-asset grouping and treatment of unsold listings.

LightGBM bins continuous features into histograms and builds trees greedily
by loss reduction. It tends to grow leaf-wise, so limiting leaves and
minimum child observations is essential. For additive regression
ŷ_m(x)=ŷ_(m-1)(x)+η h_m(x), h is a learned tree in USD, η is learning
rate. With base $50,000, tree correction $4,000 and η=.05, the update is
$50,200. A depreciation curve, comparable sales, ridge or GAM may be
more interpretable and can extrapolate better in sparse ranges. Trees do
not reliably extrapolate to never-seen equipment ages or new market regimes.

    python -m projects.structured_ml.resale_value.run

Read [run.py](run.py), [shared utilities](../common.py). Training data
precedes the held-out appraisal period by a 45-day assumed maturity gap;
unused middle folds are reserved for future tuning. Compare MAE, RMSE,
signed error (overpricing vs underpricing), and older equipment error.
Do not optimize on the held-out set. Consider valuation quantiles when a
price range is needed; estimate coverage on a separate calibration set.

If the company appraises 5,000 assets annually, a hypothetical $300 decrease
in avoidable transaction loss per appraisal means $1.5M gross opportunity.
A decrease in MAE **does not equal** this savings; measure actual offers,
sell-through, margin and selection effects in a pilot.

Deploy as a CPU batch job for catalog updates, or an authenticated
appraisal API for new inspections. Validate units and provenance, route
unknown asset class or obsolete market index to expert review, monitor
error and inventory aging by asset family, and version the approved
valuation model. Fall back to comparable sales/manual valuation.
Exercise: remove the market index and compare on the same future period
using a fresh validation set; if errors vary by market regime, inspect drift.
[Measured run](../../../reports/volume-01-02-validation.md).
