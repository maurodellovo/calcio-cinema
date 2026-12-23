import re, urllib.request
from bs4 import BeautifulSoup
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
t=urllib.request.urlopen(urllib.request.Request('https://www.cinepark.it/cento/',headers=UA),timeout=30).read().decode('utf-8','replace')
i=t.find('PROGRAMMAZIONE COMPLETA'); print('H1',re.sub(r'\s+',' ',t[i-200:i+2500]))
j=t.find('M 23/12'); print('H2',re.sub(r'\s+',' ',t[j-2500:j+900]))
# contenitori per giorno
for m in re.finditer(r'id="([^"]*(?:2412|24-12|giorno|day|tab)[^"]*)"',t): print('ID',m.group(1))
print('DIVS',sorted(set(re.findall(r'class="([^"]*(?:tab-pane|giorno|day)[^"]*)"',t)))[:20])
soup=BeautifulSoup(t,'html.parser')
for x in soup(['script','style']): x.decompose()
toks=[s.strip() for s in soup.get_text('\n').split('\n') if s.strip()]
print('NTOK',len(toks))
for k,s in enumerate(toks):
    if re.fullmatch(r'(lun|mar|mer|gio|ven|sab|dom|L|M|G|V|S|D) \d{2}/\d{2}',s) or 'Oggi in sala' in s or 'PROGRAMMAZIONE' in s: print('  D',k,s)
