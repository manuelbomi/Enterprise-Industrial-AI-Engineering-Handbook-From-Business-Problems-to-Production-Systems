"""OPTIONAL REFERENCE: Evidently 0.7 API, synthetic data, no remote dashboard."""
def main():
    import pandas as pd
    from evidently import Report
    from evidently.presets import DataDriftPreset
    from projects.mlops.experiment import make_period
    ref,_=make_period(12,500,0)
    cur,_=make_period(16,500,.9)
    columns=["pressure_normalized","temperature_normalized"]
    result=Report([DataDriftPreset()]).run(pd.DataFrame(cur,columns=columns),
                                           pd.DataFrame(ref,columns=columns))
    print(result.json())


if __name__=="__main__":
    main()
