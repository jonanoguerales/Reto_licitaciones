import pickle,sys,re,unicodedata,warnings,json,openpyxl,zipfile
from collections import Counter,defaultdict
from lxml import etree
warnings.filterwarnings('ignore')
R=pickle.load(open(sys.argv[1],'rb'));T='2026-11-24'
def n(s): return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if not unicodedata.combining(c)).lower())
ez={i:r for i,r in R.items() if r['h']=='www.contratacion.euskadi.eus'};X=defaultdict(list)
for i,r in ez.items(): X[n(r['x'])].append(i)
prim={i for i,r in ez.items() if r['n'].get('DOC_CN') and min(r['n']['DOC_CN'])==T};otros={i for i,r in ez.items() if T in r['n'].get('DOC_CN',())}-prim
w=openpyxl.load_workbook('data/raw/euskadi/contratos_2026.xlsx',read_only=True);s=w.worksheets[0];s.reset_dimensions();it=s.iter_rows(values_only=True);H=next(it)
k=lambda t: next(j for j,h in enumerate(H) if h and h.startswith(t))
cn,co,ce,cp,cs,cm=k('Titulo del Contrato'),k('Entidad que impulsa'),k('Expediente'),k('Fecha de publicac'),k('Estado de la tram'),k('Contrato menor')
ab=set();pub={}
for r in it:
    g=lambda j:str(r[j] or '').strip() if j<len(r) else ''
    if g(cm).lower()=='true': continue
    m=[i for i in X.get(n(g(ce)),[]) if n(g(cn))[:25]==n(R[i]['t'])[:25] or n(g(co))[:12] in n(R[i]['o'])]
    for i in m: pub.setdefault(i,[]).append((g(cp)[:10],g(cs)[:25]))
    if g(cp).startswith('24/11/2026') and g(cs).startswith('Abierto'): ab.update(m)
print('abiertas oficiales emparejadas',len(ab),'| primera fecha en ZIP',len(prim),'| iguales',ab==prim,'| solo oficial',[(i,sorted(R[i]['n'].get('DOC_CN',()))) for i in ab-prim],'| solo ZIP',[(i,pub.get(i)) for i in prim-ab])
print('con varias fechas',len(otros),'| de ellas, abiertas del 24/11 en la fuente oficial',len(ab&otros),'| fechas oficiales:',Counter('24/11' if any(p[0]=='24/11/2026' for p in pub.get(i,[])) else ('otra' if i in pub else 'sin emparejar') for i in otros))
print('\nCANDIDATAS vascas')
for c in json.load(open('data/listado.json'))['candidatas']:
    if c['id'] in ez: print('-',c['expediente'],'|',c['grupo_fecha'],'| oficial:',pub.get(c['id']),'| ZIP',sorted(R[c['id']]['n']['DOC_CN']))
ids={'643:21009412','643:21009502','643:21008432','643:20854376','643:20983028','643:20787996','643:21009630'}
Z={'643':'licitacionesPerfilesContratanteCompleto3_202611.zip','1044':'PlataformasAgregadasSinMenores_202611.zip'}
U={i for i,r in R.items() if T in r['n'].get('DOC_CN',())};nuts={};det={}
A='{http://www.w3.org/2005/Atom}'
for feed,z0 in Z.items():
    z=zipfile.ZipFile('data/raw/placsp/'+z0)
    for f in z.namelist():
        if not f.endswith('.atom'): continue
        for e in etree.fromstring(z.read(f),etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=True)).findall(A+'entry'):
            i=feed+':'+e.findtext(A+'id').rsplit('/',1)[-1]
            if i in U:
                q=[x.text for x in e.iter('{*}CountrySubentityCode') if x.text];
                if q: nuts[i]=q[0][:4]
            if i in ids and e.findtext(A+'updated')==R[i]['u']:
                det[i]=(e.findtext('.//{*}ProcedureCode'),[ (x.findtext('{*}EndDate'),x.findtext('{*}EndTime')) for x in e.iter('{*}TenderSubmissionDeadlinePeriod')])
print('\nCASOS NUEVOS (código de procedimiento, plazo)')
for i in sorted(ids): print('-',i,R[i]['x'],'|',det.get(i),'|',{a:sorted(b)[-4:] for a,b in R[i]['n'].items()},'| versiones',sorted(R[i]['v'])[:4])
N={'ES11':'Galicia','ES12':'Asturias','ES13':'Cantabria','ES21':'Euskadi','ES22':'Navarra','ES23':'La Rioja','ES24':'Aragón','ES30':'Madrid','ES41':'Castilla y León','ES42':'Castilla-La Mancha','ES43':'Extremadura','ES51':'Cataluña','ES52':'C. Valenciana','ES53':'Baleares','ES61':'Andalucía','ES62':'Murcia','ES63':'Ceuta','ES64':'Melilla','ES70':'Canarias'}
by=defaultdict(Counter)
for i in U: by[N.get(nuts.get(i),'Otro/sin NUTS ('+str(nuts.get(i))+')')][i.split(':')[0]]+=1
print('\nLUGAR DE EJECUCIÓN (DOC_CN 24/11): 643 / 1044')
for a,b in sorted(by.items()): print(' ',a,b['643'],'/',b['1044'])
