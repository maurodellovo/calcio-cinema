import re, urllib.request
from bs4 import BeautifulSoup
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
u='https://www.mymovies.it/cinema/ferrara/cento/20875/'
t=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode('utf-8','replace')
print('LEN',len(t))
soup=BeautifulSoup(t,'html.parser')
for x in soup(['script','style','noscript','svg']): x.decompose()
toks=[s.strip() for s in soup.get_text('\n').split('\n') if s.strip()]
ore=[k for k,s in enumerate(toks) if re.search(r'\b\d{1,2}[:.]\d{2}\b',s) or re.search(r'(lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica)',s,re.I)]
print('ORE',len(ore),ore[:10])
i=max(0,(ore[0] if ore else 300)-40)
for k,s in enumerate(toks[i:i+330]): print('T',i+k,s[:120])
# struttura html attorno al primo orario
m=re.search(r'.{0,1500}\b2[01][:.][0-5]\d\b.{0,800}',t,re.S)
print('HTML',(m.group(0) if m else '')[:2300].replace('\n',' '))
print('LINKS',sorted(set(re.findall(r'href="([^"]*20875[^"]*)"',t)))[:30])
