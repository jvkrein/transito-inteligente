"""Consulta de volume horário e avaliação dos modelos."""
from datetime import date, datetime, time
from pathlib import Path
from html import escape
import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from treinamento import prever, categoria

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='Trânsito Inteligente', layout='wide', initial_sidebar_state='expanded')
INK='#20303b'; BLUE='#365b73'; MUTED='#697a82'; PAPER='#f6f5f1'
CORES={'Baixo':'#43806c','Moderado':'#ae7d2b','Intenso':'#a34e43'}
DIAS=['Segunda-feira','Terça-feira','Quarta-feira','Quinta-feira','Sexta-feira','Sábado','Domingo']
st.markdown('''<style>
.block-container{max-width:1280px;padding:2rem 3rem 3rem;}
[data-testid="stHeader"]{background:transparent;}
[data-testid="stToolbar"]{visibility:hidden;}
[data-testid="stSidebar"]{background:#e7eae6;border-right:1px solid #cbd2cf;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{font-size:.83rem;}
[data-testid="stSidebar"] h2{font-size:1rem!important;}
[data-testid="stSidebar"] [role="radiogroup"]{gap:6px;}
h1,h2,h3{letter-spacing:-.035em;}
h1{font-size:2rem!important;font-weight:650!important;}
h2{font-size:1.28rem!important;font-weight:650!important;}
h3{font-size:1.05rem!important;}
.brand{border-top:5px solid #365b73;padding:15px 0 13px;line-height:1.15;font-size:1.48rem;font-weight:700;letter-spacing:-.055em;}
.brand small{display:block;font-weight:500;letter-spacing:.03em;font-size:.68rem;color:#64767b;margin-top:9px;}
.mast{border-bottom:1px solid #c7ceca;display:flex;justify-content:space-between;align-items:center;padding-bottom:12px;color:#62727a;font-size:.78rem;letter-spacing:.045em;}
.mast b{color:#20303b;letter-spacing:0;}
.result{border-top:1px solid #bec9c5;border-bottom:1px solid #bec9c5;background:#ecefeb;padding:20px 24px;display:grid;grid-template-columns:1.4fr 1fr;gap:22px;align-items:center;}
.kicker{font-size:.74rem;text-transform:uppercase;letter-spacing:.09em;color:#62727a;font-weight:600;}
.big{font-size:clamp(2.5rem,5vw,4.5rem);line-height:1.08;letter-spacing:-.075em;font-weight:650;font-variant-numeric:tabular-nums;color:#20303b;}
.result p{margin:5px 0 0;color:#50616a;font-size:.83rem;}
.intensity{border-left:4px solid var(--tone);padding-left:15px;}
.intensity strong{display:block;color:var(--tone);font-size:1.65rem;letter-spacing:-.045em;}
.sectionline{margin:14px 0 0;padding:12px 0 5px;border-top:1px solid #c7ceca;display:flex;justify-content:space-between;align-items:center;}
.sectionline b{font-size:1.03rem;letter-spacing:-.02em;}.sectionline span{font-size:.75rem;color:#62727a;}
.strip{display:grid;grid-template-columns:repeat(24,minmax(0,1fr));gap:3px;margin:8px 0 0;}
.strip i{height:18px;border:1px solid transparent;display:block;border-radius:1px;}
.strip i.sel{outline:2px solid #20303b;outline-offset:2px;}
.axis{display:flex;justify-content:space-between;color:#65747b;font:11px ui-monospace,monospace;margin:6px 0 0;}
.legend{display:flex;gap:18px;flex-wrap:wrap;margin:10px 0;font-size:.76rem;color:#52636b;}.legend i{display:inline-block;width:9px;height:9px;margin-right:5px;}
.note{font-size:.82rem;color:#52636b;padding:11px 0;border-top:1px solid #c7ceca;line-height:1.6;}
.number{font-size:1.8rem;font-weight:650;letter-spacing:-.04em;font-variant-numeric:tabular-nums;line-height:1.2;}
.stat{border-top:2px solid #a7b4b4;padding:12px 0;}.stat small{color:#62727a;}
@media(max-width:800px){.block-container{padding:1.4rem 1rem 2rem}.result{padding:16px;grid-template-columns:1fr;gap:12px}.strip{gap:2px}.mast{gap:10px}}
</style>''',unsafe_allow_html=True)

