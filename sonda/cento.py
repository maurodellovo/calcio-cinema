import re, urllib.request
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30); return r.geturl(), r.read().decode('utf-8','replace')
    except Exception as e: return 'ERR '+str(e),''
for u in ['https://www.apollocinepark.it/','http://www.apollocinepark.it/']:
    fin,t=get(u); print('URL',u,'->',fin,len(t))
    if t:
        links=sorted(set(re.findall(r'href="([^"#]+)"',t)))
        for l in links:
            if re.search(r'cento|program|orari|film|settiman|cinema',l,re.I): print('  L',l)
        print('  SCRIPTS',sorted(set(re.findall(r'src="([^"]+\.js[^"]*)"',t)))[:10])
        print('  API',sorted(set(re.findall(r'["\'](https?://[^"\']*(?:api|json|webtic|vivaticket|18tickets|boxol|ticket)[^"\']*)',t,re.I)))[:10])
        break
