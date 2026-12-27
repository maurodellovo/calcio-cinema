"""Calendari della raccolta differenziata Geovest - Finale Emilia, ZONA 4 (Massa Finalese, via per Modena 224).

Scarica il PDF ufficiale dell'anno in corso e del successivo (se già pubblicato), legge la griglia
giorno per giorno (già comprensiva di giorni spostati e sospesi) e scrive in docs/raccolta/:
  - un calendario .ics per ogni tipo di raccolta (così in Google Calendar ognuno ha il suo colore),
    con l'evento la sera prima alle 18:10 e un avviso 10 minuti prima;
  - date.json con tutte le date lette (gli anni già letti restano anche se il PDF sparisce).

Uso:  python scripts/raccolta.py [--pdf FILE ANNO]   (--pdf per provare su un file locale)
"""
import datetime as dt
import io
import json
import re
import sys
from pathlib import Path

import pdfplumber
import requests

from comune import DOCS, UA, chiudi, oggi, problema

OUT = DOCS / "raccolta"
DATE = OUT / "date.json"
ZONA = 4
TIPI = {  # codice nel PDF -> file, nome, emoji, colore suggerito
    "C": ("carta", "Carta", "📦", "#1E63B5"),
    "P": ("plastica", "Plastica", "🟡", "#F2B705"),
    "I": ("indifferenziato", "Indifferenziato", "⚫", "#616161"),
    "VL": ("verde", "Verde leggero", "🌿", "#2E7D32"),
    "V": ("vetro", "Vetro e lattine", "🍾", "#00897B"),
}
GS = ["LU", "MA", "ME", "GI", "VE", "SA", "DO"]
CELLA = re.compile(r"(\d{1,2})\s*(LU|MA|ME|GI|VE|SA|DO)\b((?:\s+(?:VL|C|P|I|V)\b)*)")


def url_candidati(anno: int) -> list[str]:
    base = "https://www.geovest.it/wp-content/uploads"
    nomi = [f"A4_Finale_{anno}-ZONA{ZONA}.pdf", f"FINALE-EMILIA-ZONA-{ZONA}-MASSA-FINALESE.pdf"]
    mesi = [(anno - 1, 12), (anno - 1, 11), (anno, 1)]
    return [f"{base}/{a}/{m:02d}/{n}" for a, m in mesi for n in nomi]


def _valido(dati: bytes, anno: int) -> bool:
    """Controllo veloce che il PDF sia della zona giusta e dell'anno giusto."""
    try:
        if dati[:4] != b"%PDF":
            return False
        with pdfplumber.open(io.BytesIO(dati)) as pdf:
            testo = "\n".join((pg.extract_text() or "") for pg in pdf.pages[:2])
        t = testo.upper().replace("ZONA  ", "ZONA ")
        return f"ZONA {ZONA}" in t and str(anno) in testo[:300]
    except Exception:  # noqa: BLE001
        return False


def scopri_url(anno: int) -> list[str]:
    """Cerca il link al PDF del calendario sulle pagine di Geovest (il nome del file cambia ogni anno)."""
    pagine = [
        "https://www.geovest.it/finale-emilia-cittadini/",
        "https://www.geovest.it/finale-emilia/",
        f"https://www.geovest.it/?s=finale+{anno}",
    ]
    trovati: list[str] = []
    for pag in pagine:
        try:
            r = requests.get(pag, headers=UA, timeout=(5, 15))
            if not r.ok:
                continue
            for href in re.findall(r'href="([^"]+?\.pdf)"', r.text, re.I):
                u = href if href.startswith("http") else "https://www.geovest.it" + (href if href.startswith("/") else "/" + href)
                low = u.lower()
                if "finale" in low and str(anno) in low and "z.i" not in low and "_zi" not in low \
                        and "lingua" not in low and "lingue" not in low and u not in trovati:
                    trovati.append(u)
        except Exception as e:  # noqa: BLE001
            print(f"  indice {pag}: {e.__class__.__name__}")
    # prima quelli che citano la zona 4 / Massa nel nome
    trovati.sort(key=lambda u: 0 if re.search(r"zona[ _-]?4|zona4|massa", u.lower()) else 1)
    if trovati:
        print(f"  dal sito ({anno}): " + ", ".join(trovati))
    return trovati


