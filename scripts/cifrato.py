"""Controlla e scrive un file pubblicato cifrato dal telefono: {"cifrato": {v, it, salt, iv, ct}}.
Sul server arriva solo il testo cifrato: nomi e formazione non passano mai in chiaro."""
import base64, json, re, sys

def controlla(dati):
    e = dati.get("cifrato") if isinstance(dati, dict) else None
    if not isinstance(e, dict) or set(e) != {"v", "it", "salt", "iv", "ct"}:
        sys.exit("Formato non valido: serve {\"cifrato\": {v, it, salt, iv, ct}}")
    if e["v"] != 1 or not isinstance(e["it"], int) or not 100_000 <= e["it"] <= 5_000_000:
        sys.exit("Parametri di cifratura non validi")
    for k, (lo, hi) in {"salt": (16, 16), "iv": (12, 12), "ct": (17, 45_000)}.items():
        v = e[k]
        if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", v):
            sys.exit(f"Campo {k} non valido")
        n = len(base64.b64decode(v))
        if not lo <= n <= hi:
            sys.exit(f"Lunghezza di {k} non valida")
    return {"cifrato": e}

def scrivi(variabile, percorso):
    import os
    out = controlla(json.loads(os.environ.get(variabile, "{}")))
    with open(percorso, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"Pubblicato (cifrato): {percorso}")
