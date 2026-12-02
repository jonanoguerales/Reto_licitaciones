import pickle,sys,re,json,unicodedata,warnings,openpyxl
from collections import Counter,defaultdict
warnings.filterwarnings('ignore')
R=pickle.load(open(sys.argv[1],'rb'));new=json.load(open('data/segunda_vuelta/decisiones_unidas.json'))
def n(s): return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if not unicodedata.combining(c)).lower())
byh=defaultdict(Counter)
for i in new:
    if i in R:
        for t in {R[i]['t'] or '',*R[i]['txt'].split(' | ')}: byh[R[i]['h']][len(t)]+=1
for h,c in byh.items(): print(h,'longitud máx.',max(c),'| repetidas >=150:',[(l,k) for l,k in c.most_common(400) if l>=150 and k>=3][:6])
cut=[i for i in new if i in R and any(len(t) in(199,200,255,256) or re.search(r'(\.\.\.|…)\s*$',t) for t in R[i]['txt'].split(' | '))]
print('\nposibles cortados',len(cut),Counter(R[i]['h'] for i in cut),Counter(new[i]['relevancia'] for i in cut))
w=openpyxl.load_workbook('data/raw/euskadi/contratos_2026.xlsx',read_only=True);s=w.worksheets[0];s.reset_dimensions();it=s.iter_rows(values_only=True);H=next(it)
k=lambda t: next(j for j,h in enumerate(H) if h and h.startswith(t));cn,co,ce=k('Titulo del Contrato'),k('Objeto del Contrato'),k('Expediente')
want={n(R[i]['x']):i for i in cut if 'euskadi' in R[i]['h']};got={}
for r in it:
    i=want.get(n(r[ce] if ce<len(r) else ''))
    if i and n(r[cn])[:25]==n(R[i]['t'])[:25]: got[i]=max([got.get(i,''),str(r[cn] or ''),str(r[co] or '')],key=len)
for i in cut:
    print('-',i,R[i]['x'],'|',new[i]['relevancia'],'|',R[i]['h'][:26],'|',repr(max((t for t in R[i]['txt'].split(' | ') if len(t) in(199,200,255,256) or re.search(r'(\.\.\.|…)\s*$',t)),key=len)[-110:]),'| OFICIAL:',(got[i][-150:] if i in got and len(got[i])>200 else ('sin texto más largo' if i in got else '-')))