def numero(v, casas=0):
    return f'{v:,.{casas}f}'.translate(str.maketrans(',.','.,'))

def html(s):
    st.markdown(s,unsafe_allow_html=True)

def secao(nome, detalhe=''):
    html(f'<div class="sectionline"><b>{escape(nome)}</b><span>{escape(detalhe)}</span></div>')

def stat(rotulo,valor,detalhe):
    html(f'<div class="stat"><div class="kicker">{escape(rotulo)}</div><div class="number">{escape(str(valor))}</div><small>{escape(detalhe)}</small></div>')

def grafico(fig, altura=350, hover='closest'):
    fig.update_layout(template='plotly_white',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font={'family':'Arial','color':INK,'size':12},height=altura,margin={'l':8,'r':10,'t':38,'b':12},legend={'orientation':'h','y':1.12,'x':0},hovermode=hover,separators=',.')
    fig.update_xaxes(showgrid=False,linecolor='#b9c5c4',zeroline=False)
    fig.update_yaxes(gridcolor='#dce1dd',zerolinecolor='#b9c5c4',rangemode='tozero')
    st.plotly_chart(fig,use_container_width=True,config={'displaylogo':False,'displayModeBar':False,'scrollZoom':False})

ARQ=ROOT/'modelos'/'trafego.joblib'
if not ARQ.exists():
    st.error('Modelo treinado não encontrado. Extraia o pacote completo.');st.stop()
@st.cache_resource
def carregar(mtime): return joblib.load(ARQ)
b=carregar(ARQ.stat().st_mtime_ns)
info,modelos,limites=b['info'],b['modelos'],b['limites']
with st.sidebar:
    html('<div class="brand">Trânsito<br>Inteligente<small>ANÁLISE DE VOLUME HORÁRIO</small></div>')
    pagina=st.radio('Navegação',['Consulta de tráfego','Avaliação dos modelos','Dados e metodologia'],label_visibility='collapsed')
    st.divider()
    if pagina=='Consulta de tráfego':
        st.markdown('**Parâmetros da consulta**')
        local=st.selectbox('Praça e sentido',sorted(limites),format_func=lambda x:x.replace('|',' · '))
        dia=st.date_input('Data',date.today(),min_value=date(2023,1,1),max_value=date(2035,12,31),format='DD/MM/YYYY')
        hora=st.selectbox('Hora',range(24),index=8,format_func=lambda x:f'{x:02d}:00')
        nome=st.selectbox('Modelo',list(modelos),index=list(modelos).index(info['melhor']))
        st.caption('A consulta é recalculada ao alterar os parâmetros.')
    st.divider()
    st.caption('ARTESP / AutoBAn · Lote L01\n\nBase histórica de 2023–2025\n\nUTFPR — Sistemas Inteligentes Aplicados')

