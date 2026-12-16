"""Aggiunge i risultati provvisori del weekend da emiliaromagnasport.com.

Regole:
  - una partita con risultato ufficiale (campo "r" senza "p") non viene mai toccata
  - una partita senza risultato, o con risultato provvisorio, prende il punteggio del sito e "p": true
  - non vengono aggiunte partite nuove (il calendario arriva dai comunicati)

Uso:  python scripts/provvisori.py [--prova]
"""
import re
import sys

from bs4 import BeautifulSoup

from comune import DOCS, adesso, chiudi, leggi_json, notifica, oggi, problema, salva_notifiche, scarica, scrivi_json
from juniores import sigla

FILE = DOCS / "juniores" / "data.json"
PUNTEGGIO = re.compile(r"^(\d{1,2})\s*[-–]\s*(\d{1,2})$")
STATO = re.compile(r"^(sosp|rinv|n\.d|annull)", re.I)


def righe_testo(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    righe = []
    for r in soup.get_text("\n").splitlines():
        for pezzo in re.split(r"\s+·\s+", r):  # alcune pagine separano con ' · '
            pezzo = pezzo.strip()
            if pezzo:
                righe.append(pezzo)
    return righe


def leggi(html: str) -> list[dict]:
    L = righe_testo(html)
    out, visti = [], set()
    for i, r in enumerate(L):
        m = PUNTEGGIO.match(r)
        stato = bool(STATO.match(r))
        if not (m or stato):
            continue
        # casi: [casa, ospite, punteggio] oppure [casa, punteggio, ospite]
        for h_txt, a_txt in ((L[i - 2] if i >= 2 else "", L[i - 1] if i >= 1 else ""),
                             (L[i - 1] if i >= 1 else "", L[i + 1] if i + 1 < len(L) else "")):
            if len(h_txt) > 40 or len(a_txt) > 40:
                continue
            h, a = sigla(h_txt), sigla(a_txt)
            if h and a and h != a and (h, a) not in visti:
                visti.add((h, a))
                out.append({"h": h, "a": a, "r": [int(m.group(1)), int(m.group(2))] if m else None,
                            "stato": None if m else r})
                break
    return out


def applica(dati: dict, trovati: list[dict]) -> list[str]:
    log = []
    for x in trovati:
        p = next((q for q in dati["partite"] if q["h"] == x["h"] and q["a"] == x["a"]), None)
        if p is None:
            continue
        if "r" in p and not p.get("p"):
            continue  # già ufficiale
        if x["r"] is None:
            if p.get("d", "") > oggi().isoformat():
                continue  # gara già riprogrammata dal comunicato: la nota ufficiale resta
            parola = {"sosp": "Sospesa", "rinv": "Rinviata", "annull": "Annullata"}.get(x["stato"][:4].lower().rstrip("."), x["stato"].capitalize())
            nota = f"{parola} (fonte non ufficiale) – in attesa del comunicato"
            if p.get("n") != nota:
                p["n"] = nota
                notifica(f"Aggiornamento risultati giornata {p['g']}")
                log.append(f"{x['h']}-{x['a']}: {x['stato']}")
            continue
        if p.get("r") != x["r"] or not p.get("p"):
            if p.get("r") != x["r"]:
                notifica(f"Aggiornamento risultati giornata {p['g']}")
            p["r"], p["p"] = x["r"], True
            p.pop("o", None)
            log.append(f"provvisorio {x['h']}-{x['a']} {x['r'][0]}-{x['r'][1]}")
    return log


def main():
    prova = "--prova" in sys.argv
    dati = leggi_json(FILE)
    url = dati.get("fonteProvv")
    if not url:
        problema("Manca 'fonteProvv' in data.json")
        return chiudi("provvisori")
    try:
        html = scarica(url, nome_snap="provvisori.html")
    except Exception as e:  # noqa: BLE001
        problema(f"Pagina dei risultati provvisori non raggiungibile: {e}")
        return chiudi("provvisori")
    trovati = leggi(html)
    print(f"Partite lette sul sito: {len(trovati)}")
    if not trovati:
        problema("Sulla pagina dei provvisori non ho riconosciuto nessuna partita: forse il sito è cambiato. Vedi snapshot/provvisori.html")
    log = applica(dati, trovati)
    print("\n".join(log) or "Nessun risultato nuovo.")
    if not prova:
        dati["controlloProvv"] = adesso()
        if log:
            dati["aggiornatoProvv"] = oggi().isoformat()
        scrivi_json(FILE, dati)
        salva_notifiche()
    # file letto dal workflow per la notifica sulla Reno Centese
    mia = dati.get("mia", "REN")
    nuovi_mia = [l for l in log if mia in l]
    if nuovi_mia:
        (DOCS.parent / "snapshot").mkdir(exist_ok=True)
        (DOCS.parent / "snapshot" / "novita_reno.txt").write_text("\n".join(nuovi_mia), encoding="utf-8")
    chiudi("provvisori")


if __name__ == "__main__":
    main()
