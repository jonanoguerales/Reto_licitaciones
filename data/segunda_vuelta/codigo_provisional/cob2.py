import csv,pickle,sys,re,unicodedata,warnings,json,openpyxl
from collections import Counter,defaultdict
warnings.filterwarnings('ignore')
R=pickle.load(open(sys.argv[1],'rb'));new=json.load(open('data/segunda_vuelta/decisiones_unidas.json'))
def n(s): return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if not unicodedata.combining(c)).lower())
print('== NAVARRA en ZIP con DOC_CN 24/11')
nz={i:r for i,r in R.items() if r['h']=='hacienda.navarra.es'}
for i,r in nz.items():
    if '2026-11-24' in r['n'].get('DOC_CN',()): print('-',i,r['x'],'|',r['pbl'],r['cpv'][:2],'|',sorted(r['n']['DOC_CN']),'|',' '.join(r['t'].split())[:90])
print('-- búsqueda de los 4 oficiales por CPV+importe')
for row in csv.DictReader(open('data/raw/navarra/anuncios_2026.csv',encoding='utf-8-sig')):
    if row['FechaPublicacion']!='24/11/2026': continue
    cp=set(re.findall(r'\d{8}',row['CPV']));p={row['PrecioLicitacion'],row['ValorEstimado']};p={float(x.replace('.','').replace(',','.')) for x in p if x}
    m=[(i,r['pbl'],sorted(r['n'].get('DOC_CN',())),r['t'][:60]) for i,r in nz.items() if cp&set(r['cpv']) and r['pbl'] and any(abs(float(r['pbl'])-q)<1 for q in p)]
    print('-',row['BreveDescripcion'][:60],p,cp,'->',m[:2])
print('\n== EUSKADI')
w=openpyxl.load_workbook('data/raw/euskadi/contratos_2026.xlsx',read_only=True);s=w.worksheets[0];s.reset_dimensions();it=s.iter_rows(values_only=True);H=next(it)
def col(t): return next(k for k,h in enumerate(H) if h and h.startswith(t))
c={k:col(v) for k,v in dict(nom='Titulo del Contrato',obj='Objeto del Contrato',tipo='Tipo de Anuncio',pub='Fecha de publicac',exp='Expediente',est='Estado de la tram',men='Contrato menor',org='Entidad que impulsa',lim='Fecha l',url='URL amigable',fis='URL f',cre='Fecha de creac').items()}
A=[{k:(str(r[j]).strip() if j<len(r) and r[j] is not None else '') for k,j in c.items()} for r in it]
print('filas',len(A),'pub 24/11',sum(a['pub'].startswith('24/11/2026') for a in A),'creadas 24/11',sum(a['cre'].startswith('24/11/2026') for a in A))
D=[a for a in A if a['pub'].startswith('24/11/2026') and a['men'].lower()!='true']
print('pub 24/11 no menores',len(D),'estados',Counter(a['est'] for a in D).most_common(8),'tipos',Counter(a['tipo'] for a in D).most_common(5))
ez={i:r for i,r in R.items() if r['h']=='www.contratacion.euskadi.eus'};X=defaultdict(list)
for i,r in ez.items(): X[n(r['x'])].append(i)
def en(a): 
    t=[i for i in X.get(n(a['exp']),[])]
    return [i for i in t if n(a['nom'])[:25]==n(R[i]['t'])[:25] or n(a['org'])[:12] in n(R[i]['o'])] or ([] )
ok=[a for a in D if en(a)];no=[a for a in D if not en(a)]
print('encontradas en el ZIP',len(ok),'de ellas revisadas en la 2ª vuelta',sum(any(i in new for i in en(a)) for a in ok),'| no encontradas',len(no),Counter(a['est'] for a in no).most_common(6))
nr=[a for a in ok if not any(i in new for i in en(a))]
print('\nEN ZIP PERO NO REVISADAS',len(nr),Counter(a['est'] for a in nr).most_common(6),'fechas DOC_CN',Counter(tuple(sorted(R[en(a)[0]]['n'].get('DOC_CN',())))[-1:] for a in nr).most_common(5))
def sh(L,k=70):
    for a in L[:k]: print('-',a['exp'],'|',a['org'][:38],'|',a['est'][:30],'|lím',a['lim'],'|',(a['nom'] or a['obj'])[:150],'|',[ (i,sorted(R[i]['n'].get('DOC_CN',()))[-2:]) for i in en(a)[:1]])
ab=re.compile(r'(?i)abierto|presentaci|plazo|licitaci')
sh(nr,60);print('\nNO ENCONTRADAS');sh(no,60)
