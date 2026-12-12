import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import uscite as u

HTML = """<html><body>
<nav><a href="/film/2026/avatar/">Avatar</a></nav>
<h1>Calendario dei 2 film in uscita a dicembre 2026</h1>
<div class="card"><h2><a href="https://www.mymovies.it/film/2026/dune-parte-tre/">Dune - Parte Tre</a></h2>
<p>Azione, Drammatico, Fantascienza, USA 2026. Durata 160 Minuti.</p><p>Uscita mercoledì 16 dicembre 2026</p></div>
<div class="card"><h2><a href="/film/2001/shrek/">Shrek</a></h2>
<p>Animazione, USA 2001. Durata 90 Minuti.</p><p>Uscita giovedì 3 dicembre 2026</p></div>
<a href="?p=2">2</a></body></html>"""

def test():
    assert u.dichiarati("Calendario dei 37 film in uscita") == 37
    s = u.schede(HTML, True)
    assert [x["t"] for x in s] == ["Dune - Parte Tre", "Shrek"], s
    d = s[0]
    assert d["g"] == "Azione, Drammatico, Fantascienza" and d["c"] == "USA" and d["y"] == 2026 and d["d"] == "2026-12-16", d
    assert s[1]["d"] == "2026-12-03" and s[1]["y"] == 2001
    f = u.finestra(); assert len(f) == 3

test(); print("test uscite OK")
