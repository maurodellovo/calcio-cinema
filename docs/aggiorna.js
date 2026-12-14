/* Pulsante "Aggiorna ora": avvia i workflow di GitHub Actions dal browser.
   Il token resta solo in questo browser (localStorage): non è nel codice né nel repository.
   Serve un token "fine-grained" limitato al repository calcio-cinema con permesso Actions: Read and write. */
(() => {
  const OWNER = "maurodellovo", REPO = "calcio-cinema", KEY = "gh_token_calcio_cinema";
  const API = `https://api.github.com/repos/${OWNER}/${REPO}/actions/workflows`;
  const css = `
  .agg-btn{position:fixed;right:16px;bottom:16px;z-index:50;min-height:48px;padding:0 18px;border-radius:999px;border:0;
    font:600 15px Inter,system-ui,sans-serif;color:#fff;background:#1f6feb;box-shadow:0 4px 16px rgba(0,0,0,.25);cursor:pointer}
  .agg-btn[disabled]{opacity:.75;cursor:wait}
  .agg-box{position:fixed;inset:auto 12px 76px 12px;z-index:51;max-width:460px;margin-left:auto;background:#fff;color:#111;
    border-radius:14px;padding:16px;box-shadow:0 8px 30px rgba(0,0,0,.3);font:15px/1.45 Inter,system-ui,sans-serif}
  .agg-box h3{margin:0 0 6px;font-size:17px}.agg-box p{margin:6px 0}.agg-box ol{margin:6px 0;padding-left:20px}
  .agg-box input{width:100%;min-height:44px;font-size:16px;border:1px solid #bbb;border-radius:10px;padding:0 10px;margin:8px 0}
  .agg-box .r{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}
  .agg-box button{min-height:44px;padding:0 14px;border-radius:10px;border:1px solid #bbb;background:#f3f3f3;font:600 15px Inter,sans-serif;color:#111}
  .agg-box button.ok{background:#1f6feb;border-color:#1f6feb;color:#fff}
  .agg-box a{color:#1f6feb}`;
  const s = document.createElement("style"); s.textContent = css; document.head.appendChild(s);

  const leggi = () => { try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; } };
  const salva = t => { try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY); } catch (e) {} };
  const gh = (url, opt = {}) => fetch(url, { ...opt, headers: { Accept: "application/vnd.github+json",
    Authorization: "Bearer " + leggi(), "X-GitHub-Api-Version": "2022-11-28", ...(opt.headers || {}) } });

  function box(html) {
    document.querySelector(".agg-box")?.remove();
    const d = document.createElement("div"); d.className = "agg-box"; d.setAttribute("role", "dialog");
    d.innerHTML = html; document.body.appendChild(d); return d;
  }
  function chiediToken(dopo) {
    const d = box(`<h3>Collega il pulsante a GitHub (una volta sola)</h3>
      <ol><li>Apri <a href="https://github.com/settings/personal-access-tokens/new">github.com → nuovo token</a></li>
      <li><b>Repository access</b>: Only select repositories → <b>calcio-cinema</b></li>
      <li><b>Permissions</b> → Repository → <b>Actions: Read and write</b></li>
      <li>Genera il token, copialo e incollalo qui sotto</li></ol>
      <input type="password" id="agg-t" placeholder="github_pat_..." autocomplete="off" aria-label="Token GitHub">
      <p style="font-size:13px;color:#555">Il token resta solo in questo browser, su questo dispositivo.</p>
      <div class="r"><button id="agg-no">Annulla</button><button class="ok" id="agg-si">Salva</button></div>`);
    d.querySelector("#agg-no").onclick = () => d.remove();
    d.querySelector("#agg-si").onclick = () => {
      const t = d.querySelector("#agg-t").value.trim();
      if (!t) return; salva(t); d.remove(); dopo();
    };
  }

  async function ultimoRun(wf) {
    const r = await gh(`${API}/${wf}/runs?per_page=1&event=workflow_dispatch`);
    if (!r.ok) return null;
    return (await r.json()).workflow_runs?.[0] || null;
  }

  function init({ workflows, etichetta = "Aggiorna ora" }) {
    const b = document.createElement("button");
    b.className = "agg-btn"; b.type = "button"; b.textContent = "⟳ " + etichetta;
    document.body.appendChild(b);
    const stato = t => { b.textContent = t; };

    async function avvia() {
      if (!leggi()) return chiediToken(avvia);
      b.disabled = true; stato("Avvio…");
      const partenza = new Date(Date.now() - 5000).toISOString();
      for (const wf of workflows) {
        const r = await gh(`${API}/${wf}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main" }) });
        if (r.status === 401 || r.status === 403 || r.status === 404) {
          b.disabled = false; stato("⟳ " + etichetta);
          const d = box(`<h3>Il token non funziona</h3><p>GitHub ha risposto ${r.status}. Probabilmente il token è scaduto
            o non ha il permesso <b>Actions: Read and write</b> sul repository calcio-cinema.</p>
            <div class="r"><button id="agg-x">Chiudi</button><button class="ok" id="agg-n">Inserisci un nuovo token</button></div>`);
          d.querySelector("#agg-x").onclick = () => d.remove();
          d.querySelector("#agg-n").onclick = () => { salva(""); d.remove(); chiediToken(avvia); };
          return;
        }
        if (!r.ok) { b.disabled = false; stato("Errore " + r.status + " – riprova"); return; }
      }
      stato("In corso…");
      const inizio = Date.now();
      const giro = async () => {
        const runs = await Promise.all(workflows.map(ultimoRun));
        const miei = runs.filter(x => x && x.created_at >= partenza);
        const finiti = miei.length === workflows.length && miei.every(x => x.status === "completed");
        if (finiti) {
          const ok = miei.every(x => x.conclusion === "success");
          stato(ok ? "Fatto – ricarico tra 1 min" : "Qualcosa non va: vedi GitHub");
          if (ok) setTimeout(() => location.reload(), 60000); // tempo per la pubblicazione delle pagine
          else setTimeout(() => { b.disabled = false; stato("⟳ " + etichetta); }, 8000);
          return;
        }
        if (Date.now() - inizio > 15 * 60000) { b.disabled = false; stato("⟳ " + etichetta); return; }
        const sec = Math.round((Date.now() - inizio) / 1000);
        stato(`In corso… ${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`);
        setTimeout(giro, 10000);
      };
      setTimeout(giro, 8000);
    }
    b.addEventListener("click", avvia);
    // pressione lunga: rimuove il token da questo browser
    let t; b.addEventListener("pointerdown", () => { t = setTimeout(() => {
      if (!leggi()) return;
      const d = box(`<h3>Scollegare questo browser?</h3><p>Il token verrà cancellato da questo dispositivo.</p>
        <div class="r"><button id="agg-x">Annulla</button><button class="ok" id="agg-y">Scollega</button></div>`);
      d.querySelector("#agg-x").onclick = () => d.remove();
      d.querySelector("#agg-y").onclick = () => { salva(""); d.remove(); };
    }, 900); });
    ["pointerup", "pointerleave"].forEach(e => b.addEventListener(e, () => clearTimeout(t)));
  }
  /** Avvia un workflow con dei parametri (es. pubblica squadra). Risolve true se GitHub l'ha accettato. */
  function pubblica(wf, inputs) {
    return new Promise(ok => {
      const vai = async () => {
        const r = await gh(`${API}/${wf}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main", inputs }) });
        if (r.status === 401 || r.status === 403) { salva(""); return chiediToken(vai); }
        ok(r.ok);
      };
      if (!leggi()) chiediToken(vai); else vai();
    });
  }
  /** Questo browser ha il token, quindi è del proprietario. */
  const proprietario = () => !!leggi();
  window.Aggiorna = { init, pubblica, proprietario };
})();
