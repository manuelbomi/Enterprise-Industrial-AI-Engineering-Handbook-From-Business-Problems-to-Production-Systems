"""Actual optional framework comparisons on two fixed held-out origins.

Run separately in the documented environments. All methods use the same
six-month targets; neural training budgets are deliberately tiny for laptops.
Neither validation ranking nor production accuracy is claimed here.
"""
from __future__ import annotations

import argparse
import json
import time
import numpy as np
import pandas as pd
from projects.forecasting.data import generate, HORIZON, SEASON
from projects.forecasting.evaluation import naive_scale, summary
from projects.forecasting.probabilistic import pinball, empirical_crps

ORIGINS = (84, 90)


def long_format(panel, origin):
    """Nixtla standard schema. Never pass holdout targets to fit."""
    return panel.loc[panel.period < origin, ["sku", "date", "demand_units"]].rename(
        columns={"sku": "unique_id", "date": "ds", "demand_units": "y"}
    )


def statsforecast_predict(panel, origin):
    from statsforecast import StatsForecast
    from statsforecast.models import CrostonClassic, CrostonSBA, TSB, AutoETS
    out = {}
    # Fit different candidates on appropriate demand types, not on test scores.
    for segments, models in [
        (["dense", "seasonal"], [AutoETS(season_length=12)]),
        (["intermittent", "lumpy", "declining"],
         [CrostonClassic(), CrostonSBA(), TSB(alpha_d=.2, alpha_p=.2)]),
    ]:
        group = panel[panel.segment.isin(segments)]
        preds = StatsForecast(models=models, freq="MS", n_jobs=1).forecast(
            df=long_format(group, origin), h=HORIZON)
        for model in models:
            name = model.alias
            out[name] = {sku: {"point": rows.sort_values("ds")[name].to_numpy()}
                         for sku, rows in preds.groupby("unique_id")}
    return out


def prophet_predict(panel, origin):
    from prophet import Prophet
    out = {}
    # Prophet fits one dense/seasonal series at a time, with a known plan.
    for sku, rows in panel[panel.segment.isin(["dense","seasonal"])].groupby("sku"):
        data = rows.sort_values("period").rename(columns={"date":"ds","demand_units":"y"})
        train = data[data.period<origin][["ds","y","promotion_planned"]]
        future = data[(data.period>=origin)&(data.period<origin+HORIZON)][["ds","promotion_planned"]]
        model = Prophet(yearly_seasonality=True, weekly_seasonality=False,
                        daily_seasonality=False, uncertainty_samples=0)
        model.add_regressor("promotion_planned")
        model.fit(train)
        out[sku] = {"point": model.predict(future).yhat.to_numpy()}
    return {"Prophet": out}


def darts_predict(panel, origin):
    from darts import TimeSeries
    from darts.models import ExponentialSmoothing
    from darts.utils.utils import ModelMode, SeasonalityMode
    out = {}
    for sku, rows in panel[panel.segment.isin(["dense","seasonal"])].groupby("sku"):
        y = rows[rows.period<origin].sort_values("period")
        series = TimeSeries.from_times_and_values(pd.DatetimeIndex(y.date), y.demand_units.to_numpy())
        model = ExponentialSmoothing(trend=ModelMode.ADDITIVE, seasonal=SeasonalityMode.ADDITIVE,
                                     seasonal_periods=12, damped=True)
        out[sku] = {"point": model.fit(series).predict(HORIZON).values().ravel()}
    return {"Darts_ETS":out}


def nhits_predict(panel, origin):
    from neuralforecast import NeuralForecast
    from neuralforecast.models import NHITS
    # Three residual stacks use different pooling/downsampling scales.
    # Small MLP and 60 updates for reproducible CPU demonstration.
    model = NHITS(h=HORIZON, input_size=24, max_steps=60, random_seed=42,
                  mlp_units=[[32,32],[32,32],[32,32]], batch_size=8,
                  windows_batch_size=64, scaler_type="standard",
                  accelerator="cpu", devices=1, enable_progress_bar=False,
                  logger=False, enable_checkpointing=False, enable_model_summary=False)
    nf = NeuralForecast(models=[model], freq="MS")
    nf.fit(df=long_format(panel, origin))
    predictions = nf.predict()
    return {"NHITS":{sku:{"point":rows.sort_values("ds").NHITS.to_numpy()}
                     for sku,rows in predictions.groupby("unique_id")}}


