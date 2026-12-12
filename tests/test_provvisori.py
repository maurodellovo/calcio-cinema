import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import provvisori as pv

HTML1 = """<html><body><h3>RISULTATI</h3>
<div><span>Balca Poggese</span><span>Atletico Costa</span><b>1 - 0</b></div>
<div><span>Consandolo</span><span>Reno Centese</span><b>6 - 1</b></div>
<div><span>Copparo 2015</span><span>Bondeno Calcio</span><b>Sosp.</b></div>
<h3>CLASSIFICA</h3><table><tr><td>1 Comacchiese 2015</td><td>25</td><td>9</td></tr></table></body></html>"""
HTML2 = "<p>Laghese · 2 - 3 · Ostellatese</p><p>O. Quartesana · Casumaro · 1 - 2</p>"

def test():
    t = pv.leggi(HTML1)
    assert {(x["h"], x["a"], tuple(x["r"]) if x["r"] else x["stato"]) for x in t} == {("BAL","ATL",(1,0)),("CON","REN",(6,1)),("COP","BON","Sosp.")}, t
    t2 = pv.leggi(HTML2)
    assert {(x["h"], x["a"], tuple(x["r"])) for x in t2} == {("LAG","OST",(2,3)),("OLI","CAS",(1,2))}, t2
    d = json.loads((pathlib.Path(__file__).resolve().parent.parent / "docs/juniores/data.json").read_text())
    ufficiale = next(p for p in d["partite"] if p["h"]=="OLI" and p["a"]=="CAS")
    prima = list(ufficiale["r"])
    pv.applica(d, t + [{"h":"OLI","a":"CAS","r":[9,9],"stato":None}])
    assert ufficiale["r"] == prima, "un risultato ufficiale non va toccato"
    cop = next(p for p in d["partite"] if p["h"]=="COP" and p["a"]=="BON")
    assert cop["n"].startswith("Sospesa") and "r" not in cop
    fut = next(p for p in d["partite"] if p["h"]=="OST" and p["a"]=="BAL")
    nota = fut.get("n"); fut["d"] = "2099-01-01"
    pv.applica(d, [{"h":"OST","a":"BAL","r":None,"stato":"Rinv."}])
    assert fut.get("n") == nota, "una gara futura già riprogrammata non va segnata come rinviata"

test(); print("test provvisori OK")
