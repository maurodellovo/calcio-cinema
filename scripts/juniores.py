"""Aggiorna docs/juniores/data.json con i comunicati ufficiali della Delegazione FIGC-LND di Ferrara.

Legge i nuovi comunicati (C.U.) pubblicati dopo quello indicato in "ultimoCU" e ne estrae,
per la Juniores Under 19 Provinciale girone A:
  - risultati ufficiali (sostituiscono quelli provvisori)
  - programma gare (date, orari, recuperi, girone di ritorno)
  - decisioni del Giudice Sportivo

Uso:  python scripts/juniores.py            (aggiorna)
      python scripts/juniores.py --prova    (non scrive nulla, stampa cosa cambierebbe)
"""
import io
import re
import sys
from collections import Counter

import pdfplumber

from comune import DOCS, PROBLEMI, SNAP, adesso, chiudi, leggi_json, norm, notifica, oggi, problema, salva_notifiche, scarica, scrivi_json

FILE = DOCS / "juniores" / "data.json"
ELENCO = "https://www.figcferrara.it/comunicati"

# Nomi con cui le squadre compaiono nei comunicati -> sigla usata nell'app
ALIAS = {
    "ACLI S.LUCA S.GIORGIO": "ACL", "ACLI S. LUCA S. GIORGIO": "ACL", "ACLI SAN LUCA": "ACL",
    "ATLETICO COSTA SSD ARL": "ATL", "ATLETICO COSTA": "ATL", "AT. COSTA": "ATL",
    "BALCA POGGESE": "BAL",
    "BONDENO CALCIO": "BON", "BONDENO": "BON",
    "CASUMARO": "CAS",
    "COMACCHIESE 2015": "COM", "COMACCHIESE": "COM",
    "CONSANDOLO CALCIO": "CON", "CONSANDOLO": "CON",
    "COPPARO 2015": "COP", "COPPARO": "COP",
    "LAGHESE": "LAG",
    "OLIMPIA QUARTESANA": "OLI", "O. QUARTESANA": "OLI",
    "OSTELLATESE": "OST",
    "RENO CENTESE A.S.D.": "REN", "RENO CENTESE": "REN",
}
_AL = sorted(((norm(k), v) for k, v in ALIAS.items()), key=lambda x: -len(x[0]))

NUMERI = {"UNA": 1, "UN": 1, "DUE": 2, "TRE": 3, "QUATTRO": 4, "CINQUE": 5, "SEI": 6, "SETTE": 7,
          "OTTO": 8, "NOVE": 9, "DIECI": 10}
ROMANI = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}


def sigla(testo: str, verso: str = "qualsiasi") -> str | None:
    """Trova la squadra in un pezzo di testo. verso='fine' preferisce il nome più vicino alla fine
    (squadra di casa quando a sinistra c'è altro testo), 'inizio' quello più vicino all'inizio."""
    t = norm(testo)
    trovati = []
    for nome, cod in _AL:
        i = t.find(nome)
        if i >= 0:
            trovati.append((i, i + len(nome), cod))
    if not trovati:
        return None
    if verso == "fine":
        return max(trovati, key=lambda x: (x[1], x[1] - x[0]))[2]
    if verso == "inizio":
        return min(trovati, key=lambda x: (x[0], -(x[1] - x[0])))[2]
    return max(trovati, key=lambda x: x[1] - x[0])[2]


def nome_persona(s: str, completi: bool) -> str:
    """'LAGRAINI ABDELLAH' -> 'Lagraini Abdellah' (o 'Lagraini A.' se completi=False)."""
    parole = [p.capitalize() if not re.match(r"^[A-Z]'", p) else p[0] + "'" + p[2:].capitalize()
              for p in re.sub(r"\s+", " ", s.strip()).split(" ")]
    if not completi and len(parole) >= 2 and not parole[-1].endswith("."):
        parole[-1] = parole[-1][0] + "."
    return " ".join(parole)


