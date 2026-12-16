"""Funzioni comuni agli script di aggiornamento."""
import datetime as dt
import json
import os
import re
import time
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SNAP = ROOT / "snapshot"  # pagine scaricate, salvate per il debug (non pubblicate)
TZ = ZoneInfo("Europe/Rome")
UA = {"User-Agent": "Mozilla/5.0 (aggiornamento personale calcio-cinema; uso non commerciale)"}

PROBLEMI: list[str] = []  # messaggi raccolti durante l'esecuzione
NOTIFICHE: list[str] = []  # tipi di novità da notificare sul telefono (senza dettagli)


def notifica(msg: str):
    if msg not in NOTIFICHE:
        NOTIFICHE.append(msg)


def salva_notifiche():
    """Scrive snapshot/notifiche.txt, letto dal workflow per la notifica push."""
    f = SNAP / "notifiche.txt"
    if NOTIFICHE:
        SNAP.mkdir(exist_ok=True)
        f.write_text("\n".join(NOTIFICHE), encoding="utf-8")
    elif f.exists():
        f.unlink()


def adesso() -> str:
    """Data e ora italiane, es. '2026-12-12T23:05'."""
    return dt.datetime.now(TZ).strftime("%Y-%m-%dT%H:%M")


def oggi() -> dt.date:
    return dt.datetime.now(TZ).date()


def scarica(url: str, binario: bool = False, nome_snap: str | None = None):
    """Scarica una pagina con un paio di tentativi; salva una copia in snapshot/."""
    ultimo = None
    for tentativo in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            r.raise_for_status()
            if nome_snap:
                SNAP.mkdir(exist_ok=True)
                (SNAP / nome_snap).write_bytes(r.content)
            return r.content if binario else r.text
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(5 * (tentativo + 1))
    raise RuntimeError(f"Download fallito: {url} ({ultimo})")


def leggi_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def scrivi_json(p: Path, dati) -> bool:
    """Scrive il file solo se il contenuto cambia. Restituisce True se è cambiato."""
    nuovo = json.dumps(dati, ensure_ascii=False, indent=1) + "\n"
    if p.exists() and p.read_text(encoding="utf-8") == nuovo:
        return False
    p.write_text(nuovo, encoding="utf-8")
    return True


def norm(s: str) -> str:
    """Maiuscolo, senza accenti, spazi singoli."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Z0-9. ]+", " ", s.upper())
    return re.sub(r"\s+", " ", s).strip()


def problema(msg: str):
    print("PROBLEMA:", msg)
    PROBLEMI.append(msg)


def chiudi(nome: str):
    """Scrive i problemi in un file letto dal workflow per aprire un avviso su GitHub."""
    out = os.environ.get("GITHUB_OUTPUT")
    testo = "\n".join(f"- {p}" for p in PROBLEMI)
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"problemi={'si' if PROBLEMI else 'no'}\n")
            f.write("testo<<FINE\n" + testo + "\nFINE\n")
    print(f"[{nome}] fine. Problemi: {len(PROBLEMI)}")
