"""Importação auditável de arquivos horários, com mapeamento explícito de colunas."""
from pathlib import Path
import csv
import json
import re
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'dados' / 'brutos'
OUT = ROOT / 'dados' / 'trafego.csv.gz'
CONFIG = ROOT / 'configuracao.json'
ANOS = {2023, 2024, 2025}


def arquivos():
    return sorted(p for p in RAW.rglob('*') if p.is_file() and p.suffix.lower() in {'.csv', '.txt', '.xlsx'})


def detectar(p):
    if p.suffix.lower() == '.xlsx':
        return {'tipo': 'xlsx', 'planilha': 0}
    with p.open('rb') as f:
        b = f.read(65536)
    for enc in ('utf-8-sig', 'cp1252', 'latin1'):
        try:
            amostra = b.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        sep = csv.Sniffer().sniff(amostra, delimiters=';,\t|').delimiter
    except csv.Error:
        sep = max([';', ',', '\t', '|'], key=lambda s: amostra.splitlines()[0].count(s))
    return {'tipo': 'csv', 'encoding': enc, 'sep': sep}


def ler(p, opts, nrows=None, chunksize=None):
    if opts['tipo'] == 'xlsx':
        df = pd.read_excel(p, sheet_name=opts.get('planilha', 0), dtype=str, nrows=nrows)
        return iter([df]) if chunksize else df
    return pd.read_csv(p, sep=opts['sep'], encoding=opts['encoding'], dtype=str,
                       nrows=nrows, chunksize=chunksize, keep_default_na=False)


def inspecionar():
    lista = arquivos()
    if not lista:
        raise ValueError('Nenhum CSV/TXT/XLSX extraído em dados/brutos.')
    grupos = {}
    for p in lista:
        opts = detectar(p)
        df = ler(p, opts, nrows=5)
        key = json.dumps([opts, list(df.columns)], ensure_ascii=False, sort_keys=True)
        grupos.setdefault(key, []).append(p)
    return grupos


def escolher(prompt, cols, varios=False):
    while True:
        raw = input(prompt).strip()
        try:
            nums = [int(x.strip()) for x in raw.split(',')]
            if not varios and len(nums) != 1 or not all(1 <= n <= len(cols) for n in nums) or len(set(nums)) != len(nums):
                raise ValueError()
            vals = [cols[n-1] for n in nums]
            return vals if varios else vals[0]
        except ValueError:
            print('Digite o número da coluna ou números separados por vírgula, conforme solicitado.')