def abbrevia(p: str) -> str:
    parti = p.split(" ")
    if len(parti) >= 2 and not parti[-1].endswith(".") and p != "Società":
        parti[-1] = parti[-1][0] + "."
    return " ".join(parti)


# ---------------------------------------------------------------- comunicati disponibili
def elenco_cu() -> dict[int, str]:
    html = scarica(ELENCO, nome_snap="elenco_comunicati.html")
    out = {}
    for m in re.finditer(r'href="([^"]*?/files/(?:comunicati|announcements)/\d{4}/\d+/cu(\d+)\.*pdf)"', html, re.I):
        url, n = m.group(1), int(m.group(2))
        if url.startswith("/"):
            url = "https://www.figcferrara.it" + url
        out.setdefault(n, url)
    if not out:
        problema("Nella pagina dei comunicati non ho trovato nessun PDF: forse il sito è cambiato.")
    return out


def testo_pdf(dati: bytes) -> tuple[str, str]:
    """Restituisce (testo semplice, testo con impaginazione) del PDF."""
    semplice, layout = [], []
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        for pg in pdf.pages:
            semplice.append(pg.extract_text() or "")
            try:
                layout.append(pg.extract_text(layout=True) or "")
            except Exception:  # noqa: BLE001
                layout.append(pg.extract_text() or "")
    return "\n".join(semplice), "\n".join(layout)


# ---------------------------------------------------------------- sezioni del comunicato
TITOLO = re.compile(r"^\s*(CAMPIONATO|COPPA|TORNEO)\s+[A-Z0-9 .'°ª-]+$")


def sezioni_juniores(testo: str) -> list[str]:
    """Blocchi di testo che iniziano con un titolo 'CAMPIONATO ... UNDER 19 / JUNIORES'
    e finiscono al titolo di un'altra competizione."""
    righe = testo.splitlines()
    blocchi, cur, dentro = [], [], False
    for r in righe:
        if TITOLO.match(r.strip().upper()):
            if dentro and cur:
                blocchi.append("\n".join(cur))
            su = r.upper()
            dentro = ("UNDER 19" in su or "JUNIORES" in su) and "FEMMINIL" not in su and "REGIONAL" not in su
            cur = [r] if dentro else []
            continue
        if dentro:
            cur.append(r)
    if dentro and cur:
        blocchi.append("\n".join(cur))
    return blocchi


# ---------------------------------------------------------------- risultati
RIS = re.compile(r"(\(\d\))?\s*([A-Z0-9][A-Z0-9 .'&]+?)\s+-\s+([A-Z0-9][A-Z0-9 .'&]+?)\s+(\d{1,2})\s*-\s*(\d{1,2})(?!\d)")
GIORN = re.compile(r"GIRONE\s+A\s*-\s*(\d{1,2})\s*Giornata\s*-\s*([AR])", re.I)
NOTA = re.compile(r"\((\d)\)\s*-\s*disputata il\s*(\d{1,2})/\s*(\d{1,2})/(\d{4})", re.I)


def leggi_risultati(blocco: str) -> list[dict]:
    note = {m.group(1): f"{m.group(4)}-{int(m.group(3)):02d}-{int(m.group(2)):02d}" for m in NOTA.finditer(blocco)}
    data_gare = None
    m = re.search(r"RISULTATI UFFICIALI GARE DEL\s*(\d{1,2})/\s*(\d{1,2})/(\d{4})", blocco, re.I)
    if m:
        data_gare = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    out, g = [], None
    for riga in blocco.splitlines():
        mg = GIORN.search(riga)
        if mg:
            g = int(mg.group(1)) + (11 if mg.group(2).upper() == "R" else 0)
        for m in RIS.finditer(riga.upper()):
            h, a = sigla(m.group(2), "fine"), sigla(m.group(3), "inizio")
            if not h or not a or h == a:
                continue
            out.append({"g": g, "h": h, "a": a, "r": [int(m.group(4)), int(m.group(5))],
                        "d": note.get((m.group(1) or "").strip("()")), "dh": data_gare})
    return out


