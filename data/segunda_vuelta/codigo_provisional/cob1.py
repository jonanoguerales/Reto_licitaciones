import csv,pickle,sys,re,unicodedata,warnings,json
from collections import Counter
warnings.filterwarnings('ignore')
R=pickle.load(open(sys.argv[1],'rb'))
def n(s): return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',s or '') if not unicodedata.combining(c)).lower())
new=json.load(open('data/segunda_vuelta/decisiones_unidas.json'))
rows=list(csv.DictReader(open('data/raw/navarra/anuncios_2026.csv',encoding='utf-8-sig')))
print('NAVARRA filas',len(rows),'últimas fechas',sorted({tuple(reversed(r['FechaPublicacion'].split('/'))) for r in rows})[-4:])
d=[r for r in rows if r['FechaPublicacion']=='24/11/2026'];nz={i:r for i,r in R.items() if r['h']=='hacienda.navarra.es'}
print('del 24/11:',len(d),'| en ZIP con DOC_CN 24/11:',sum('2026-11-24' in r['n'].get('DOC_CN',()) for r in nz.values()))
for r in d:
    k=n(r['BreveDescripcion'])[:60];m=[(i,sorted(x['n'].get('DOC_CN',()))) for i,x in nz.items() if k and (k in n(x['txt']) or n(x['t'])[:60]==k)]
    print('-',r['BreveDescripcion'][:110],'|',r['ValorEstimado'],'|',r['CPV'][:60],'|',r['Estado'],'| ZIP:',m[:2],'| revisada:',[i in new for i,_ in m][:2])
import openpyxl
w=openpyxl.load_workbook('data/raw/euskadi/contratos_2026.xlsx',read_only=True)
for s in w:
    s.reset_dimensions();it=s.iter_rows(values_only=True);c=0
    for k,r in enumerate(it):
        c+=1
        if k<3: print('EUSKADI',s.title,k,len(r),[str(x)[:50] for x in r[:90] if x is not None])
    print('filas',s.title,c)
print('\nTEXTOS cortados en lotes');
for i in('1044:20147329','1044:20693376','1044:20997646','1044:20997799'):
    print(i,[p[-70:] for p in R[i]['txt'].split(' | ') if re.search(r'(\.\.\.|…)\s*$',p.strip())], '| máx. longitud',max(map(len,R[i]['txt'].split(' | '))))
print('textos que acaban en ... o … en todo el ZIP:',sum(bool(re.search(r'(\.\.\.|…)\s*( \| |$)',R[i]['txt'])) for i in new if i in R))
