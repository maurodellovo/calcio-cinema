import urllib.request, os
UA={'User-Agent':'Mozilla/5.0 (compatible; app-personale)'}
os.makedirs('raccolta-pdf',exist_ok=True)
cand={
 '2026':['https://www.geovest.it/wp-content/uploads/2025/12/A4_Finale_2026-ZONA4.pdf','https://www.geovest.it/wp-content/uploads/2025/12/A4_Finale_2026-ZONA-4.pdf'],
 '2027':['https://www.geovest.it/wp-content/uploads/2026/12/A4_Finale_2027-ZONA4.pdf','https://www.geovest.it/wp-content/uploads/2026/11/A4_Finale_2027-ZONA4.pdf','https://www.geovest.it/wp-content/uploads/2026/12/FINALE-EMILIA-ZONA-4-MASSA-FINALESE.pdf'],
}
for anno,urls in cand.items():
    for u in urls:
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read()
            if b[:4]==b'%PDF': open(f'raccolta-pdf/zona4_{anno}.pdf','wb').write(b); print('OK',anno,u,len(b)); break
        except Exception as e: print('NO',u,e)
# pagina della via
for u in ['https://www.geovest.it/finale-emilia-cittadini/']:
    try:
        t=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode('utf-8','replace')
        import re
        for l in sorted(set(re.findall(r'href="([^"]+\.pdf)"',t))): print('PDF',l)
        for l in sorted(set(re.findall(r'href="([^"]*vie_finale_emilia[^"]*modena[^"]*)"',t,re.I))): print('VIA',l)
    except Exception as e: print('NO',u,e)
