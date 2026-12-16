"""Manda una notifica Web Push all'app Juniores.

Chiave per firmare: dal segreto PUSH ({"sub":..., "d":..., "pub":...}, creato dall'app la prima volta).
Destinatari: l'iscrizione nel segreto PUSH più quelle in docs/juniores/iscrizioni.json.
Modi: PROVA=true (prova), CONFERMA=<endpoint> (conferma a un telefono appena iscritto),
altrimenti i tipi di novità elencati in snapshot/notifiche.txt (scritti da juniores.py e provvisori.py)."""
import json, os, sys
from pathlib import Path
from pywebpush import webpush, WebPushException

ROOT = Path(__file__).resolve().parent.parent
ISCRIZIONI = ROOT / "docs" / "juniores" / "iscrizioni.json"
NOVITA = ROOT / "snapshot" / "notifiche.txt"

def main():
    segreto = os.environ.get("PUSH", "").strip()
    if not segreto:
        print("Segreto PUSH non impostato: nessuna notifica"); return
    voci = json.loads(segreto)
    voci = voci if isinstance(voci, list) else [voci]
    chiave = voci[0]["d"]
    destinatari = {v["sub"]["endpoint"]: v["sub"] for v in voci if v.get("sub")}
    if ISCRIZIONI.exists():
        for x in json.loads(ISCRIZIONI.read_text(encoding="utf-8")):
            destinatari[x["endpoint"]] = {"endpoint": x["endpoint"], "keys": x["keys"]}

    url = "./"
    if os.environ.get("CONFERMA"):
        e = os.environ["CONFERMA"]
        destinatari = {e: destinatari[e]} if e in destinatari else {}
        righe = ["Notifiche attive su questo telefono ✅"]
    elif os.environ.get("PROVA") == "true":
        righe = ["Le notifiche funzionano ✅"]
    else:
        righe = [r for r in NOVITA.read_text(encoding="utf-8").splitlines() if r.strip()] if NOVITA.exists() else []
        if not righe:
            print("Nessuna novità da notificare"); return
        url = "./#sanzioni" if all("sanzioni" in r for r in righe) else "./#partite"

    dati = json.dumps({"title": "Juniores", "body": "\n".join(righe), "url": url}, ensure_ascii=False)
    inviate = 0
    for sub in destinatari.values():
        try:
            webpush(subscription_info=sub, data=dati, vapid_private_key=chiave,
                    vapid_claims={"sub": "mailto:noreply@github.com"}, ttl=86400)
            inviate += 1
        except WebPushException as e:
            print(f"Invio non riuscito ({getattr(e.response, 'status_code', None)}): se è 404 o 410 quel telefono va registrato di nuovo")
    print(f"Notifica inviata a {inviate} di {len(destinatari)} dispositivi: {' / '.join(righe)}")
    if destinatari and not inviate:
        sys.exit(1)

if __name__ == "__main__":
    main()
