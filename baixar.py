"""Baixa os arquivos oficiais; a extração dos RAR é feita pelo usuário."""
from pathlib import Path
import json
from urllib.request import urlopen, Request
import shutil

ROOT = Path(__file__).resolve().parent
for ano, url in json.loads((ROOT / 'fontes.json').read_text()).items():
    pasta = ROOT / 'dados' / 'brutos' / ano
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / (ano + '.rar')
    if destino.exists():
        print(f'{ano}: arquivo já existe; confira a integridade antes de extrair.')
        continue
    parcial = destino.with_suffix('.part')
    try:
        print(f'Baixando {ano} ...', flush=True)
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as resposta, parcial.open('wb') as f:
            shutil.copyfileobj(resposta, f)
        with parcial.open('rb') as f:
            if not f.read(7).startswith(b'Rar!\x1a\x07'):
                raise ValueError('O servidor não retornou um arquivo RAR.')
        parcial.replace(destino)
    except Exception as e:
        parcial.unlink(missing_ok=True)
        print(f'Falha {ano}: {e}. Baixe manualmente pelo link: {url}')
print('Extraia os RAR dentro das respectivas pastas de ano.')
