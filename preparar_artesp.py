"""Preparação dos dados oficiais de pedágio, lote L01 AutoBAn."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parent
KEY=['DATA','HORA','LOTE','PRACA','SENTIDO','TIPO_CABINE','TIPO_PASSAGEM','TP_PAGAMENTO']
def main():
    partes=[]; audit=[]
    for ano in (2023,2024,2025):
        arquivos=[p for p in (ROOT/'dados'/'brutos'/str(ano)).glob('*.csv') if ano==2023 or 'L01-' in p.name]
        if len(arquivos)!=1: raise ValueError(f'Coloque o CSV oficial de {ano} em dados/brutos/{ano}.')
        p=arquivos[0]; cols=pd.read_csv(p,nrows=0).columns.tolist(); volumes=[c for c in cols if '-EIXOS ' in c or c=='ESPECIAL']
        frame=[]; orig=selected=invalid=0
        for df in pd.read_csv(p,chunksize=150000,dtype={c:'string' for c in KEY}):
            orig+=len(df); df=df[df.LOTE.str.strip().eq('L01-AUTOBAN')].copy(); selected+=len(df)
            if df.empty: continue
            for c in KEY: df[c]=df[c].str.strip().str.upper()
            v=df[volumes].apply(pd.to_numeric,errors='coerce'); h=pd.to_numeric(df.HORA,errors='coerce'); dt=pd.to_datetime(df.DATA,format='%Y-%m-%d',errors='coerce')
            good=df[KEY].notna().all(axis=1)&df[KEY].ne('').all(axis=1)&dt.dt.year.eq(ano)&h.between(0,23)&h.mod(1).eq(0)&v.notna().all(axis=1)&v.ge(0).all(axis=1)&v.mod(1).eq(0).all(axis=1)
            invalid+=int((~good).sum()); df=df.loc[good,KEY].copy(); v=v.loc[good]; df['volume']=v.sum(axis=1).astype('int64'); df['hash_categorias']=pd.util.hash_pandas_object(v,index=False).to_numpy(); frame.append(df)
        df=pd.concat(frame,ignore_index=True); before=len(df); df=df.drop_duplicates(); exact=before-len(df)
        conflict=int(df.duplicated(KEY,keep=False).sum())
        if conflict: raise ValueError(f'{ano}: {conflict} registros de mesma chave com categorias diferentes; revisar antes de somar.')
        print(ano,'linhas',orig,'L01',selected,'inválidas',invalid,'duplicatas',exact,'tipos',df.TIPO_PASSAGEM.unique().tolist(),flush=True)
        df['data_hora']=pd.to_datetime(df.DATA,format='%Y-%m-%d')+pd.to_timedelta(df.HORA.astype(int),unit='h'); df['local']=df.PRACA+' | '+df.SENTIDO
        out=df.groupby(['local','data_hora'],as_index=False).volume.sum(); partes.append(out)
        audit.append({'arquivo':p.name,'ano':ano,'linhas_originais':orig,'linhas_l01':selected,'linhas_invalidas':invalid,'duplicatas_exatas':exact,'conflitos':conflict,'registros_horarios':len(out),'locais':int(out.local.nunique()),'categorias':volumes,'tipos_passagem':sorted(df.TIPO_PASSAGEM.unique().tolist()),'locais_por_ano':sorted(out.local.unique().tolist())})
        del df,frame
    df=pd.concat(partes,ignore_index=True).sort_values(['data_hora','local']); assert not df.duplicated(['local','data_hora']).any()
    df.to_csv(ROOT/'dados'/'trafego.csv.gz',index=False,compression='gzip')
    resumo={'arquivos':audit,'registros_finais':len(df),'locais':int(df.local.nunique()),'anos':{str(k):int(v) for k,v in df.data_hora.dt.year.value_counts().sort_index().items()},'inicio':str(df.data_hora.min()),'fim':str(df.data_hora.max()),'politica_duplicados':'remoção de duplicatas exatas e soma de estratos de cabine, passagem e pagamento; conflitos bloqueiam processamento','escopo':'L01-AUTOBAN; praças e sentidos','observacao_2023':'O CSV pode estar previamente filtrado para L01; linhas_originais é o número de linhas do CSV efetivamente processado.'}
    (ROOT/'resultados'/'preparacao.json').write_text(json.dumps(resumo,ensure_ascii=False,indent=2),encoding='utf-8'); print('Dados finais:',len(df),'locais:',df.local.nunique(),flush=True)
if __name__=='__main__': main()
