"""Scrive docs/juniores/squadra.json dalla squadra pubblicata dal telefono (variabile SQUADRA).
Tiene solo cognome, nome, anno di nascita e ruolo, con controlli su formato e lunghezza."""
import json, os, re, sys
import datetime as dt
from zoneinfo import ZoneInfo

def adesso():
    return dt.datetime.now(ZoneInfo("Europe/Rome")).strftime("%Y-%m-%dT%H:%M")

def pulisci(s, n=60):
    s = re.sub(r"\s+", " ", str(s)).strip()
    if not s or len(s) > n or re.search(r"[<>{}\\]", s):
        raise ValueError(f"valore non valido: {s!r}")
    return s

dati = json.loads(os.environ.get("SQUADRA", "[]"))
if not isinstance(dati, list) or len(dati) > 60:
    sys.exit("La squadra deve essere un elenco di al massimo 60 giocatori")
giocatori = []
for g in dati:
    anno = str(g.get("anno", "")).strip()
    if anno and not re.fullmatch(r"(19|20)\d\d", anno):
        sys.exit(f"Anno non valido: {anno!r}")
    ruolo = str(g.get("ruolo") or "")
    if ruolo not in ("", "P", "D", "C", "A"):
        sys.exit(f"Ruolo non valido: {ruolo!r}")
    giocatori.append({"cognome": pulisci(g["cognome"]), "nome": pulisci(g.get("nome") or "-"), "anno": anno, "ruolo": ruolo})
giocatori.sort(key=lambda g: (g["cognome"], g["nome"]))
out = {"aggiornata": adesso(), "giocatori": giocatori}
with open("../docs/juniores/squadra.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"Squadra pubblicata: {len(giocatori)} giocatori")