def configurar():
    grupos = inspecionar()
    regras = []
    for chave, paths in grupos.items():
        opts, cols = json.loads(chave)
        print('\nArquivos com este formato:', len(paths), '\nExemplo:', paths[0].relative_to(RAW))
        print(ler(paths[0], opts, nrows=5).to_string(index=False))
        for i, c in enumerate(cols, 1): print(f'{i}. {c}')
        locais = escolher('Coluna(s) que identificam unicamente o local (ex.: rodovia, praça, sentido; separados por vírgula): ', cols, True)
        data = escolher('Coluna de data ou data/hora: ', cols)
        tipo = input('A data já contém a hora? [s/N] ').strip().lower() == 's'
        hora = None if tipo else escolher('Coluna de hora: ', cols)
        fim = False if tipo else input('Hora numérica 1–24 representa FIM do intervalo? [s/N] ').strip().lower() == 's'
        formato = input('Formato de data (ex.: %d/%m/%Y; Enter = inferir dia/mês/ano): ').strip() or None
        volumes = escolher('Coluna de total de veículos OU colunas de categorias mutuamente exclusivas (vírgula): ', cols, True)
        decimal = input('Separador decimal [ponto por padrão, vírgula: v]: ').strip().lower()
        milhar = input('Separador de milhar presente? [p=ponto, v=vírgula, Enter=nenhum]: ').strip().lower()
        if (decimal == 'v' and milhar == 'v') or (decimal != 'v' and milhar == 'p'):
            raise ValueError('Separadores de decimal e milhar não podem ser iguais.')
        regras.append({'arquivos': [p.relative_to(RAW).as_posix() for p in paths], 'leitura': opts,
                       'local': locais, 'data': data, 'hora': hora, 'hora_fim_1_24': fim,
                       'formato_data': formato, 'volume': volumes, 'decimal': ',' if decimal == 'v' else '.',
                       'milhar': {'p':'.','v':','}.get(milhar)})
    print('\nSe mais de uma linha corresponder ao mesmo local e hora, o padrão é interromper.')
    print('Só escolha somar se confirmou que são contagens parciais mutuamente exclusivas, sem duplicatas nem totais misturados.')
    soma = input('Somar linhas de mesmo local/hora? [s/N] ').strip().lower() == 's'
    CONFIG.write_text(json.dumps({'regras': regras, 'duplicados': 'somar' if soma else 'erro'}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Mapeamento salvo em configuracao.json. Confira a equivalência semântica entre os anos.')


def normalizar(df, regra):
    locs = df[regra['local']].astype('string').apply(lambda c: c.str.strip().str.replace(r'\s+', ' ', regex=True).str.upper())
    local_ok = locs.notna().all(axis=1) & locs.ne('').all(axis=1)
    local = locs.fillna('').agg(' | '.join, axis=1)
    ds = df[regra['data']].astype('string').str.strip()
    # Data ISO não deve ser interpretada com dia e mês invertidos.
    formato = regra.get('formato_data')
    if formato:
        dt = pd.to_datetime(ds, format=formato, errors='coerce')
    else:
        iso = ds.str.match(r'^\d{4}-\d{2}-\d{2}', na=False)
        dt = pd.to_datetime(ds.where(~iso), format='mixed', dayfirst=True, errors='coerce')
        dt.loc[iso] = pd.to_datetime(ds[iso], format='mixed', dayfirst=False, errors='coerce')
    if regra.get('hora'):
        h = df[regra['hora']].astype('string').str.strip()
        num = pd.to_numeric(h, errors='coerce')
        # Aceita números inteiros ou HH:00[:00]; evita arredondar intervalos sub-horários.
        text_h = h.str.extract(r'^(\d{1,2}):00(?::00)?$')[0]
        num = num.fillna(pd.to_numeric(text_h, errors='coerce'))
        if regra.get('hora_fim_1_24'):
            num = num.where(num.between(1, 24)) - 1
        else:
            num = num.where(num.between(0, 23))
        num = num.where(num.mod(1).eq(0))
        dt = dt.dt.normalize() + pd.to_timedelta(num.astype(float), unit='h')
    else:
        dt = dt.where(dt.dt.minute.eq(0) & dt.dt.second.eq(0))
    vals = []
    for col in regra['volume']:
        s = df[col].astype('string').str.strip()
        if regra.get('milhar'): s = s.str.replace(regra['milhar'], '', regex=False)
        if regra.get('decimal') == ',': s = s.str.replace(',', '.', regex=False)
        v = pd.to_numeric(s, errors='coerce')
        vals.append(v.where(v.ge(0) & v.mod(1).eq(0) & np.isfinite(v.astype(float))))
    volume = pd.concat(vals, axis=1).sum(axis=1, min_count=len(vals))
    valid = local_ok & dt.notna() & dt.dt.year.isin(ANOS) & volume.notna()
    return pd.DataFrame({'local': local[valid], 'data_hora': dt[valid], 'volume': volume[valid].astype('int64')}), int((~valid).sum())


def preparar(config=None):
    config = config or json.loads(CONFIG.read_text(encoding='utf-8'))
    partes, auditoria = [], []
    vistos = set()
    somar = config.get('duplicados') == 'somar'
    for regra in config['regras']:
        for nome in regra['arquivos']:
            if nome in vistos: raise ValueError(f'Arquivo mapeado mais de uma vez: {nome}')
            vistos.add(nome)
            p = RAW / nome
            total = removidos = 0
            for chunk in ler(p, regra['leitura'], chunksize=150_000):
                total += len(chunk)
                normal, n = normalizar(chunk, regra)
                removidos += n
                if somar:
                    normal = normal.groupby(['local','data_hora'], as_index=False)['volume'].sum()
                partes.append(normal)
            auditoria.append({'arquivo': nome, 'linhas_originais':total, 'linhas_invalidas':removidos})
            print(f'{nome}: {total:,} linhas; {removidos:,} descartadas', flush=True)
    if not partes: raise ValueError('Não há dados mapeados.')
    df = pd.concat(partes, ignore_index=True)
    repetidos = int(df.duplicated(['local','data_hora'], keep=False).sum())
    if repetidos and not somar:
        exemplo = df[df.duplicated(['local','data_hora'], keep=False)].head(8).to_string(index=False)
        raise ValueError(f'Local/hora repetidos ({repetidos:,}). Revise identidade, categorias e duplicatas.\n{exemplo}')
    if somar: df = df.groupby(['local','data_hora'], as_index=False)['volume'].sum()
    if df.empty: raise ValueError('Nenhum registro válido. Confira as colunas e formatos.')
    df = df.sort_values(['data_hora','local']).reset_index(drop=True)
    df.to_csv(OUT, index=False, compression='gzip')
    resumo = {'arquivos': auditoria, 'registros_finais': len(df), 'locais': int(df.local.nunique()),
              'anos': {str(k):int(v) for k,v in df.data_hora.dt.year.value_counts().sort_index().items()},
              'inicio':str(df.data_hora.min()), 'fim':str(df.data_hora.max()), 'politica_duplicados':config.get('duplicados'),
              'linhas_repetidas_apos_pre_agregacao':repetidos}
    (ROOT/'resultados'/'preparacao.json').write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return df


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('acao', choices=['inspecionar','configurar','preparar'])
    a = parser.parse_args().acao
    if a == 'inspecionar':
        for k, ps in inspecionar().items():
            opts, cols = json.loads(k)
            print('\n',len(ps),'arquivos:',ps[0].relative_to(RAW),opts,cols)
            print(ler(ps[0],opts,nrows=5).to_string(index=False))
    elif a == 'configurar': configurar()
    else: preparar()
