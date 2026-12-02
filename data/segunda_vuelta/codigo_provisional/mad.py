import pickle,sys,re,glob,json,unicodedata
from collections import Counter,defaultdict
from lxml import etree
A='{http://www.w3.org/2005/Atom}';T='2026-11-24'
def n(s): return re.sub(r'[^a-z0-9]','',''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if not unicodedata.combining(c)).lower())
M={};tot=0;upd=set()
for f in sorted(glob.glob('data/raw/madrid/pagina_*.atom')):
    r=etree.parse(f,etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=True)).getroot();upd.add(r.findtext(A+'updated'))
    for e in r.findall(A+'entry'):
        tot+=1;i=e.findtext(A+'id');u=e.findtext(A+'updated') or ''
        nt=defaultdict(set)
        for v in e.iter('{*}ValidNoticeInfo'):
            for d in v.iter('{*}IssueDate'): nt[(v.findtext('{*}NoticeTypeCode') or '').strip()].add((d.text or '').strip()[:10])
        l=e.find(A+'link')
        x=dict(u=u,exp=(e.findtext('.//{*}ContractFolderID') or '').strip(),est=(e.findtext('.//{*}ContractFolderStatusCode') or '').strip(),n=dict(nt),t=e.findtext(A+'title'),url=l.get('href') if l is not None else '',
          org=' '.join((e.findtext('.//{*}LocatedContractingParty/{*}Party/{*}PartyName/{*}Name') or '').split()),cpv=sorted({c.text.strip() for c in e.iter('{*}ItemClassificationCode') if c.text}),pbl=e.findtext('.//{*}ProcurementProject/{*}BudgetAmount/{*}TaxExclusiveAmount'),
          plazo=[(p.findtext('{*}EndDate'),p.findtext('{*}EndTime')) for p in e.iter('{*}TenderSubmissionDeadlinePeriod')],docs=[d.tag.split('}')[1] for d in e.iter('{*}LegalDocumentReference','{*}TechnicalDocumentReference')])
        if i not in M or u>M[i]['u']: M[i]=x
print('feed updated',upd,'| entradas',tot,'ids',len(M),'| estados',Counter(x['est'] for x in M.values()))
print('tipos de aviso',Counter(k for x in M.values() for k in x['n']),'| rango updated',min(x['u'] for x in M.values()),max(x['u'] for x in M.values()))
mn={i:x for i,x in M.items() if T in x['n'].get('DOC_CN',())}
print('Madrid oficial DOC_CN 24/11:',len(mn))
R=pickle.load(open(sys.argv[1],'rb'));Z={i:r for i,r in R.items() if r['h']=='contratos-publicos.comunidad.madrid'};zn={i for i,r in Z.items() if T in r['n'].get('DOC_CN',())}
X=defaultdict(list)
for i,r in Z.items(): X[n(r['x'])].append(i)
print('ZIP total Madrid',len(Z),'DOC_CN 24/11',len(zn))
em=set()
for i,x in mn.items():
    m=X.get(n(x['exp']),[]);em.update(m)
    print('-',x['exp'],'|',(x['org'] or '')[:40],'|',x['pbl'],x['cpv'][:2],x['est'],{k:sorted(v)[-3:] for k,v in x['n'].items()},'|',' '.join((x['t'] or '').split())[:110],'| ZIP',[(j,sorted(Z[j]['n'].get('DOC_CN',()))) for j in m])
print('solo en ZIP (DOC_CN 24/11):',[(i,Z[i]['x'],sorted(Z[i]['n']['DOC_CN']),Z[i]['t'][:80]) for i in zn-em])
print('\nactualizadas el 24/11 sin DOC_CN de ese día:',Counter((x['est'],tuple(sorted(x['n']))) for i,x in M.items() if x['u'][:10]==T and i not in mn).most_common(8))
print('PUB con updated 24-28/11:',len([1 for x in M.values() if x['est']=='PUB' and x['u'][:10]>=T]))
