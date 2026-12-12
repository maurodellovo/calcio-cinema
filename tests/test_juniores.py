import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import juniores as j

TESTO = """2. RISULTATI GARE DILETTANTI
CAMPIONATO UNDER 19 PROVINCIALE
RISULTATI UFFICIALI GARE DEL 12/12/2026
Si trascrivono qui di seguito i risultati ufficiali delle gare disputate
GIRONE A - 8 Giornata - A
(1) BALCA POGGESE - ATLETICO COSTA SSD ARL 1 - 0
CONSANDOLO CALCIO - RENO CENTESE A.S.D. 6 - 1
LAGHESE - OSTELLATESE 2 - 3
(1) - disputata il 11/12/2026
GIRONE A - 10 Giornata - A
CASUMARO - RENO CENTESE A.S.D. 4 - 0
CAMPIONATO UNDER 17 PROVINCIALI
GIRONE A - 3 Giornata - A
CASUMARO - BONDENO CALCIO 2 - 2
7. GIUSTIZIA SPORTIVA DILETTANTI
CAMPIONATO UNDER 19 PROVINCIALE
GARE DEL 12/12/2026
PROVVEDIMENTI DISCIPLINARI
A CARICO DI SOCIETA'
AMMENDA
Euro 50,00 RENO CENTESE A.S.D.
per mancanza del dirigente addetto all'arbitro.
A CARICO ALLENATORI
SQUALIFICA FINO AL 31/12/2026
ROSSI MARIO (CONSANDOLO CALCIO)
A CARICO CALCIATORI ESPULSI DAL CAMPO
SQUALIFICA PER DUE GARE EFFETTIVE
BIANCHI LUCA (RENO CENTESE A.S.D.) VERDI PAOLO (LAGHESE)
A CARICO CALCIATORI NON ESPULSI DAL CAMPO
AMMONIZIONE CON DIFFIDA (IV INFR)
FORTINI MATTIA (RENO CENTESE A.S.D.)
AMMONIZIONE (I INFR)
NERI ANNA (OSTELLATESE) GIALLI PIETRO (BALCA POGGESE)
CAMPIONATO UNDER 17 PROVINCIALI
GARE DEL 12/12/2026
A CARICO CALCIATORI ESPULSI DAL CAMPO
SQUALIFICA PER UNA GARA EFFETTIVA
TIZIO CAIO (CASUMARO)
"""
LAYOUT = """CAMPIONATO J4 JUNIORES UNDER 19 PROVINC. -FE
GIRONE  A                                                   DATA/ORA   STATO
COMACCHIESE 2015          OSTELLATESE                COMACCHIO RAIBOSOLA       17/12/26 20:00 10A
RENO CENTESE A.S.D.       OLIMPIA QUARTESANA         RENO CENTESE BANZI        09/01/27 15:30  1R
CAMPIONATO UNDER 17 PROVINCIALI
CASUMARO                  BONDENO CALCIO             CASUMARO MERIGHI          10/01/27 15:30  1R
"""

def test_tutto():
    b = j.sezioni_juniores(TESTO)
    ris = [r for x in b for r in j.leggi_risultati(x)]
    assert {(r["h"], r["a"], tuple(r["r"])) for r in ris} == {("BAL","ATL",(1,0)),("CON","REN",(6,1)),("LAG","OST",(2,3)),("CAS","REN",(4,0))}
    assert next(r for r in ris if r["h"]=="BAL")["d"] == "2026-12-11"
    assert next(r for r in ris if r["h"]=="CON")["g"] == 8
    g = [s for x in b for s in j.leggi_giudice(x, 46, False)]
    k = sorted((s["k"], s["t"], s["p"], s.get("q"), s.get("i"), s.get("e")) for s in g)
    assert ("soc","REN","Società",None,None,50) in k, k
    assert ("esp","REN","Bianchi L.",2,None,None) in k, k
    assert ("esp","LAG","Verdi P.",2,None,None) in k
    assert ("amm","REN","Fortini M.",None,4,None) in k
    assert ("all","CON","Rossi M.",None,None,None) in k
    assert not any(s["t"]=="CAS" for s in g), "U17 non deve entrare"
    assert next(s for s in g if s["k"]=="soc")["m"].startswith("per mancanza")
    pr = j.leggi_programma(LAYOUT)
    assert [(p["h"],p["a"],p["g"],p["d"],p["o"]) for p in pr] == [("COM","OST",10,"2026-12-17","20:00"),("REN","OLI",12,"2027-01-09","15:30")], pr

test_tutto(); print("test juniores OK")
