import re, urllib.request, html
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
t=urllib.request.urlopen(urllib.request.Request('https://www.mymovies.it/cinema/xml/rss/?id=ferrara',headers=UA),timeout=30).read().decode('utf-8','replace')
print('LEN',len(t))
items=re.findall(r'<item>(.*?)</item>',t,re.S); print('ITEMS',len(items))
cp=[x for x in items if 'Cinepark' in x or 'cinepark' in x.lower()]
print('CINEPARK',len(cp))
for x in (cp or items)[:3]: print('ITEM',re.sub(r'\s+',' ',html.unescape(x))[:1800])