# ---------------------------------------------------------------- programma gare
PROG = re.compile(r"^\s*(.+?)\s{2,}(.+?)\s{2,}(.*?)\s+(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})\s+(\d{1,2})[:.](\d{2})\s+(\d{1,2})\s*([AR])\b")


def leggi_programma(layout: str) -> list[dict]:
    out, dentro = [], False
    for riga in layout.splitlines():
        su = riga.upper()
        if "JUNIORES UNDER 19" in su or "UNDER 19 PROVINC" in su:
            dentro = True
            continue
        if dentro and re.search(r"\b(CAMPIONATO|SECONDA CTG|TERZA CTG|ALLIEVI|GIOVANISSIMI|UNDER 1[4-8])\b", su) and "UNDER 19" not in su:
            dentro = False
        if not dentro:
            continue
        m = PROG.match(su)
        if not m:
            continue
        h, a = sigla(m.group(1), "fine"), sigla(m.group(2), "inizio")
        if not h or not a or h == a:
            continue
        anno = int(m.group(6))
        anno = anno + 2000 if anno < 100 else anno
        g = int(m.group(9)) + (11 if m.group(10) == "R" else 0)
        out.append({"g": g, "h": h, "a": a, "d": f"{anno}-{int(m.group(5)):02d}-{int(m.group(4)):02d}",
                    "o": f"{int(m.group(7)):02d}:{m.group(8)}", "campo": m.group(3).strip().title()})
    return out


# ---------------------------------------------------------------- giudice sportivo
PERSONA = re.compile(r"([A-Z][A-Z' ]+?)\s*\(([^)]+)\)")


def leggi_giudice(blocco: str, cu: int, completi: bool) -> list[dict]:
    out = []
    data = None
    ruolo = None       # soc / dir / all / esp / non
    sanz = None        # testo della sanzione corrente
    ultimo = None      # ultima sanzione aggiunta (per attaccare la motivazione)
    for riga in blocco.splitlines():
        r = riga.strip()
        su = norm(r)
        if not r:
            continue
        m = re.match(r"GARE DEL\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})", r.upper())
        if m:
            data = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
            continue
        if su.startswith("A CARICO DI SOCIETA"):
            ruolo, sanz = "soc", None; continue
        if su.startswith("A CARICO DIRIGENTI"):
            ruolo, sanz = "dir", None; continue
        if su.startswith("A CARICO ALLENATORI"):
            ruolo, sanz = "all", None; continue
        if "CALCIATORI ESPULSI" in su:
            ruolo, sanz = "esp", None; continue
        if "CALCIATORI NON ESPULSI" in su:
            ruolo, sanz = "non", None; continue
        if re.match(r"^(AMMENDA|AMMONIZIONE|SQUALIFICA|INIBIZIONE|PENALIZZAZIONE|DIFFIDA|PERDITA)", su) and not any(sigla(sq) for _, sq in PERSONA.findall(r.upper())):
            sanz = r.upper(); continue
        if not data or not ruolo:
            continue
        # ammenda società: "Euro 50,00 RENO CENTESE A.S.D."
        me = re.match(r"^EURO\s*([\d.]+),(\d{2})\s+(.+)$", r.upper())
        if ruolo == "soc" and me:
            t = sigla(me.group(3))
            if t:
                ultimo = {"d": data, "t": t, "p": "Società", "k": "soc", "s": "Ammenda",
                          "e": float(me.group(1).replace(".", "") + "." + me.group(2)), "cu": cu}
                if ultimo["e"].is_integer():
                    ultimo["e"] = int(ultimo["e"])
                out.append(ultimo)
            continue
        if ruolo == "soc" and sanz and sigla(r) and not PERSONA.search(r.upper()):
            ultimo = {"d": data, "t": sigla(r), "p": "Società", "k": "soc", "s": sanz.capitalize(), "cu": cu}
            out.append(ultimo); continue
        persone = PERSONA.findall(r.upper())
        if persone and ruolo != "soc":
            for nome, squadra in persone:
                t = sigla(squadra)
                if not t:
                    continue
                s = (sanz or "").upper()
                voce = {"d": data, "t": t, "p": nome_persona(nome, completi), "cu": cu}
                if ruolo in ("dir", "all"):
                    voce.update(k=ruolo, s=(sanz or "").capitalize())
                elif ruolo == "esp":
                    q = next((v for k, v in NUMERI.items() if re.search(rf"\b{k}\s+GAR", s)), 1)
                    voce.update(k="esp", s=f"Squalifica {q} gar{'a' if q == 1 else 'e'}", q=q)
                else:  # non espulsi
                    mi = re.search(r"\(([IVX]+)\s*INFR", s)
                    n = ROMANI.get(mi.group(1), 0) if mi else 0
                    if s.startswith("SQUALIFICA"):
                        q = next((v for k, v in NUMERI.items() if re.search(rf"\b{k}\s+GAR", s)), 1)
                        voce.update(k="squ", s=f"Squalifica {q} gar{'a' if q == 1 else 'e'} (recidività{', ' + mi.group(1) + ' infr.' if mi else ''})", q=q)
                    else:
                        voce.update(k="amm", i=n or 1)
                out.append(voce)
                ultimo = voce
            continue
        # riga di motivazione
        if ultimo is not None and re.match(r"^(per|Per|PER|in |a |al |con )", r) and len(r) > 8:
            ultimo["m"] = (ultimo.get("m", "") + " " + r).strip()[:200]
    return out