def deepar_predict(panel, origin):
    import lightning.pytorch as pl
    from gluonts.dataset.common import ListDataset
    from gluonts.torch.model.deepar import DeepAREstimator
    from gluonts.torch.distributions import NegativeBinomialOutput
    pl.seed_everything(42, workers=True)
    dataset = ListDataset([
        {"item_id":sku, "start":pd.Period(rows.date.min(),freq="M"),
         "target":rows.sort_values("period").demand_units.to_numpy(dtype=np.float32)}
        for sku, rows in panel[panel.period<origin].groupby("sku")], freq="M")
    # Negative binomial gives count-valued trajectories with overdispersion.
    # Autoregressive predictions feed back sampled outcomes, not actuals.
    estimator = DeepAREstimator(freq="M", prediction_length=HORIZON,
        context_length=24, num_layers=1, hidden_size=16, batch_size=16,
        lags_seq=[1,2,3,12], num_batches_per_epoch=15,
        distr_output=NegativeBinomialOutput(),
        trainer_kwargs={"max_epochs":3,"accelerator":"cpu","devices":1,
                        "logger":False,"enable_progress_bar":False,
                        "enable_model_summary":False,"enable_checkpointing":True})
    # Trainer writes a temporary best-checkpoint; keep it outside the repo.
    import tempfile
    with tempfile.TemporaryDirectory(prefix="handbook-deepar-") as temp:
        estimator.trainer_kwargs["default_root_dir"] = temp
        predictor = estimator.train(dataset)
        forecasts = list(predictor.predict(dataset,num_samples=200))
    return {"DeepAR_NB":{str(f.item_id):{"point":f.samples.mean(axis=0),
                       "paths":f.samples} for f in forecasts}}


def tft_predict(panel, origin):
    import lightning.pytorch as pl
    from pytorch_forecasting import TimeSeriesDataSet, TemporalFusionTransformer
    from pytorch_forecasting.data import GroupNormalizer
    from pytorch_forecasting.metrics import QuantileLoss
    pl.seed_everything(42, workers=True)
    train = panel[panel.period<origin].copy()
    dataset = TimeSeriesDataSet(train, time_idx="period", target="demand_units", group_ids=["sku"],
        min_encoder_length=24,max_encoder_length=24,min_prediction_length=HORIZON,
        max_prediction_length=HORIZON,static_categoricals=["sku","segment"],
        time_varying_known_reals=["period","promotion_planned"],
        time_varying_unknown_reals=["demand_units"],
        target_normalizer=GroupNormalizer(groups=["sku"],transformation=None),
        add_relative_time_idx=True, add_encoder_length=False)
    model = TemporalFusionTransformer.from_dataset(dataset, hidden_size=8,
        attention_head_size=1,hidden_continuous_size=4,dropout=.1,
        output_size=3,loss=QuantileLoss(quantiles=[.1,.5,.9]),learning_rate=.01,
        log_interval=-1,reduce_on_plateau_patience=1000)
    trainer = pl.Trainer(max_epochs=3,limit_train_batches=15,accelerator="cpu",devices=1,
        logger=False,enable_checkpointing=False,enable_progress_bar=False,enable_model_summary=False)
    trainer.fit(model, train_dataloaders=dataset.to_dataloader(train=True,batch_size=16,num_workers=0))
    # TimeSeriesDataSet requires populated target slots, even in decoding.
    # The target is unknown and excluded from decoder inputs. Prove actual
    # future values cannot affect inference by changing the placeholder.
    future = panel[panel.period<origin+HORIZON].copy()
    def infer(placeholder):
        future.loc[future.period>=origin,"demand_units"] = placeholder
        predict_ds = TimeSeriesDataSet.from_dataset(dataset,future,predict=True,stop_randomization=True)
        return model.predict(predict_ds.to_dataloader(train=False,batch_size=32,num_workers=0),
                             mode="quantiles",return_index=True,
                             trainer_kwargs={"accelerator":"cpu","devices":1,"logger":False,
                                             "enable_progress_bar":False})
    first, second = infer(0), infer(999)
    values = first.output.detach().cpu().numpy()
    if not first.index.equals(second.index) or not np.allclose(values,second.output.detach().cpu().numpy(),atol=1e-6):
        raise RuntimeError("TFT predictions depend on unknown future target slots")
    return {"TFT":{str(sku):{"point":values[i,:,1],"quantiles":values[i]}
                   for i,sku in enumerate(first.index.sku)}}


