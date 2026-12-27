"""Six independent synthetic business cases. No company data."""
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.model_selection import train_test_split
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, mean_absolute_error
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor

def cases(n=4000):
    rng=np.random.default_rng(42)
    u=lambda a,b:rng.uniform(a,b,n)
    xgb=lambda:XGBClassifier(n_estimators=120,max_depth=4,learning_rate=.05,n_jobs=2,random_state=42)
    pump=pd.DataFrame(dict(hours=u(100,10000),temperature=u(50,110),pressure=u(150,250),vibration=u(.2,6),flow=u(35,80),filter_pressure=u(.1,5),days_since_service=u(1,365),load=u(20,100)))
    y=rng.binomial(1,expit(-5+.06*(pump.temperature-75)-.03*(pump.pressure-210)+.5*pump.vibration+.003*pump.days_since_service+.0001*pump.hours))
    yield 'pump_failure',pump,y,xgb(),True,{}
    warranty=pd.DataFrame(dict(vehicle=rng.choice(['lift','truck','tractor'],n),component=rng.choice(['pump','engine','electrical'],n),failure=rng.choice(['leak','wear','short'],n),region=rng.choice(['east','west'],n),age=u(1,8),hours=u(100,9000),labor_rate=u(80,180),estimated_labor=u(2,30)))
    y=warranty.component.map({'pump':2200,'engine':6500,'electrical':900})+warranty.labor_rate*warranty.estimated_labor+150*warranty.age+rng.normal(0,400,n)
    yield 'warranty_cost',warranty,y,CatBoostRegressor(iterations=120,depth=5,verbose=False,thread_count=2,random_seed=42),False,{'cat_features':['vehicle','component','failure','region']}
    supplier=pd.DataFrame(dict(ontime=u(.5,1),delay=u(0,12),capacity=u(.4,1),quantity=u(10,1000),lead_time=u(5,60),distance=u(50,3000),open_orders=u(1,60),rejection=u(0,.08)))
    y=rng.binomial(1,expit(-4+5*(1-supplier.ontime)+.15*supplier.delay+3*supplier.capacity-.03*supplier.lead_time+.02*supplier.open_orders))
    yield 'supplier_delay',supplier,y,RandomForestClassifier(n_estimators=100,min_samples_leaf=5,n_jobs=2,random_state=42),True,{}
    resale=pd.DataFrame(dict(original_price=u(50000,250000),age=u(1,15),hours=u(500,12000),condition=u(3,10),maintenance=u(.5,1),repairs=u(0,5),demand=u(.7,1.4)))
    y=np.maximum(0,resale.original_price*np.exp(-.08*resale.age-.00004*resale.hours)*(.5+.05*resale.condition)*resale.maintenance*resale.demand-1000*resale.repairs+rng.normal(0,3000,n))
    yield 'resale_value',resale,y,LGBMRegressor(n_estimators=120,verbosity=-1,n_jobs=2,random_state=42),False,{}
    customer=pd.DataFrame(dict(fleet=u(1,200),age=u(1,15),visits=rng.poisson(8,n),quotes=rng.poisson(1.5,n),days=u(30,2000),maintenance=u(1000,100000),purchases=u(0,30),contract=rng.integers(0,2,n)))
    y=rng.binomial(1,expit(-5+.008*customer.fleet+.18*customer.age+.55*customer.quotes+.00001*customer.maintenance))
    yield 'purchase_propensity',customer,y,make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)),True,{}
    weld=pd.DataFrame(dict(current=u(150,350),voltage=u(20,35),speed=u(200,600),gas=u(10,25),thickness=u(3,12),preheat=u(50,180),humidity=u(20,90),hours=u(100,10000)))
    weld['heat_input']=.8*weld.voltage*weld.current*60/(1000*weld.speed)
    y=rng.binomial(1,expit(-5+2.5*abs(weld.heat_input-1)+.15*abs(weld.gas-18)+.015*weld.humidity+.0001*weld.hours))
    yield 'scrap_risk',weld,y,xgb(),True,{}

def run():
    for name,X,y,model,classification,kwargs in cases():
        # Random split is appropriate ONLY for these independent synthetic rows.
        a,b,c,d=train_test_split(X,y,test_size=.2,random_state=42,stratify=y if classification else None)
        model.fit(a,c,**kwargs)
        if classification:
            p=model.predict_proba(b)[:,1]
            print(name, 'AP',round(average_precision_score(d,p),3),'AUC',round(roc_auc_score(d,p),3),'Brier',round(brier_score_loss(d,p),3),'example score',round(p[0],3))
        else:
            p=model.predict(b); print(name,'MAE',round(mean_absolute_error(d,p),2),'example dollars',round(p[0],2))
if __name__=='__main__': run()
