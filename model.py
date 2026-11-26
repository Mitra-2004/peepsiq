"""Reproduce an aggregate demonstration model on synthetic employee records."""
import csv
import json
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT=Path(__file__).resolve().parent

def run():
    df=pd.read_csv(ROOT/'data'/'employee.csv')
    inputs=['satisfaction','overtime','department']
    data=df[inputs].assign(department=df.department.astype(str))
    target=df.exited.notna().astype(int)
    train,test,y_train,y_test=train_test_split(data,target,test_size=.25,stratify=target,random_state=187)
    transform=ColumnTransformer([('numeric',StandardScaler(),inputs[:2]),('dept',OneHotEncoder(handle_unknown='ignore'),['department'])])
    baseline=DummyClassifier(strategy='prior')
    model=make_pipeline(transform,LogisticRegression(class_weight='balanced',max_iter=500))
    cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=187)
    comparison={name:round(cross_val_score(c,train,y_train,cv=cv,scoring='roc_auc').mean(),3) for name,c in [('Prior baseline',baseline),('Logistic regression',model)]}
    model.fit(train,y_train)
    yhat=model.predict(test)
    scored=model.predict_proba(test)[:,1]
    sample=pd.DataFrame([{'satisfaction':2,'overtime':22,'department':'4'}])
    scaled=transform.transform(sample)
    if hasattr(scaled,'toarray'):
        scaled=scaled.toarray()
    coefficients=model[-1].coef_[0]
    contributions=[{'feature':name.split('__',1)[-1], 'effect':round(float(effect),3)} for name,effect in zip(transform.get_feature_names_out(),scaled[0]*coefficients) if abs(effect)>.001]
    results={
        'selected':'Logistic regression', 'test_size':len(test), 'train_size':len(train),
        'auc':round(roc_auc_score(y_test,scored),3),'precision':round(precision_score(y_test,yhat,zero_division=0),3),
        'recall':round(recall_score(y_test,yhat,zero_division=0),3),'f1':round(f1_score(y_test,yhat,zero_division=0),3),
        'confusion':confusion_matrix(y_test,yhat,labels=[0,1]).tolist(),'cross_validation':comparison,
        'example':{'input':'satisfaction 2/5, overtime 22 hours, department Sales','probability':round(float(model.predict_proba(sample)[0,1]),3),
                   'intercept':round(float(model[-1].intercept_[0]),3),'contributions':contributions},
        'eda':{'class_counts':target.value_counts().to_dict(),'missing_features':int(data.isna().sum().sum()),
               'overtime_mean_by_class':df.assign(target=target).groupby('target').overtime.mean().round(2).to_dict()},
        'limitations':'Synthetic exit labels depend partly on the same inputs, and the split is stratified rather than time-based. Class weighting can distort probability calibration. Department is a potential proxy. This aggregate demo should never guide individual employment decisions.'
    }
    (ROOT/'data'/'model-results.json').write_text(json.dumps(results,indent=2)+'\n')

if __name__=='__main__':
    run()
