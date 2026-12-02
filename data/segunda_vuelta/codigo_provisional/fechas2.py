import zipfile,re,json,pickle,sys
from collections import Counter,defaultdict
from lxml import etree
A='{http://www.w3.org/2005/Atom}';D='2026-11-24'
Z={'643':'licitacionesPerfilesContratanteCompleto3_202611.zip','1044':'PlataformasAgregadasSinMenores_202611.zip'}
R={}
for feed,n in Z.items():
    z=zipfile.ZipFile('data/raw/placsp/'+n)
    for f in z.namelist():
        if not f.endswith('.atom'): continue
        for e in etree.fromstring(z.read(f),etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=True)).findall(A+'entry'):
            i=feed+':'+e.findtext(A+'id').rsplit('/',1)[-1];u=e.findtext(A+'updated')
            r=R.setdefault(i,{'v':[],'n':defaultdict(set),'cn_sin_fecha':False})
            r['v'].append((u,e.findtext('.//{*}ContractFolderStatusCode')))
            for v in e.iter('{*}ValidNoticeInfo'):
                t=v.findtext('{*}NoticeTypeCode');ds=[(d.text or '').strip()[:10] for d in v.iter('{*}IssueDate')]
                r['n'][t].update(ds)
                if t=='DOC_CN' and not ds: r['cn_sin_fecha']=True
            if u>=r.get('u',''):
                r['u']=u;p=e.find('.//{*}ContractFolderStatus/{*}ProcurementProject');l=e.find(A+'link')
                r.update(t=e.findtext(A+'title'),x=e.findtext('.//{*}ContractFolderID'),o=e.findtext('.//{*}LocatedContractingParty/{*}Party/{*}PartyName/{*}Name'),
                  h=re.sub(r'https?://([^/]+).*',r'\1',l.get('href')) if l is not None else '?',
                  cpv=sorted({c.text for c in e.iter('{*}ItemClassificationCode')}),pbl=(p.findtext('{*}BudgetAmount/{*}TaxExclusiveAmount') if p is not None else None),
                  txt=' | '.join(filter(None,[e.findtext(A+'title')]+[q.findtext('{*}Name') for q in e.iter('{*}ProcurementProject')]+[q.findtext('{*}Description') for q in e.iter('{*}ProcurementProject')])))
pickle.dump({k:{**v,'n':dict(v['n'])} for k,v in R.items()},open(sys.argv[1],'wb'))
U={i for i,r in R.items() if D in r['n'].get('DOC_CN',())}
print('ids',len(R),'con DOC_CN 24/11',len(U))
g=defaultdict(list)
for i,r in R.items():
    if i in U: continue
    vs=sorted(r['v']);cn=r['n'].get('DOC_CN',set());alln=set().union(*r['n'].values()) if r['n'] else set()
    if r['cn_sin_fecha']: g['DOC_CN sin fecha'].append(i)
    if not cn and any(u[:10]==D and s in('PUB','EV') for u,s in vs): g['sin DOC_CN y versión PUB/EV actualizada el 24/11'].append(i)
    if not cn and D in r['n'].get('DOC_CD',()): g['sin DOC_CN pero pliegos (DOC_CD) del 24/11'].append(i)
    if vs[0][0][:10]==D and vs[0][1]=='PUB' and cn: g['primera versión 24/11 en PUB, DOC_CN con otra fecha'].append(i)
    if D in r['n'].get('DOC_PIN',()) or D in r['n'].get('DOC_PIN_RTL',()): g['anuncio previo (PIN) del 24/11'].append(i)
    if D in r['n'].get('DOC_CD',()) and cn: g['pliegos del 24/11 y DOC_CN de otro día'].append(i)
K=re.compile(r'(?i)\b(web|webs|software|programari|aplicaci|aplikazio|inteligencia artificial|IA\b|plataforma digital|inform[aàá]tic|digital)')
for k,v in g.items():
    print('\n##',k,len(v),dict(Counter(R[i]['h'] for i in v)))
    m=[i for i in v if any(c[:2] in('72','48') for c in R[i]['cpv']) or K.search(R[i]['txt'])]
    print('  con CPV 72/48 o término amplio:',len(m))
    for i in m[:25]:
        r=R[i]
        try: b=float(r['pbl'] or 0)
        except ValueError: b=0
        if b<70000: print('  -',i,'|',r['x'],'|',(r['o'] or '')[:35],'|',r['cpv'][:3],'|',r['pbl'],'|',{t:sorted(x)[-3:] for t,x in r['n'].items()},'|',min(r['v']),'|',(r['t'] or '')[:130])
