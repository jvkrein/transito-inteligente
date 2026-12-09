import unittest
import pandas as pd
import numpy as np
from preparacao import normalizar
from treinamento import treinar, prever, categoria

class TestPipeline(unittest.TestCase):
    def test_normalizar(self):
        df=pd.DataFrame({'praça':['A','A','B','B'],'data':['02/01/2023','2024-01-02','2025-02-03','2025-02-03'],'hora':['08:00','9','24','10'],'total':['100','200','300','-1']})
        regra={'local':['praça'],'data':'data','hora':'hora','volume':['total'],'decimal':'.'}
        ok,invalid=normalizar(df,regra)
        self.assertEqual(invalid,2); self.assertEqual(ok.volume.tolist(),[100,200]); self.assertEqual(ok.data_hora.dt.day.tolist(),[2,2])
    def test_treino_sintetico(self):
        # Dados artificiais SOMENTE para verificar funcionamento técnico; não geram entregas de resultados.
        dt=pd.date_range('2023-01-01',periods=24*65,freq='h')
        df=pd.concat([pd.DataFrame({'local':site,'data_hora':dt,'volume':100+dt.hour*10+delta}) for site,delta in [('A',0),('B',50)]],ignore_index=True)
        b=treinar(df,limite_treino=2500,arvores=5)
        self.assertEqual(set(b['limites']),{'A','B'})
        self.assertEqual(set(b['info']['teste']),{'Regressão Linear','Random Forest'})
        self.assertTrue((prever(b['modelos'][b['info']['melhor']],df.iloc[:3])>=0).all())
        self.assertEqual(categoria(10,[20,30]),'Baixo'); self.assertEqual(categoria(25,[20,30]),'Moderado'); self.assertEqual(categoria(31,[20,30]),'Intenso')
        self.assertIn('mean',b['historico'].columns)
if __name__=='__main__': unittest.main()
