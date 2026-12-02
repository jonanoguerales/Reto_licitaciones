import json,pickle,hashlib,sys
from collections import Counter
D='2026-11-24';R=pickle.load(open(sys.argv[1],'rb'));items={};origen={}
def add(i,textos,cpv,org):
    seen=[]
    for t in textos:
        t=' '.join((t or '').split())
        if t and t not in seen: seen.append(t)
    items[i]={'id':i,'textos':seen,'cpv':cpv};origen[i]=org
def aplana(x): return [x] if isinstance(x,str) else [y for z in (x or []) for y in aplana(z)] if isinstance(x,(list,tuple)) else [y for z in x.values() for y in aplana(z)] if isinstance(x,dict) else []
for d in json.load(open('data/descartes_completos.json')):
    add(d['id'],[t for f in d['textos'] for t in aplana([f['titulo'],f['objeto'],f['lotes']])],d['cpv'],'universo')
for c in json.load(open('data/listado.json'))['candidatas']:
    add(c['id'],aplana([c['titulo'],c['objeto'],c['lotes']]),c['cpv'],'universo')
n0=len(items);ex=Counter()
for i,r in R.items():
    if i in items: continue
    n=r['n'];cn=n.get('DOC_CN',set());vs=sorted(r['v']);m=[]
    if r['cn_sin_fecha']: m.append('DOC_CN sin fecha')
    if not cn and any(u[:10]==D and s in('PUB','EV') for u,s in vs): m.append('sin DOC_CN, actualizada el 24/11')
    if D in n.get('DOC_CD',()): m.append('DOC_CD del 24/11')
    if vs[0][0][:10]==D and vs[0][1]=='PUB' and cn and D not in cn: m.append('primera versión del 24/11, DOC_CN de otro día')
    if D in n.get('DOC_PIN',()) or D in n.get('DOC_PIN_RTL',()): m.append('anuncio previo del 24/11')
    if m: add(i,[r['t'],*r['txt'].split(' | ')],r['cpv'],'; '.join(m));ex.update(m)
print('universo',n0,'+ extra',len(items)-n0,dict(ex))
orden=sorted(items,key=lambda i:hashlib.sha1(i.encode()).hexdigest());N=5
for k in range(N):
    p=orden[k::N];s=''.join(f"### {i}\nCPV: {', '.join(items[i]['cpv']) or 'ninguno'}\n"+''.join('- '+t+'\n' for t in items[i]['textos'])+'\n' for i in p)
    open(f'data/segunda_vuelta/lotes/lote{k+1}.md','w').write(s)
    json.dump(p,open(f'data/segunda_vuelta/lotes/lote{k+1}_ids.json','w'))
    print('lote',k+1,len(p),'licitaciones',len(s),'caracteres')
json.dump({i:o for i,o in origen.items() if o!='universo'},open('data/segunda_vuelta/casos_fecha.json','w'),ensure_ascii=False,indent=1)
