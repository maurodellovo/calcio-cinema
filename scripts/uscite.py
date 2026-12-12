"""Aggiorna docs/uscite/data.json: uscite al cinema e in DVD/Blu-ray secondo MYmovies,
per il mese precedente, quello in corso e il successivo.

Uso:  python scripts/uscite.py [--prova]
"""
import re
import sys
import time

from bs4 import BeautifulSoup

from comune import DOCS, adesso, chiudi, leggi_json, oggi, problema, scarica, scrivi_json

FILE = DOCS / "uscite" / "data.json"
BASE = "https://www.mymovies.it"
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
GENERI = {"Animazione", "Avventura", "Azione", "Biografico", "Comico", "Commedia", "Concerto", "Documentario",
          "Drammatico", "Erotico", "Family", "Fantascienza", "Fantastico", "Fantasy", "Giallo", "Guerra",
          "Horror", "Musical", "Musicale", "Noir", "Poliziesco", "Romantico", "Sentimentale", "Sport",
          "Storico", "Thriller", "Western", "Grottesco", "Spionaggio", "Catastrofico", "Cortometraggio",
          "Serie TV", "Evento", "Teatro", "Opera", "Sportivo"}
LINK = re.compile(r"^(?:https?://www\.mymovies\.it)?/film/(\d{4})/([a-z0-9-]+)/?$")
DATA = re.compile(r"(\d{1,2})\s+(" + "|".join(MESI) + r")\s+(\d{4})", re.I)


def finestra() -> list[tuple[str, int, int]]:
    o = oggi()
    out = []
    for d in (-1, 0, 1):
        m = o.month + d
        y = o.year + (m - 1) // 12
        m = (m - 1) % 12 + 1
        out.append((MESI[m - 1], y, m))
    return out


def dichiarati(testo: str) -> int | None:
    m = re.search(r"(?:Elenco|Calendario) dei\s+(\d+)\s+film", testo)
    return int(m.group(1)) if m else None


def schede(html: str, cinema: bool) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out, visti = [], set()
    for a in soup.find_all("a", href=True):
        m = LINK.match(a["href"].split("?")[0])
        titolo = a.get_text(" ", strip=True)
        if not m or not titolo or len(titolo) < 2 or titolo.lower() in ("trailer", "recensione", "scheda"):
            continue
        url = f"{BASE}/film/{m.group(1)}/{m.group(2)}/"
        if url in visti:
            continue
        attr = (a.get("title") or "").strip()
        if attr and attr.lower() == titolo.lower():
            titolo = attr  # il testo visibile è in maiuscolo, l'attributo ha le maiuscole giuste
        elif titolo.isupper():
            alt = next((i.get("alt") for x in a.find_parent().find_all("a", href=True) if x["href"].split("?")[0].rstrip("/").endswith(m.group(2))
                        for i in x.find_all("img") if (i.get("alt") or "").lower() == titolo.lower()), None) if a.find_parent() else None
            titolo = alt or titolo
        # risale fino al blocco della scheda: deve contenere "Durata"/"Uscita" e un solo film
        blocco, testo, ok = a, "", False
        for _ in range(6):
            blocco = blocco.parent
            if blocco is None:
                break
            film = {LINK.match(x["href"].split("?")[0]).group(0) for x in blocco.find_all("a", href=True)
                    if LINK.match(x["href"].split("?")[0])}
            if len({re.sub(r"^https?://www\.mymovies\.it", "", f).rstrip("/") for f in film}) > 1:
                break  # siamo usciti dalla scheda
            testo = re.sub(r"\s+([,.])", r"\1", blocco.get_text(" ", strip=True))
            if re.search(r"\b[Dd]urata\b|\bUscita\b", testo):
                ok = True
                break
        if not ok:
            continue  # link di menu o barra laterale
        visti.add(url)
        f = {"t": re.sub(r"\s+", " ", titolo).strip(), "u": url, "y": int(m.group(1)), "g": "", "c": ""}
        # "...sinossi. Azione, Drammatico - USA, Francia 2026. Durata 160 Minuti."
        frasi = [x.strip() for x in re.split(r"\.\s", testo + " ")]
        candidata = next((x for x in reversed(frasi) if re.search(r"\b\d{4}$", x)
                          and any(re.search(rf"\b{re.escape(g)}\b", x) for g in GENERI)), None)
        if candidata:
            my = re.search(r"^(.*?)[ ,]*(\d{4})$", candidata)
            if my:
                f["y"] = int(my.group(2))
                resto = my.group(1).strip(" ,-")
                tl = f["t"].lower()
                i = resto.lower().rfind(tl)
                if i >= 0:  # toglie il titolo se è attaccato ai generi
                    resto = resto[i + len(tl):].strip(" ,-")
                sx, _, dx = resto.rpartition(" - ")
                if sx and all(x.strip() in GENERI for x in sx.split(",") if x.strip()):
                    f["g"] = ", ".join(x.strip() for x in sx.split(",") if x.strip())
                    f["c"] = ", ".join(x.strip() for x in dx.split(",") if x.strip())
                else:
                    parti = [x.strip() for x in resto.split(",") if x.strip()]
                    idx = [i for i, x in enumerate(parti) if x in GENERI]
                    if idx:
                        f["g"] = ", ".join(parti[i] for i in idx)
                        f["c"] = ", ".join(parti[idx[-1] + 1:])
        if cinema:
            md = re.search(r"Uscita[^0-9]{0,30}" + DATA.pattern, testo, re.I)
            if md:
                f["d"] = f"{md.group(3)}-{MESI.index(md.group(2).lower()) + 1:02d}-{int(md.group(1)):02d}"
        out.append(f)
    return out


