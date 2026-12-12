# Calcio e cinema

Due web app per il telefono, aggiornate in automatico da GitHub, senza bisogno di Claude:

- **Juniores Girone A** (`docs/juniores/`): classifica, partite, risultati provvisori del weekend e decisioni del Giudice Sportivo, con il riepilogo della Reno Centese.
- **Uscite cinema e DVD** (`docs/uscite/`): film in uscita al cinema e in DVD/Blu-ray secondo MYmovies, per il mese scorso, quello in corso e il prossimo.

## Come funziona

| Cosa | Quando (ora italiana, inverno) | Script |
|---|---|---|
| Comunicati ufficiali FIGC Ferrara | giovedì ogni ora 13:41–18:41, venerdì 18:43 | `scripts/juniores.py` |
| Risultati provvisori (emiliaromagnasport.com) | lun, mer, ven, sab 23:17 | `scripts/provvisori.py` |
| Uscite cinema e DVD (MYmovies) | martedì 20:37 | `scripts/uscite.py` |

Ogni aggiornamento può partire anche **a richiesta**: scheda *Actions* → scegli il workflow → *Run workflow* (funziona anche dall'app GitHub sul telefono).

I risultati ufficiali sostituiscono sempre quelli provvisori. I provvisori non toccano mai un risultato già ufficiale.

GitHub usa l'ora UTC: d'estate gli aggiornamenti partono un'ora più tardi. Per cambiarli, modifica le righe `cron` nei file in `.github/workflows/`.

## Installazione (una volta sola, meglio dal computer)

1. Crea un account gratuito su [github.com](https://github.com).
2. Crea un nuovo repository **pubblico** (es. `calcio-cinema`). Deve essere pubblico perché GitHub Pages sia gratuito.
3. Carica tutti i file di questa cartella: *Add file* → *Upload files*, trascinando il contenuto della cartella. Controlla che ci sia anche la cartella nascosta `.github` (contiene gli orari degli aggiornamenti).
4. *Settings* → *Actions* → *General* → *Workflow permissions*: scegli **Read and write permissions** e salva.
5. *Settings* → *Pages*: in *Build and deployment* scegli **Deploy from a branch**, branch `main`, cartella `/docs`, e salva.
6. Dopo un paio di minuti le app sono su `https://TUO-NOME.github.io/calcio-cinema/`. Aprila sul telefono e scegli "Aggiungi a schermata Home".
7. Prova subito gli aggiornamenti: *Actions* → *Uscite cinema e DVD* → *Run workflow*.

## Notifiche

- **Novità Reno Centese**: dopo il primo aggiornamento compare la Issue "Notizie Reno Centese". Aprila e premi *Subscribe*: con l'app GitHub sul telefono ricevi un avviso a ogni risultato, squalifica o multa.
- **Problemi**: se uno script non riesce a leggere una fonte (per esempio perché un sito ha cambiato formato), si apre una Issue "Problema nell'aggiornamento". In quel caso i dati non vengono rovinati: restano gli ultimi buoni.

## Se qualcosa si rompe

Gli script sono stati scritti senza poter provare i siti reali, quindi i primi aggiornamenti potrebbero aver bisogno di una sistemata. Nella pagina dell'esecuzione (*Actions* → esecuzione → *Artifacts*) c'è `snapshot` con le pagine scaricate: mandala a Claude insieme al testo della Issue e lo script si corregge in pochi minuti.

Per provare senza scrivere nulla: `python scripts/juniores.py --prova` (idem per gli altri). Test: `python tests/test_juniores.py`.

## Privacy

Il repository è pubblico: chiunque abbia il link può vedere le app e i dati. Per questo i nomi dei giocatori, allenatori e dirigenti sono abbreviati (es. "Lagraini A."). Per i nomi completi metti `"nomiCompleti": true` in `docs/juniores/data.json`, ma valuta che molti giocatori della Juniores possono essere minorenni.

## Fonti

- Comunicati ufficiali: [figcferrara.it/comunicati](https://www.figcferrara.it/comunicati) (in caso di dubbio fa fede il comunicato)
- Risultati provvisori: [emiliaromagnasport.com](https://www.emiliaromagnasport.com)
- Uscite: [mymovies.it](https://www.mymovies.it) — uso personale, poche richieste a settimana
