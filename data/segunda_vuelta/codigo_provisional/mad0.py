import glob
from lxml import etree
A='{http://www.w3.org/2005/Atom}';P=[];seq=[]
for f in sorted(glob.glob('data/raw/madrid/pagina_*.atom')):
    r=etree.parse(f,etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=True)).getroot()
    L={e.get('rel'):e.get('href').rsplit('/',1)[-1] for e in r.findall(A+'link')}
    us=[e.findtext(A+'updated') for e in r.findall(A+'entry')];seq+=us
    P.append((f[-7:-5],len(us),us[0] if us else None,us[-1] if us else None,L.get('next'),L.get('last')))
for p in P[:3]+P[33:39]+P[-3:]: print(p)
print('orden descendente en todo el feed:',all(a>=b for a,b in zip(seq,seq[1:])),'| inversiones',sum(a<b for a,b in zip(seq,seq[1:])),'| entradas antes del 24/11 al final:',sum(u<'2026-11-24' for u in seq),'| primera pos. <24/11:',next((i for i,u in enumerate(seq) if u<'2026-11-24'),None),'| última pos. >=24/11:',max(i for i,u in enumerate(seq) if u>='2026-11-24'))