def scarica_pdf(anno: int) -> bytes | None:
    import time
    for u in url_candidati(anno):
        t0 = time.time()
        try:
            # HEAD prima: le pagine "non trovato" del sito sono lente da scaricare
            h = requests.head(u, headers=UA, timeout=(5, 10), allow_redirects=True)
            print(f"  {h.status_code} in {time.time() - t0:.1f}s {u}")
            if h.status_code != 200:
                continue
            r = requests.get(u, headers=UA, timeout=(5, 30))
            if r.status_code == 200 and r.content[:4] == b"%PDF":
                print(f"{anno}: PDF {u}")
                return r.content
        except Exception as e:  # noqa: BLE001
            print(f"  errore in {time.time() - t0:.1f}s {u}: {e.__class__.__name__}")
    # nomi-file standard non trovati: cerco il link sulle pagine del sito
    for u in scopri_url(anno):
        try:
            r = requests.get(u, headers=UA, timeout=(5, 30))
            if r.status_code == 200 and _valido(r.content, anno):
                print(f"{anno}: PDF (dal sito) {u}")
                return r.content
        except Exception as e:  # noqa: BLE001
            print(f"  errore {u}: {e.__class__.__name__}")
    return None


def _leggi_testo(dati: bytes, anno: int) -> dict[str, list[str]]:
    """Lettura dal testo (per i PDF vecchio stile, dove le sigle hanno spazi affidabili)."""
    out: dict[str, list[str]] = {}
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        testo = "\n".join((p.extract_text() or "") for p in pdf.pages[:2])
    semestre = -1
    for riga in testo.splitlines():
        if riga.startswith("GENNAIO"):
            semestre = 0
            continue
        if riga.startswith("LUGLIO"):
            semestre = 1
            continue
        if semestre < 0 or riga.startswith("LEGENDA"):
            if riga.startswith("LEGENDA"):
                semestre = -1
            continue
        col = 0
        for m in CELLA.finditer(riga):
            g, gs, codici = int(m.group(1)), m.group(2), m.group(3).split()
            while col < 6:
                mese = semestre * 6 + col + 1
                col += 1
                try:
                    d = dt.date(anno, mese, g)
                except ValueError:
                    continue
                if GS[d.weekday()] == gs:
                    if codici:
                        out[d.isoformat()] = codici
                    break
    return out


COLORI_CODICE = {
    "P":  (0.988235, 0.760784, 0.086275),   # giallo
    "VL": (0.662745, 0.784314, 0.07451),    # verde
    "C":  (0.227451, 0.666667, 0.933333),   # azzurro
    "I":  (0.4, 0.4, 0.411765),             # grigio
}


def _codice_colore(col) -> str | None:
    if not isinstance(col, (list, tuple)) or len(col) != 3:
        return None
    for cod, rgb in COLORI_CODICE.items():
        if all(abs(col[i] - rgb[i]) < 0.06 for i in range(3)):
            return cod
    return None


def leggi_pdf(dati: bytes, anno: int) -> dict[str, list[str]]:
    """Prova dai riquadri colorati; se il PDF usa colori non riconoscibili (pochi riquadri),
    ripiega sul testo."""
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        testo = "\n".join((p.extract_text() or "") for p in pdf.pages[:2])
    if f"ZONA {ZONA}" not in testo.upper().replace("ZONA  ", "ZONA "):
        raise ValueError(f"il PDF non è della zona {ZONA}")
    if str(anno) not in testo[:300]:
        raise ValueError(f"il PDF non è del {anno}")
    colori = _leggi_colori(dati, anno)
    if len(colori) >= 100:
        return colori
    print(f"{anno}: pochi riquadri colorati ({len(colori)}), leggo dal testo")
    return _leggi_testo(dati, anno)


