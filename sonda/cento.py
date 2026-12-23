import re, urllib.request, html
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30); return r.status,r.read().decode('utf-8','replace')
    except Exception as e: return str(e),''
for u in ['https://www.mymovies.it/cinema/ferrara/cento/','https://www.comingsoon.it/cinema/ferrara/cento/']:
    s,t=get(u); print('URL',u,s,len(t))
    open('/tmp/'+('mm' if 'mymovies' in u else 'cs')+'.html','w').write(t)
    for l in sorted(set(re.findall(r'href="([^"]*(?:cinema|programmazione)[^"]*cento[^"]*)"',t,re.I)))[:20]: print('  L',l)
