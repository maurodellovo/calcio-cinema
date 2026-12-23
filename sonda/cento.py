import re, urllib.request
from bs4 import BeautifulSoup
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
u='https://www.mymovies.it/cinema/ferrara/cento/20875/'
t=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode('utf-8','replace')
print('LEN',len(t))
soup=BeautifulSoup(t,'html.parser')
for x in soup(['script','style','noscript','svg']): x.decompose()
toks=[s.strip() for s in soup.get_text('\n').split('\n') if s.strip()]
i=next((k for k,s in enumerate(toks) if 'Cinepark' in s),0)
for k,s in enumerate(toks[i:i+260]): print('T',i+k,s[:110])
print('LINKS',sorted(set(re.findall(r'href="([^"]*20875[^"]*)"',t)))[:30])