# ---------------------------------------------------------------- applica al file
def chiave_s(s: dict):
    return (s["d"], s["t"], s["p"].split(" ")[0].lower(), s["k"], s.get("i"), s.get("q"), s.get("e"))


def applica(dati: dict, cu: int, ris, prog, giud) -> list[str]:
    log = []
    partite = dati["partite"]
    def trova(h, a):
        return next((p for p in partite if p["h"] == h and p["a"] == a), None)
    for x in prog:
        p = trova(x["h"], x["a"])
        if p is None:
            if x["g"] > 11:  # girone di ritorno: aggiunge la partita
                partite.append({"g": x["g"], "d": x["d"], "o": x["o"], "h": x["h"], "a": x["a"]})
                log.append(f"programma: aggiunta {x['h']}-{x['a']} ({x['g']}ª) {x['d']}")
            continue
        if "r" in p and not p.get("p"):
            continue
        if p.get("d") != x["d"] or p.get("o") != x["o"]:
            p["d"], p["o"] = x["d"], x["o"]
            if dati.get("mia", "REN") in (x["h"], x["a"]):
                notifica(f"Aggiornamento spostamenti partita {p['g']}ª giornata")
            log.append(f"programma: {x['h']}-{x['a']} spostata al {x['d']} {x['o']}")
    for x in ris:
        p = trova(x["h"], x["a"])
        if p is None:
            g = x["g"] or (max((q["g"] for q in partite), default=0))
            p = {"g": g, "d": x["d"] or x.get("dh") or oggi().isoformat(), "h": x["h"], "a": x["a"]}
            partite.append(p)
        prima = p.get("r")
        p["r"] = x["r"]
        if x["d"]:
            p["d"] = x["d"]
        if prima != x["r"]:
            notifica(f"Aggiornamento risultati giornata {p['g']}")
        if p.pop("p", None) and prima and prima != x["r"]:
            log.append(f"risultato ufficiale diverso dal provvisorio: {x['h']}-{x['a']} {x['r']} (era {prima})")
        elif prima != x["r"]:
            log.append(f"risultato: {x['h']}-{x['a']} {x['r'][0]}-{x['r'][1]}")
        if p.get("n") and ("non ancora pubblicato" in p["n"] or "non ufficiale" in p["n"]):
            p.pop("n")
        p.pop("o", None)
    esistenti = {chiave_s(s) for s in dati["sanzioni"]}
    for s in giud:
        if chiave_s(s) not in esistenti:
            dati["sanzioni"].append(s)
            esistenti.add(chiave_s(s))
            if s.get("t") == dati.get("mia", "REN"):
                notifica(f"Aggiornamento sanzioni {dati.get('squadre', {}).get(s['t'], 'Reno Centese')}")
            log.append(f"sanzione: {s['t']} {s['p']} {s.get('s') or 'amm. ' + str(s.get('i'))}")
    dati["ultimoCU"] = f"C.U. n. {cu}"
    return log