def leggi_mese(tipo: str, mese: str, anno: int) -> tuple[list[dict], int | None, bool]:
    url = f"{BASE}/dvd/{mese}/{anno}/" if tipo == "dvd" else f"{BASE}/film/uscita/{mese}/{anno}/"
    tutte, dich = [], None
    for p in range(1, 8):
        try:
            html = scarica(url + (f"?p={p}" if p > 1 else ""), nome_snap=f"{tipo}_{mese}_{anno}_p{p}.html")
        except Exception as e:  # noqa: BLE001
            if not tutte:
                raise
            print(f"  {tipo} {mese} {anno}: pagina {p} non scaricata ({e}), tengo le precedenti")
            break
        if dich is None:
            dich = dichiarati(BeautifulSoup(html, "html.parser").get_text(" "))
        nuove = [s for s in schede(html, tipo == "cinema") if s["u"] not in {x["u"] for x in tutte}]
        tutte += nuove
        time.sleep(6)
        if not nuove or (dich is not None and len(tutte) >= dich) or f"?p={p + 1}" not in html:
            break
    completo = dich is None or len(tutte) >= dich
    return tutte, dich, completo


def main():
    prova = "--prova" in sys.argv
    vecchi = leggi_json(FILE)
    mesi = [{"id": f"{m}-{y}", "nome": f"{m.capitalize()} {y}", "url": f"{BASE}/dvd/{m}/{y}/"} for m, y, _ in finestra()]
    nuovo = {"aggiornato": oggi().isoformat(), "controllato": adesso(), "mesi": mesi, "films": [], "cinema": [], "dichiaratiCinema": {}}
    for m, y, num in finestra():
        mid = f"{m}-{y}"
        for tipo, chiave in (("dvd", "films"), ("cinema", "cinema")):
            try:
                lista, dich, completo = leggi_mese(tipo, m, y)
            except Exception as e:  # noqa: BLE001
                problema(f"{tipo} {mid}: pagina non leggibile ({e}); tengo i dati precedenti")
                lista, dich, completo = [], None, False
            for f in lista:
                f["m"] = mid
                if tipo == "cinema" and not f.get("d", "").startswith(f"{y}-{num:02d}"):
                    f.pop("d", None)
            if not completo:  # tiene anche quelli già noti per non perdere titoli
                noti = {f["u"] for f in lista}
                lista += [f for f in vecchi.get(chiave, []) if f.get("m") == mid and f["u"] not in noti]
            if dich is not None and len(lista) < dich:
                print(f"  {tipo} {mid}: {len(lista)} su {dich} dichiarati")
            if dich and dich > 0 and not lista:
                problema(f"{tipo} {mid}: MYmovies dichiara {dich} film ma non ne ho letto nessuno: forse il sito è cambiato.")
            if tipo == "cinema" and dich is not None:
                nuovo["dichiaratiCinema"][mid] = dich
            nuovo[chiave] += lista
            print(f"{tipo} {mid}: {len(lista)} titoli")
    nuovo["cinema"].sort(key=lambda f: (f.get("d", "9999"), f["t"]))
    if prova:
        print("(prova: file non scritto)")
    else:
        scrivi_json(FILE, nuovo)
    chiudi("uscite")


if __name__ == "__main__":
    main()
