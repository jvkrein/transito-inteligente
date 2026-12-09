"""Regressão supervisionada, divisão temporal e classificação por tercis locais."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import sklearn

ROOT = Path(__file__).resolve().parent
FEATURES = ['local','hora','dia_semana','mes','fim_semana','hora_sin','hora_cos','dia_sin','dia_cos','mes_sin','mes_cos']


def atributos(df):
    dt = pd.to_datetime(df['data_hora'])
    x = pd.DataFrame({'local':df['local'].astype(str), 'hora':dt.dt.hour, 'dia_semana':dt.dt.dayofweek,
                      'mes':dt.dt.month, 'fim_semana':dt.dt.dayofweek.ge(5).astype(int)}, index=df.index)
    for c, nome, period in [('hora','hora',24),('dia_semana','dia',7),('mes','mes',12)]:
        x[nome+'_sin'] = np.sin(2*np.pi*x[c]/period)
        x[nome+'_cos'] = np.cos(2*np.pi*x[c]/period)
    return x[FEATURES]


def pipeline(model):
    prep = ColumnTransformer([('local',OneHotEncoder(handle_unknown='ignore'),['local']),
        ('tempo','passthrough',FEATURES[1:])])
    return Pipeline([('atributos',prep),('regressor',model)])


def prever(model, df):
    return np.maximum(0, model.predict(atributos(df)))


def metricas(y, pred):
    return {'MAE':float(mean_absolute_error(y,pred)), 'RMSE':float(np.sqrt(mean_squared_error(y,pred))),
            'R2':float(r2_score(y,pred)) if len(y)>1 and np.var(y)>0 else None}


def categoria(volume, limites):
    a,b = limites
    return 'Baixo' if volume <= a else ('Moderado' if volume <= b else 'Intenso')


def treinar(df, limite_treino=300_000, arvores=40):
    df = df.copy()
    df['data_hora'] = pd.to_datetime(df.data_hora)
    if df[['local','data_hora','volume']].isna().any().any() or df.duplicated(['local','data_hora']).any() or (df.volume<0).any():
        raise ValueError('Dados inválidos ou local/hora duplicado; execute a preparação.')
    dias = np.sort(df.data_hora.dt.normalize().unique())
    if len(dias)<30: raise ValueError('São necessários pelo menos 30 dias distintos para avaliação temporal.')
    d1,d2 = pd.Timestamp(dias[int(.70*len(dias))]), pd.Timestamp(dias[int(.85*len(dias))])
    train = df[df.data_hora<d1].copy()
    val = df[(df.data_hora>=d1)&(df.data_hora<d2)].copy()
    test = df[df.data_hora>=d2].copy()
    stats = train.groupby('local').agg(n=('volume','size'), dias=('data_hora',lambda x:x.dt.normalize().nunique()))
    locais = set(stats[(stats.n>=100)&(stats.dias>=14)].index) & set(val.local) & set(test.local)
    if not locais: raise ValueError('Nenhum local tem cobertura suficiente em treino, validação e teste.')
    removidos = int((~df.local.isin(locais)).sum())
    train,val,test = [x[x.local.isin(locais)].copy() for x in (train,val,test)]
    fit = train
    if len(train)>limite_treino:
        # Mesmo subconjunto para os dois modelos, com pelo menos um exemplo por local.
        minimo = train.groupby('local',group_keys=False).sample(n=1,random_state=42)
        if len(minimo)>limite_treino: raise ValueError('Limite de treino menor que quantidade de locais.')
        fit = pd.concat([minimo,train.drop(minimo.index).sample(n=limite_treino-len(minimo),random_state=42)])
    modelos = {'Regressão Linear':pipeline(LinearRegression()),
               'Random Forest':pipeline(RandomForestRegressor(n_estimators=arvores,max_depth=16,min_samples_leaf=5,n_jobs=2,random_state=42))}
    met_val, met_test = {}, {}
    for nome, modelo in modelos.items():
        print('Treinando',nome, '...', flush=True)
        modelo.fit(atributos(fit),fit.volume)
        met_val[nome]=metricas(val.volume,prever(modelo,val))
    melhor = min(met_val,key=lambda k:met_val[k]['MAE'])
    # Teste não participa da seleção. Ambos são exibidos para comparação acadêmica.
    pred_test = {}
    for nome, modelo in modelos.items():
        pred_test[nome]=prever(modelo,test)
        met_test[nome]=metricas(test.volume,pred_test[nome])
    limites = {str(k):[float(x) for x in v] for k,v in train.groupby('local').volume.quantile([1/3,2/3]).unstack().iterrows()}
    hist = train.assign(hora=train.data_hora.dt.hour,dia_semana=train.data_hora.dt.dayofweek).groupby(['local','dia_semana','hora'],as_index=False).volume.agg(['mean','count']).reset_index(drop=True)
    # Média por hora e dia, exclusivamente a partir do treinamento.
    aval = test[['local','data_hora','volume']].copy()
    for nome,p in pred_test.items(): aval[nome]=p
    amostra = aval.sample(n=min(5000,len(aval)),random_state=42).sort_values('data_hora')
    info = {'melhor':melhor,'criterio':'menor MAE na validação temporal','validacao':met_val,'teste':met_test,
            'cortes':{'validacao_inicio':str(d1),'teste_inicio':str(d2)},
            'contagens':{'treino':len(train),'ajuste':len(fit),'validacao':len(val),'teste':len(test),'excluidos_locais':removidos},
            'periodo':{'inicio':str(df.data_hora.min()),'fim':str(df.data_hora.max())},'locais':len(locais),
            'anos':sorted(int(y) for y in df.data_hora.dt.year.unique()),'sklearn':sklearn.__version__,
            'random_forest':{'arvores':arvores,'max_depth':16,'min_samples_leaf':5},'limite_treino':limite_treino,
            'limites_iguais':sum(a==b for a,b in limites.values())}
    return {'modelos':modelos,'limites':limites,'historico':hist,'info':info,'amostra':amostra}


def salvar(bundle):
    joblib.dump(bundle,ROOT/'modelos'/'trafego.joblib',compress=3)
    (ROOT/'resultados'/'metricas.json').write_text(json.dumps(bundle['info'],ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    bundle['amostra'].to_csv(ROOT/'resultados'/'amostra_teste.csv',index=False)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--limite-treino',type=int,default=300000); p.add_argument('--arvores',type=int,default=40)
    args=p.parse_args()
    df=pd.read_csv(ROOT/'dados'/'trafego.csv.gz',parse_dates=['data_hora'])
    bundle=treinar(df,args.limite_treino,args.arvores)
    salvar(bundle)
    print(json.dumps(bundle['info'],ensure_ascii=False,indent=2))
