"""Scrive docs/juniores/prossima.json (convocati e formazione) dal telefono (variabile PROSSIMA).
Tiene solo i campi previsti, con controlli su formato e lunghezza."""
import datetime as dt
import json, os, re, sys
from zoneinfo import ZoneInfo

def adesso():
    return dt.datetime.now(ZoneInfo("Europe/Rome")).strftime("%Y-%m-%dT%H:%M")

def testo(s, n=80, vuoto=True):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if (not s and not vuoto) or len(s) > n or re.search(r"[<>{}\\]", s):
        sys.exit(f"Valore non valido: {s!r}")
    return s

d = json.loads(os.environ.get("PROSSIMA", "{}"))
p = d.get("partita") or {}
partita = {
    "g": int(p.get("g") or 0),
    "d": testo(p.get("d"), 10),
    "o": testo(p.get("o"), 5),
    "h": testo(p.get("h"), 4, False),
    "a": testo(p.get("a"), 4, False),
}
if not re.fullmatch(r"\d{4}-\d\d-\d\d", partita["d"]):
    sys.exit("Data della partita non valida")
r = d.get("ritrovo") or {}
ritrovo = {"ora": testo(r.get("ora"), 5), "luogo": testo(r.get("luogo"), 80)}
gioc = d.get("giocatori") or []
if not isinstance(gioc, list) or len(gioc) > 60:
    sys.exit("Troppi giocatori")
out_g = []
for g in gioc:
    stato = g.get("stato")
    ruolo = g.get("ruolo") or ""
    num = g.get("num")
    if stato not in ("T", "P") or ruolo not in ("", "P", "D", "C", "A"):
        sys.exit("Stato o ruolo non valido")
    posto = g.get("posto")
    if posto is not None and not (isinstance(posto, int) and 0 <= posto <= 10 and stato == "T"):
        sys.exit(f"Posto non valido: {posto!r}")
    if num not in (None, "") and not (isinstance(num, int) and 1 <= num <= 99):
        sys.exit(f"Numero di maglia non valido: {num!r}")
    anno = str(g.get("anno") or "")
    if anno and not re.fullmatch(r"(19|20)\d\d", anno):
        sys.exit(f"Anno non valido: {anno!r}")
    out_g.append({"cognome": testo(g.get("cognome"), 60, False), "nome": testo(g.get("nome"), 60), "anno": anno,
                  "ruolo": ruolo, "stato": stato, "num": num if num not in ("",) else None, "posto": posto})
modulo = str(d.get("modulo") or "")
if modulo and modulo not in ("4-4-2", "4-3-3", "3-5-2", "4-2-3-1", "3-4-3"):
    sys.exit(f"Modulo non valido: {modulo!r}")
out = {"aggiornata": adesso(), "partita": partita, "ritrovo": ritrovo, "modulo": modulo, "giocatori": out_g}
with open("../docs/juniores/prossima.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"Prossima partita pubblicata: {len(out_g)} convocati")