PREDICTORS = {"statsforecast":statsforecast_predict,"prophet":prophet_predict,
              "darts":darts_predict,"nhits":nhits_predict,"deepar":deepar_predict,
              "tft":tft_predict}


def run(framework):
    panel = generate()
    results, timing, distributions = {}, [], {}
    for origin in ORIGINS:
        start = time.perf_counter()
        all_preds = PREDICTORS[framework](panel,origin)
        timing.append(time.perf_counter()-start)
        for name, predictions in all_preds.items():
            rows = results.setdefault(name, [])
            distribution = distributions.setdefault(name, [])
            for sku,prediction in predictions.items():
                series = panel[panel.sku==sku].sort_values("period")
                actual = series.demand_units.to_numpy()[origin:origin+HORIZON]
                history = series.demand_units.to_numpy()[:origin]
                segment = series.segment.iloc[0]
                scale = naive_scale(history, SEASON if segment=="seasonal" else 1)
                pred = np.maximum(0,np.asarray(prediction["point"],dtype=float))
                if pred.shape != actual.shape or not np.isfinite(pred).all():
                    raise RuntimeError(f"Bad forecast: {name}, {sku}, {origin}")
                baseline = history[-12:-12+HORIZON]
                for a,p,b in zip(actual,pred,baseline):
                    rows.append({"actual":int(a),"forecast":float(p),"baseline":float(b),"mase_scale":scale,
                                 "sku":sku,"segment":segment,"origin":origin})
                paths = prediction.get("paths")
                quantiles = prediction.get("quantiles")
                if paths is not None:
                    quantiles = np.quantile(paths,[.1,.5,.9],axis=0).T
                if quantiles is not None:
                    q = np.maximum(0,np.asarray(quantiles,dtype=float))
                    if q.shape!=(HORIZON,3) or not np.isfinite(q).all():
                        raise RuntimeError("Bad quantile output")
                    # Report crossing BEFORE sorting/repairing; no hiding bad outputs.
                    crossing = np.any(np.diff(q,axis=1)<0,axis=1)
                    for i,(a,qs) in enumerate(zip(actual,q)):
                        distribution.append({"covered":bool(qs[0]<=a<=qs[2]),
                            "crossed":bool(crossing[i]),"width":float(qs[2]-qs[0]),
                            "pinball":[float(pinball(a,x,level)) for x,level in zip(qs,[.1,.5,.9])],
                            "crps":empirical_crps(paths[:,i],a) if paths is not None else None})
    metrics = {}
    for name,rows in results.items():
        metrics[name] = {"model":summary(rows),
                         "same_rows_seasonal_naive":summary([dict(r,forecast=r["baseline"]) for r in rows]),
                         "sku_count":len({r["sku"] for r in rows}),
                         "segments":sorted({r["segment"] for r in rows})}
        dist = distributions[name]
        if dist:
            metrics[name]["uncertainty"] = {
                "central_80_coverage":float(np.mean([r["covered"] for r in dist])),
                "quantile_crossings":sum(r["crossed"] for r in dist),
                "mean_signed_width":float(np.mean([r["width"] for r in dist])),
                "mean_pinball_p10_p50_p90":np.mean([r["pinball"] for r in dist],axis=0).tolist(),
                "CRPS":float(np.mean([r["crps"] for r in dist])) if dist[0]["crps"] is not None else None}
    return {"synthetic":True,"seed":42,"origins":list(ORIGINS),"horizon":HORIZON,
            "framework":framework,"metrics":metrics,"wall_seconds":sum(timing)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("framework", choices=PREDICTORS)
    args = parser.parse_args()
    print(json.dumps(run(args.framework),indent=2,allow_nan=False))