html('<div class="mast"><b>Rodovias concedidas / SP</b><span>ARTESP · 2023–2025</span></div>')
if pagina=='Consulta de tráfego':
    st.title('Consulta de tráfego')
    st.caption(f'{local.replace("|"," · ")} — {DIAS[dia.weekday()]}, {dia:%d/%m/%Y} · {hora:02d}:00–{hora:02d}:59')
    dia_df=pd.DataFrame({'local':[local]*24,'data_hora':pd.date_range(datetime.combine(dia,time()),periods=24,freq='h')})
    dia_df['previsao']=prever(modelos[nome],dia_df)
    a1,a2=limites[local]; v=float(dia_df.previsao.iloc[hora]); cat=categoria(v,(a1,a2))
    cats=[categoria(x,(a1,a2)) for x in dia_df.previsao]; pico=int(dia_df.previsao.idxmax())
    html(f'<div class="result"><div><div class="kicker">Volume estimado às {hora:02d}:00</div><div class="big">{numero(v)}</div><p>veículos por hora · {escape(nome)}</p></div><div class="intensity" style="--tone:{CORES[cat]}"><div class="kicker">Intensidade relativa</div><strong>{cat}</strong><p>MAE no teste: {numero(info["teste"][nome]["MAE"],1)} veículos/hora</p></div></div>')
    secao('Perfil diário','24 horas · previsão e média histórica')
    strip=''.join(f'<i class="{"sel" if i==hora else ""}" style="background:{CORES[c]}" title="{i:02d}:00 — {c} — {numero(dia_df.previsao.iloc[i])} veículos/hora"></i>' for i,c in enumerate(cats))
    html(f'<div class="strip">{strip}</div><div class="axis"><span>00h</span><span>06h</span><span>12h</span><span>18h</span><span>23h</span></div><div class="legend">'+''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k,c in CORES.items())+'</div>')
    h=b['historico'];h=h[(h.local==local)&(h.dia_semana==dia.weekday())].sort_values('hora')
    fig=go.Figure();fig.add_bar(x=list(range(24)),y=dia_df.previsao,name='Previsão',marker={'color':[CORES[c] if i==hora else BLUE for i,c in enumerate(cats)],'opacity':.85},hovertemplate='%{y:,.0f} veículos<extra>Previsão</extra>')
    fig.add_scatter(x=h.hora,y=h['mean'],name='Média histórica (treino)',mode='lines+markers',marker={'size':4},line={'color':'#8b7661','width':2,'dash':'dot'},hovertemplate='%{y:,.0f} veículos<extra>Histórico</extra>')
    fig.update_layout(bargap=.28,yaxis_title='Veículos/hora');fig.update_xaxes(tickmode='array',tickvals=list(range(0,24,2))+[23],ticktext=[f'{x:02d}h' for x in range(0,24,2)]+['23h'],range=[-.65,23.65]);grafico(fig,340,'x unified')
    c1,c2=st.columns([3,1]);c1.caption(f'Pico estimado: {pico:02d}:00 · {numero(dia_df.previsao.max())} veículos/hora.')
    exportar=dia_df[['data_hora','previsao']].copy();exportar.insert(0,'local',local);exportar['modelo']=nome;exportar['intensidade']=cats;exportar['previsao']=exportar.previsao.round().astype(int)
    c2.download_button('Exportar CSV',exportar.to_csv(index=False,sep=';').encode('utf-8-sig'),file_name=f'previsao_{dia.isoformat()}.csv',mime='text/csv')
    with st.expander('Limites de intensidade e tabela horária'):
        st.write(f'Baixo: até {numero(a1,1)}; moderado: acima de {numero(a1,1)} até {numero(a2,1)}; intenso: acima de {numero(a2,1)} veículos/hora. Tercis calculados no treino para este local.')
        tab=pd.DataFrame({'Hora':[f'{i:02d}:00' for i in range(24)],'Veículos/hora':exportar.previsao,'Intensidade':cats});st.dataframe(tab,hide_index=True,use_container_width=True)
    texto='Intensidade relativa de volume, não congestionamento. Sem dados em tempo real.'
    if dia>pd.Timestamp(info['periodo']['fim']).date() or dia<pd.Timestamp(info['periodo']['inicio']).date(): texto='Data fora do período observado: estimativa de padrões recorrentes, sem informação sobre eventos futuros. '+texto
    html(f'<div class="note">{escape(texto)}</div>')