def controlla(dati: dict):
    for g, n in Counter((p["g"], t) for p in dati["partite"] for t in (p["h"], p["a"])).items():
        if n > 1:
            problema(f"La squadra {g[1]} compare {n} volte nella giornata {g[0]}: controllare.")
    cod = set(dati["squadre"])
    for p in dati["partite"]:
        if p["h"] not in cod or p["a"] not in cod:
            problema(f"Squadra sconosciuta in {p}")


def main():
    prova = "--prova" in sys.argv
    dati = leggi_json(FILE)
    completi = bool(dati.get("nomiCompleti", False))
    m = re.search(r"(\d+)", dati.get("ultimoCU", "0"))
    ultimo = int(m.group(1)) if m else 0
    cu = elenco_cu()
    nuovi = sorted(n for n in cu if n > ultimo)
    print("Ultimo comunicato già letto:", ultimo, "- nuovi:", nuovi or "nessuno")
    tutto = []
    for n in nuovi:
        pdf = scarica(cu[n], binario=True, nome_snap=f"cu{n}.pdf")
        testo, layout = testo_pdf(pdf)
        SNAP.mkdir(exist_ok=True)
        (SNAP / f"cu{n}.txt").write_text(testo, encoding="utf-8")
        (SNAP / f"cu{n}_layout.txt").write_text(layout, encoding="utf-8")
        blocchi = sezioni_juniores(testo)
        ris = [r for b in blocchi for r in leggi_risultati(b)]
        giud = [s for b in blocchi for s in leggi_giudice(b, n, completi)]
        prog = leggi_programma(layout)
        print(f"C.U. {n}: {len(ris)} risultati, {len(prog)} gare in programma, {len(giud)} sanzioni")
        if ("UNDER 19" in testo.upper() or "JUNIORES" in testo.upper()) and not (ris or prog or giud):
            problema(f"Il C.U. {n} parla della Juniores ma non ho estratto nulla: forse è cambiato il formato. Vedi snapshot/cu{n}.txt")
        tutto += [f"C.U. {n} – {x}" for x in applica(dati, n, ris, prog, giud)]
    dati["controlloCU"] = adesso()
    if nuovi:
        dati["aggiornato"] = oggi().isoformat()
        dati["ultimoCU"] = f"C.U. n. {nuovi[-1]}"
    if not completi:
        for s in dati["sanzioni"]:
            s["p"] = abbrevia(s["p"])
    controlla(dati)
    print("\n".join(tutto) or "Nessuna modifica ai dati della Juniores.")
    mia = dati.get("mia", "REN")
    novita = [x for x in tutto if mia in x]
    if not prova:
        salva_notifiche()
    if novita and not prova:
        SNAP.mkdir(exist_ok=True)
        (SNAP / "novita_reno.txt").write_text("\n".join(novita), encoding="utf-8")
    if prova:
        print("(prova: file non scritto)")
    elif any(p.startswith(("La squadra", "Squadra sconosciuta")) for p in PROBLEMI):
        problema("Dati incoerenti: file NON aggiornato per sicurezza.")
    else:
        scrivi_json(FILE, dati)
    chiudi("juniores")


if __name__ == "__main__":
    main()
