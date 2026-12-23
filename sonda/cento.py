import re, urllib.request
from bs4 import BeautifulSoup
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30); return r.geturl(), r.read().decode('utf-8','replace')
    except Exception as e: return 'ERR '+str(e),''
fin,t=get('http://www.cinepark.it/cento'); print('URL ->',fin,len(t))
links=sorted(set(re.findall(r'href="([^"#]+)"',t)))
for l in links: print('  L',l[:160])
print('  API',sorted(set(re.findall(r'["\'](https?://[^"\']*(?:api|json|webtic|ticket)[^"\']*)',t,re.I)))[:15])
soup=BeautifulSoup(t,'html.parser')
for x in soup(['script','style']): x.decompose()
toks=[s.strip() for s in soup.get_text('\n').split('\n') if s.strip()]
for k,s in enumerate(toks[:200]): print('  T',k,s[:120])
