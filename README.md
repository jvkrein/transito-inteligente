# Trânsito Inteligente
UTFPR – Dois Vizinhos | Sistemas Inteligentes Aplicados
Pedro Augusto Marangoni, Jhean Felipe Andrioli Gotardo e João Victor Krein.

## Executar no Windows
1. Extraia o ZIP em uma pasta local. Instale Python 3.12 de 64 bits, se ainda não tiver (marque Add Python to PATH). Instalador oficial: https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe.
2. Execute `INSTALAR.bat` uma vez (instala as bibliotecas em `.venv`). É necessária conexão à internet nesta etapa.
3. Execute `INICIAR.bat`. Abra o endereço mostrado no terminal, normalmente http://127.0.0.1:8501.
4. Escolha uma praça/sentido, data, horário e modelo. Use o menu lateral para acessar Avaliação dos modelos e Dados e metodologia.

O ZIP já contém a base consolidada, os dois modelos treinados, métricas, amostra de teste e relatório. Não é necessário baixar os RARs ou treinar de novo para demonstrar. A versão anterior foi validada no Windows; a interface atual foi verificada em execução simulada das três páginas e deve ser conferida no navegador.

## Escopo e dados
ARTESP, volume de tráfego horário de praças de pedágio, lote L01-AUTOBAN, 2023–2025. Somam-se as contagens de veículos por classe, cabine, passagem e pagamento, para cada praça, sentido e hora; não são somados os números de eixos em si. Incluem-se passagens válidas, isentas e evasões. A estrutura das categorias mudou entre anos; a soma usa as categorias disponíveis em cada arquivo, assumindo que representam contagens de veículos distintas. A equivalência semântica das categorias não foi confirmada por documentação independente. Não se trata de todo o tráfego rodoviário paulista nem de congestionamento em tempo real.

420.884 registros horários consolidados; 17 identificadores de praça/sentido, dos quais 16 elegíveis para os modelos. O filtro excluiu 22 registros de um identificador sem cobertura suficiente nas três divisões. Random Forest com 40 árvores, profundidade 16, folha mínima 5. Treino, validação e teste cronológicos, com seleção por MAE de validação. No teste, MAE 146,71, RMSE 240,60 e R² 0,9545 para Random Forest.

## Reproduzir (opcional)
- A base consolidada está em `dados/trafego.csv.gz`. `TREINAR_NOVAMENTE.bat` treina com essa base, sem RARs.
- Para reproduzir a preparação, baixe as fontes em `fontes.json`, extraia os CSVs em `dados/brutos/2023`, `dados/brutos/2024` e `dados/brutos/2025`. Em 2023 use o CSV anual (ou previamente filtrado em L01); em 2024 e 2025 basta o CSV L01. Não inclua cópias duplicadas. Execute `PREPARAR_E_TREINAR.bat`. Pode ser necessário espaço em disco e memória adicionais.
- `preparar_artesp.py`: transformação específica dos arquivos reais. `preparacao.py`: utilitário genérico/experimental da versão inicial.
- `notebooks/analise.ipynb`: exploração dos dados; pode ser aberto com Jupyter (instalação opcional: `pip install jupyter`).
- `resultados/preparacao.json`: auditoria; `metricas.json`: métricas; `amostra_teste.csv`: amostra real com previsões. O artigo está em `relatorio/Artigo_Transito_Inteligente.pdf`.
- Testes: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.

## Entrega
Leia `ROTEIRO_DEMONSTRACAO.md` e o artigo PDF. Execute a aplicação, verifique as páginas e faça capturas reais se necessário. Não há hospedagem externa ou submissão automática no Moodle.

Fonte: https://dadosabertos.artesp.sp.gov.br/dataset/volume-de-trafego
