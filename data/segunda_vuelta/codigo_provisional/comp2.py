import json,pickle,sys
from collections import Counter
R=pickle.load(open(sys.argv[1],'rb'));new={}
for k in range(1,6):
    d=json.load(open(f'data/segunda_vuelta/decisiones/lote{k}.json'));ids=json.load(open(f'data/segunda_vuelta/lotes/lote{k}_ids.json'))
    assert set(d)==set(ids) and not set(d)&set(new),k
    assert all(v['relevancia'] in('clara','dudosa','no') and (v['relevancia']=='no' or v.get('motivo')) for v in d.values()),k
    new.update(d)
print('total',len(new),Counter(v['relevancia'] for v in new.values()))
L={c['id']:c for c in json.load(open('data/listado.json'))['candidatas']};C={d['id']:d for d in json.load(open('data/descartes_completos.json'))};V=json.load(open('data/revision_materia.json'));F=json.load(open('data/segunda_vuelta/casos_fecha.json'))
def old(i): return V[i]['relevancia'] if i in V else ('no' if i in C else 'fuera')
def pbl(i):
    if i in L: return L[i]['pbl_sin_iva']
    if i in C: return C[i]['pbl_sin_iva']
    try: return float(R[i]['pbl'])
    except (TypeError,ValueError): return None
def tit(i): return (L[i]['titulo'] if i in L else C[i]['textos'][0]['titulo'] if i in C else R[i]['t'])
def meta(i): return (L[i]['expediente'],L[i]['organo']) if i in L else (C[i]['expediente'],C[i]['organo']) if i in C else (R[i]['x'],R[i]['o'])
print('cruce antes->ahora',dict(Counter((old(i),v['relevancia']) for i,v in new.items())))
def show(t,ids):
    print('\n##',t,len(ids))
    for i in ids: print('-',i,'|',meta(i)[0],'|',(meta(i)[1] or '')[:40],'|',pbl(i),'|',old(i),'->',new[i]['relevancia'],'|',F.get(i,''),'|',' '.join((tit(i) or '').split())[:170],'|',new[i].get('motivo','')[:130])
rel=[i for i,v in new.items() if v['relevancia']!='no'];bajo=lambda i: not pbl(i) or pbl(i)<70000
show('NUEVAS relevantes <70k o sin PBL (no eran candidatas)',[i for i in rel if bajo(i) and i not in L])
show('candidatas que ahora son "no"',[i for i in L if new[i]['relevancia']=='no'])
show('candidatas que cambian clara/dudosa',[i for i in L if new[i]['relevancia']!='no' and new[i]['relevancia']!=old(i)])
print('\nnuevas relevantes >=70k:',len([i for i in rel if not bajo(i) and old(i) in('no','fuera')]))
json.dump(new,open('data/segunda_vuelta/decisiones_unidas.json','w'),ensure_ascii=False,indent=1)
print('\n## textos cortados');
for i in('1044:20147329','1044:20693376','1044:20997646'):
    print(i,'| fin del texto oficial:',repr(R[i]['txt'][-160:]))