elif pagina=='Avaliação dos modelos':
    st.title('Avaliação dos modelos')
    melhor=info['melhor'];met=info['teste'][melhor];base=info['teste']['Regressão Linear']
    st.caption(f'Modelo selecionado: {melhor} · {info["criterio"]}. Resultados em períodos separados.')
    for col,r,v,d in zip(st.columns(3),['MAE','RMSE','R²'],[numero(met['MAE'],2),numero(met['RMSE'],2),numero(met['R2'],4)],['Erro absoluto médio','Raiz do erro quadrático médio','Coeficiente de determinação']):
        with col: stat(r,v,d)
    secao('Comparação no teste final','Erros em veículos/hora')
    l,r=st.columns([1,1.1]);
    with l:
        for label,key in [('Teste final','teste'),('Validação temporal','validacao')]:
            st.markdown(f'**{label}**');tab=pd.DataFrame(info[key]).T.rename(columns={'R2':'R²'});st.dataframe(tab.style.format({'MAE':lambda x:numero(x,2),'RMSE':lambda x:numero(x,2),'R²':lambda x:numero(x,4)}),use_container_width=True)
    with r:
        fig=go.Figure()
        for key in modelos: fig.add_bar(name=key,x=['MAE','RMSE'],y=[info['teste'][key]['MAE'],info['teste'][key]['RMSE']],marker_color=BLUE if key==melhor else '#ae9b85')
        fig.update_layout(barmode='group',bargap=.32);grafico(fig,305)
    if base['MAE']>0: st.caption(f'Redução do MAE em relação à Regressão Linear: {numero(100*(1-met["MAE"]/base["MAE"]),1)}%.')
    secao('Observado × previsto','Amostra de teste'); escolha=st.selectbox('Modelo do gráfico',list(modelos),index=list(modelos).index(melhor));am=b['amostra'];mx=max(am.volume.max(),am[escolha].max())
    fig=go.Figure();fig.add_scatter(x=am.volume,y=am[escolha],mode='markers',name='Amostra',marker={'size':5,'color':BLUE,'opacity':.3});fig.add_scatter(x=[0,mx],y=[0,mx],mode='lines',name='Previsão ideal',line={'color':'#8b7661','dash':'dash'});fig.update_layout(xaxis_title='Volume observado',yaxis_title='Volume previsto');grafico(fig,350)
    st.caption('MAE e RMSE menores são melhores; R² não representa porcentagem de acertos.')
else:
    st.title('Dados e metodologia');st.caption('Sistemas Inteligentes Aplicados — UTFPR, Dois Vizinhos')
    cont=info['contagens'];total=sum(cont[k] for k in ['treino','validacao','teste'])
    for c,r,v,d in zip(st.columns(3),['Registros elegíveis','Praças e sentidos','Anos'],[numero(total),info['locais'],'2023–2025'],['Após seleção dos locais','Identificadores locais','ARTESP / AutoBAn']):
        with c: stat(r,v,d)
    secao('Divisão cronológica','Sem uso do teste na seleção')
    tab=pd.DataFrame({'Etapa':['Treinamento','Validação','Teste'],'Registros':[cont[k] for k in ['treino','validacao','teste']]});tab['Proporção']=tab.Registros.map(lambda n:f'{numero(100*n/total,1)}%');st.dataframe(tab,hide_index=True,use_container_width=True)
    st.caption(f'Validação a partir de {pd.Timestamp(info["cortes"]["validacao_inicio"]):%d/%m/%Y}; teste a partir de {pd.Timestamp(info["cortes"]["teste_inicio"]):%d/%m/%Y}. Excluídos: {numero(cont["excluidos_locais"])} registros.')
    secao('Método');st.write('Preparação dos registros horários, regressão supervisionada com Regressão Linear e Random Forest, avaliação cronológica e classificação por tercis locais calculados exclusivamente no treinamento. Atributos: local, hora, dia da semana, mês, fim de semana e codificação cíclica do tempo.')
    secao('Escopo e limitações');st.write('Praças de pedágio e sentidos do lote L01 AutoBAn. Não há monitoramento em tempo real, velocidade, capacidade, clima ou incidentes. A equivalência das categorias de veículos entre os anos não foi confirmada por documentação independente.');st.write('Fonte: [ARTESP — Volume de Tráfego](https://dadosabertos.artesp.sp.gov.br/dataset/volume-de-trafego).')
    secao('Equipe');st.write('Pedro Augusto Marangoni · Jhean Felipe Andrioli Gotardo · João Victor Krein')