def _leggi_colori(dati: bytes, anno: int) -> dict[str, list[str]]:
    """{data ISO: [codici]} dai RIQUADRI COLORATI della griglia (il testo estratto mescola le sigle
    quando due raccolte cadono lo stesso giorno). Giallo=P, verde=VL, azzurro=C, grigio=I."""
    out: dict[str, set] = {}
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        for sem, pg in enumerate(pdf.pages[:2]):
            # numeri-giorno con posizione: ancorano righe (y) e colonne-mese (x)
            giorni = [(int(w["text"]), w["x0"], (w["top"] + w["bottom"]) / 2)
                      for w in pg.extract_words()
                      if w["text"].isdigit() and 1 <= int(w["text"]) <= 31]
            xs = sorted({round(x) for _, x, _ in giorni})
            centri: list[int] = []
            for x in xs:
                if not centri or x - centri[-1] > 40:
                    centri.append(x)      # x di partenza delle 6 colonne-mese
            for r in pg.rects:
                if (r["bottom"] - r["top"]) < 15:      # salta i quadratini della legenda
                    continue
                cod = _codice_colore(r.get("non_stroking_color"))
                if not cod:
                    continue
                ymid = (r["top"] + r["bottom"]) / 2
                # il giorno della stessa riga col numero più vicino a sinistra del riquadro
                cand = [(g, x) for g, x, y in giorni if abs(y - ymid) < 8 and x < r["x0"]]
                if not cand:
                    continue
                g, x = max(cand, key=lambda t: t[1])
                col = max((i for i, c in enumerate(centri) if c <= x + 5), default=0)
                try:
                    d = dt.date(anno, sem * 6 + col + 1, g).isoformat()
                except ValueError:
                    continue
                out.setdefault(d, set()).add(cod)
    ordine = ["C", "P", "I", "VL"]
    return {d: [c for c in ordine if c in cods] for d, cods in sorted(out.items())}


def centro_di_raccolta(dati: bytes) -> dict | None:
    """Orari del Centro di Raccolta di Massa Finalese (Via Monte Rosa) dalla colonna "CENTRO DI RACCOLTA" del PDF."""
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        for p in pdf.pages[2:]:
            ws = p.extract_words(keep_blank_chars=True, x_tolerance=1.5)
            testa = next((w for w in ws if "Monte Rosa" in w["text"]), None)
            if not testa:
                continue
            righe = sorted((w for w in ws if abs(w["x0"] - testa["x0"]) < 4 and testa["top"] <= w["top"] < testa["top"] + 80),
                           key=lambda w: w["top"])
            orari, nota = [], ""
            for w in righe[1:]:
                t = re.sub(r"\s+", " ", w["text"]).strip()
                if t.lower().startswith("chius"):
                    nota = t
                    break
                if re.search(r"\d{1,2}[.:]\d{2}", t):
                    orari.append(t.replace(".", ":"))
                elif orari:
                    break
            if orari:
                return {"nome": "Centro di Raccolta di Massa Finalese", "indirizzo": "Via Monte Rosa, Massa Finalese",
                        "orari": orari, "nota": nota}
    return None


