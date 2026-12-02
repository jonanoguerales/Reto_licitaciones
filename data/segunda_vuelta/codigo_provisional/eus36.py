import pickle,sys,json,zipfile
from lxml import etree
A='{http://www.w3.org/2005/Atom}';T='2026-11-24'
R=pickle.load(open(sys.argv[1],'rb'))
P={i for i,r in R.items() if r['h']=='www.contratacion.euskadi.eus' and r['n'].get('DOC_CN') and min(r['n']['DOC_CN'])==T}
def b(i):
    try: return float(R[i]['pbl'])
    except (TypeError,ValueError): return None
Q={i for i in P if not b(i) or b(i)<70000};L={}
z=zipfile.ZipFile('data/raw/placsp/PlataformasAgregadasSinMenores_202611.zip')
for f in z.namelist():
    if not f.endswith('.atom'): continue
    for e in etree.fromstring(z.read(f),etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=True)).findall(A+'entry'):
        i='1044:'+e.findtext(A+'id').rsplit('/',1)[-1]
        if i in Q: L[i]=e.find(A+'link').get('href')
print('abiertas 24/11:',len(P),'| <70.000 o sin importe:',len(Q),'| con enlace',len(L))
json.dump(L,open(sys.argv[2],'w'),indent=1)
