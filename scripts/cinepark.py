"""Aggiorna docs/uscite/cinepark.json: programmazione del Cinepark di Cento (www.cinepark.it/cento),
film per film con giorni e orari, dalla scheda "Programmazione completa" del sito del cinema.

Uso:  python scripts/cinepark.py [--prova]
"""
import re
import sys

from bs4 import BeautifulSoup

from comune import DOCS, adesso, chiudi, leggi_json, oggi, problema, scarica, scrivi_json

FILE = DOCS / "uscite" / "cinepark.json"
BASE = "https://www.cinepark.it/cento/"
DATA = re.compile(r"(\d{1,2})/(\d{1,2})")
ORA = re.compile(r"^\d{1,2}[:.]\d{2}$")


def anno_per(giorno: int, mese: int) -> str:
    """La pagina non scrive l'anno: si prende quello che rende la data più vicina a oggi."""
    o = oggi()
    a = o.year
    if mese < o.month - 6:
        a += 1
    elif mese > o.month + 6:
        a -= 1
    return f"{a}-{mese:02d}-{giorno:02d}"


def campo(testo: str, nome: str) -> str:
    m = re.search(nome + r":\s*(.+?)(?=\s+(?:Genere|Regia|Cast|Durata|Anno):|$)", testo)
    return m.group(1).strip() if m else ""


def leggi(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    tab = soup.find(id="tab-2")  # "PROGRAMMAZIONE COMPLETA"
    if not tab:
        raise ValueError("scheda 'Programmazione completa' non trovata")
    film = []
    for blocco in tab.select("div.film"):
        a = blocco.select_one(".item__title a")
        if not a:
            continue
        titolo = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        info = blocco.select_one(".item__category")
        testo = re.sub(r"\s+", " ", info.get_text(" ", strip=True)) if info else ""
        prezzo = next((s.get_text(" ", strip=True) for s in blocco.find_all("span") if "€" in s.get_text()), "")
        spettacoli = []
        for wrap in blocco.select(".item__wrap"):
            giorno = None
            for el in wrap.find_all(["span", "li"]):
                t = el.get_text(" ", strip=True)
                if el.name == "span" and "date" in (el.get("class") or []):
                    m = DATA.search(t)
                    giorno = anno_per(int(m.group(1)), int(m.group(2))) if m else None
                elif el.name == "li" and giorno and ORA.match(t):
                    spettacoli.append([giorno, t.replace(".", ":").zfill(5)])
        locandina = ""
        cont = blocco.find_previous("img")
        if cont and "webtic" in (cont.get("src") or ""):
            locandina = cont["src"]
        film.append({
            "t": titolo,
            "u": BASE + a["href"].lstrip("./"),
            "g": campo(testo, "Genere").title(),
            "regia": campo(testo, "Regia"),
            "durata": campo(testo, "Durata"),
            "prezzo": prezzo,
            "img": locandina,
            "s": sorted(set(map(tuple, spettacoli))),
        })
    return film


def main():
    prova = "--prova" in sys.argv
    try:
        vecchi = leggi_json(FILE)
    except Exception:  # noqa: BLE001
        vecchi = {}
    try:
        film = leggi(scarica(BASE, nome_snap="cinepark.html"))
    except Exception as e:  # noqa: BLE001
        problema(f"Cinepark: programmazione non leggibile ({e}); tengo i dati precedenti")
        film = None
    if film is not None and not any(f["s"] for f in film):
        problema("Cinepark: nessun orario trovato: forse il sito è cambiato; tengo i dati precedenti")
        film = None
    if film is None:
        if not vecchi:
            chiudi("cinepark")
            return
        nuovo = dict(vecchi, controllato=adesso())
    else:
        oggi_s = oggi().isoformat()
        for f in film:
            f["s"] = [list(x) for x in f["s"] if x[0] >= oggi_s]
        film = [f for f in film if f["s"]]
        film.sort(key=lambda f: (f["s"][0], f["t"]))
        nuovo = {"cinema": "Cinepark Cento", "indirizzo": "Via Matteo Loves 17, Cento", "telefono": "051 6831584",
                 "fonte": BASE, "biglietti": "https://www.webtic.it/#/shopping?action=loadLocal&localId=5105",
                 "film": film}
        sostanza = lambda d: [(f["t"], f["s"]) for f in d.get("film", [])]  # noqa: E731
        nuovo["aggiornato"] = adesso() if sostanza(nuovo) != sostanza(vecchi) else vecchi.get("aggiornato", adesso())
        nuovo["controllato"] = adesso()
        print(f"Cinepark: {len(film)} film, {sum(len(f['s']) for f in film)} spettacoli")
    if prova:
        print("(prova: file non scritto)")
    else:
        scrivi_json(FILE, nuovo)
    chiudi("cinepark")


if __name__ == "__main__":
    main()