def ics(codice: str, date: list[str]) -> str:
    file, nome, emoji, colore = TIPI[codice]
    ora = "20260101T000000Z"  # fisso: il file cambia solo se cambiano le date
    righe = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//maurodellovo//raccolta Massa Finalese//IT",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             f"X-WR-CALNAME:Raccolta {nome}", f"NAME:Raccolta {nome}",
             f"X-WR-CALDESC:Geovest Finale Emilia zona {ZONA} (Massa Finalese): {nome.lower()}, la sera prima del ritiro",
             "X-WR-TIMEZONE:Europe/Rome", f"COLOR:{colore}", f"X-APPLE-CALENDAR-COLOR:{colore}",
             "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H",
             "BEGIN:VTIMEZONE", "TZID:Europe/Rome",
             "BEGIN:DAYLIGHT", "TZOFFSETFROM:+0100", "TZOFFSETTO:+0200", "TZNAME:CEST",
             "DTSTART:19700329T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU", "END:DAYLIGHT",
             "BEGIN:STANDARD", "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "TZNAME:CET",
             "DTSTART:19701025T030000", "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU", "END:STANDARD",
             "END:VTIMEZONE"]
    for giorno in date:
        d = dt.date.fromisoformat(giorno)
        sera = d - dt.timedelta(days=1)
        s = sera.strftime("%Y%m%d")
        righe += ["BEGIN:VEVENT", f"UID:raccolta-z{ZONA}-{file}-{giorno}@maurodellovo.github.io",
                  f"DTSTAMP:{ora}", f"DTSTART;TZID=Europe/Rome:{s}T181000", f"DTEND;TZID=Europe/Rome:{s}T183000",
                  f"SUMMARY:{emoji} {nome}: esporre per domani",
                  f"DESCRIPTION:Ritiro {nome.lower()} {d.strftime('%d/%m/%Y')} (Geovest\\, zona {ZONA} Massa Finalese). "
                  "Esporre la sera prima.",
                  f"COLOR:{colore}", "TRANSP:TRANSPARENT",
                  "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{nome}: esporre per domani",
                  "TRIGGER:-PT10M", "END:VALARM", "END:VEVENT"]
    righe.append("END:VCALENDAR")
    return "\r\n".join(righe) + "\r\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    archivio = json.loads(DATE.read_text(encoding="utf-8")) if DATE.exists() else {"anni": {}}
    if "--pdf" in sys.argv:
        i = sys.argv.index("--pdf")
        f, anno = Path(sys.argv[i + 1]), int(sys.argv[i + 2])
        archivio["anni"][str(anno)] = leggi_pdf(f.read_bytes(), anno)
        c = centro_di_raccolta(f.read_bytes())
        if c:
            archivio["centro"] = c
    else:
        a = oggi().year
        for anno in (a, a + 1):
            pdf = scarica_pdf(anno)
            if not pdf:
                if anno == a and str(anno) not in archivio["anni"]:
                    problema(f"Raccolta: calendario {anno} della zona {ZONA} non trovato sul sito Geovest")
                else:
                    print(f"{anno}: PDF non ancora pubblicato")
                continue
            try:
                letto = leggi_pdf(pdf, anno)
            except Exception as e:  # noqa: BLE001
                problema(f"Raccolta {anno}: PDF non leggibile ({e})")
                continue
            if len(letto) < 100:
                problema(f"Raccolta {anno}: solo {len(letto)} giorni letti, forse il PDF è cambiato")
                continue
            archivio["anni"][str(anno)] = letto
            if anno == a:
                c = centro_di_raccolta(pdf)
                if c:
                    archivio["centro"] = c
                else:
                    print("Orari del centro di raccolta non trovati nel PDF: tengo quelli di prima")
    tutte = {d: c for anno in sorted(archivio["anni"]) for d, c in archivio["anni"][anno].items()}
    for codice, (file, nome, _e, _c) in TIPI.items():
        date = sorted(d for d, cc in tutte.items() if codice in cc)
        if not date:  # es. il vetro: in zona 4 non c'è il ritiro a domicilio
            continue
        (OUT / f"{file}.ics").write_text(ics(codice, date), encoding="utf-8", newline="")
        print(f"{nome}: {len(date)} ritiri")
    DATE.write_text(json.dumps(archivio, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    chiudi("raccolta")


if __name__ == "__main__":
    main()
