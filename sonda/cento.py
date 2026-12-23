import re, urllib.request
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode('utf-8','replace')
    except Exception as e: return 'ERR '+str(e)
t=get('https://www.mymovies.it/cinema/ferrara/cento/20875/')
for pat in [r'href="([^"]*(?:rss|xml|feed)[^"]*)"', r'href="([^"]*)"[^>]*>\s*Sito', r'href="([^"]*(?:data=|giorno|\?d=)[^"]*)"', r'(data-[a-z]+="[^"]*20[0-9]{2}-[0-9]{2}-[0-9]{2}[^"]*")']:
    print('PAT',pat, sorted(set(re.findall(pat,t,re.I)))[:15])
# contesto attorno a "OGGI AL CINEMA"
i=t.find('OGGI AL CINEMA'); print('CTX',re.sub(r'\s+',' ',t[i-300:i+1500]))
