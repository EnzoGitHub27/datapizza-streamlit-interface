# 🧠 DeepAiUG Streamlit LLM Interface

> Interfaccia Streamlit modulare per interagire con LLM locali (Ollama), remoti e cloud.
> Progetto Open Source della community **DeepAiUG**.

> *"Non semplifica il pensare, ma lo allena."*
> — Carmelo Quartarone, Innovation Senior Developer @ Cloudia Research

[![Version](https://img.shields.io/badge/version-1.22.0-blue.svg)](https://github.com/EnzoGitHub27/datapizza-streamlit-interface/releases/tag/v1.22.0)
[![Python](https://img.shields.io/badge/python-3.10+-green.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/streamlit-1.53-red.svg)](https://streamlit.io)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

---

## 🚀 Installazione rapida — Nessuna competenza tecnica richiesta

| Sistema | Script | Cosa fa |
|---|---|---|
| 🪟 Windows 11 | `INSTALLA_DeepAiUG.bat` | Installa tutto automaticamente |
| 🍎 Mac | `installa_deepaiug_mac.sh` | Installa tutto automaticamente |
| 🐧 Linux | `installa_deepaiug_linux.sh` | Installa tutto automaticamente |

📥 **[Scarica installer](https://github.com/EnzoGitHub27/datapizza-streamlit-interface/releases/latest)**
🌐 **[Demo online e guida](https://deepaiug.vercel.app)**

Istruzioni dettagliate in `installer/INIZIA-QUI.txt`

---

## 🛡️ Ambiente ibrido (novità v1.16.0)

Dalla 1.16.0 c'è un **ambiente ibrido**, **opzionale e spento per default**: prima che il testo vada a un modello cloud, **rizzo-pii** (un programma locale e separato) sostituisce i dati personali con segnaposto come `[FULLNAME_1]`; la risposta torna con i valori veri, rimessi **sul tuo computer**. Se rizzo-pii non risponde, verso il cloud non parte niente. Facoltativo, **Annona** mostra nella sidebar le sue decisioni e il suo registro; il suo gateway è sperimentale.

- Si accende con la sezione `hybrid:` di `security_settings.yaml`; rizzo-pii e Annona si installano **a parte**, seguendo i loro README (licenze nel file [NOTICE](NOTICE)).
- **Novità anche con l'ibrido spento:** un **Remote host su un IP pubblico ora si comporta come il cloud** (KB, KB Chat, allegati e immagini bloccati).
- Provato dal vivo con rizzo-pii vero e OpenAI: al fornitore sono arrivati solo segnaposto, all'andata e al ritorno.
- Pseudonimizzato non è anonimo, e il modello perde il contesto dei dati tolti: i limiti sono nel Capitolo 21 di [MANUALE_DeepAiUG.md](MANUALE_DeepAiUG.md) e in `docs/SPEC_v1.16.0_hybrid.md`.

> Ho un ruolo non retribuito di Technical Advisor in Akaion, che sviluppa Annona. Annona è opzionale e spenta per default; l'ambiente ibrido funziona anche solo con rizzo-pii, che non ha legami con Akaion.
>
> — Vincenzo Iodice (Gilles)

---

## ✨ Features

- 🤖 **Multi-provider**: Ollama (locale), Remote host, Cloud (OpenAI; Anthropic e Google con pacchetti aggiuntivi; endpoint «Custom» compatibile OpenAI)
- 🧠 **Approccio Socratico** - Bottoni per esplorare prospettive alternative!
- 🌊 **Streaming Responses** - Risposte token-by-token in tempo reale!
- 💬 **Conversazioni multi-turno** con memoria del contesto
- 💾 **Persistenza** delle conversazioni su file JSON
- 📥 **Export** in Markdown, JSON, TXT, PDF + Batch ZIP
- 📚 **Knowledge Base RAG** - Interroga documenti locali e wiki!
- 🟣 **Vault Support** - Obsidian, LogSeq, Notion Export con riconoscimento automatico
- 📚 **Chat KB** - Chat salvate come Knowledge Base epistemica con rilevanza e tipo
- 🌐 **Multi-Wiki** - MediaWiki + DokuWiki support
- 📎 **File Upload in Chat** - Allega PDF, DOCX, TXT, immagini
- 👁️ **Vision local-only** - Immagini inviate ai modelli che le accettano (dalla 1.21.0 lo dice il server, non il nome) — mai al cloud né a un host su Internet
- 📊 **Mappa Sessione** - La cornice implicita delle tue domande, solo su richiesta
- 🛡️ **Ambiente ibrido (opzionale, spento per default)** - rizzo-pii prima del cloud, Annona in sidebar e come gateway sperimentale
- 🔐 **Privacy-First Protection** - Sistema completo protezione dati sensibili
- 🎨 **Tema «Matrix»** personalizzabile (titolo, icona, banner, pioggia di caratteri in `branding.yaml`)
- ♻️ **Architettura modulare** - Codice organizzato in packages

---

### 💾 Novità v1.22.0 — I modelli in memoria sul server, e come scaricarli

Per **Local (Ollama)** e **Remote host**. Sotto il menu «Modello» un riquadro dice che cosa il server ha in memoria (con Ollama anche i GB sulla scheda e quando si scarica da solo), e accanto a ogni modello c'è «Scarica dalla memoria». Lo stato si chiede con un pulsante, non da solo: il riquadro dice a che ora risale. Se un'altra voce di `remote_servers.yaml` sta sulla stessa macchina e ha un modello in memoria, il riquadro lo dice. In più: se un modello legge le immagini ora l'app lo sa già dall'elenco di Ollama, e lo scrive sotto il menu («🖼️ legge le immagini»); in «Local» l'elenco dei modelli arriva via HTTP, e il menu c'è già all'apertura. Dettagli e limiti nel [CHANGELOG](CHANGELOG.md) e nel [manuale](MANUALE_DeepAiUG.md) (Cap. 12.5).

### 👁️ Novità v1.21.0 — La riga durante il caricamento, e le immagini chieste al server

Due cose, per **Local (Ollama)** e **Remote host**. Quando la risposta non comincia entro una decina di secondi, accanto ai tre pallini compare la riga «Il server potrebbe stare caricando il modello: la prima risposta può chiedere anche un minuto.», e sparisce al primo testo. E se un modello accetta le immagini ora lo dice **il server**, non il nome: un `llama-server` lo scrive nell'elenco dei modelli, a Ollama l'app lo chiede per il modello scelto. Così le immagini partono anche verso modelli come `gemma4:26b-a4b` o `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M`, che dal nome non si riconoscevano. Se il server non lo dice, resta l'elenco dei nomi di prima. Le immagini continuano a partire solo verso destinazioni in casa. Dettagli e limiti nel CHANGELOG `[1.21.0]` e nel manuale (Cap. 12.2 e 13.1).

### 🦙 Novità v1.20.0 — Il menu dei modelli anche per un server che non è Ollama

Con «Remote host» il pulsante «🔄 Aggiorna modelli» riempie il menu anche quando il server è un `llama-server` di llama.cpp o un altro server compatibile con OpenAI: chiede l'elenco a `/api/tags` (Ollama) e, se lì non c'è, a `/v1/models`. Niente più nomi come `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M` da scrivere a mano. Se l'elenco non arriva, la sidebar dice perché (server spento, indirizzo sbagliato, chiave rifiutata). Con Ollama non cambia niente, e in `remote_servers.yaml` non serve nessun campo nuovo.

`remote_servers.yaml` ora porta come esempio cinque server veri (due macchine, ciascuna con Ollama e con un `llama-server`, più un Jetson): si scelgono dal menu «Server», senza scrivere indirizzi né porte. Sono quelli della mia rete di casa: cambia gli indirizzi con i tuoi. Il menu dei modelli **segue il server scelto**: ogni server ha il suo elenco, e tornando a un server già visto ritrovi il modello che avevi scelto lì. In `examples/llama-server/` ci sono il preset e il servizio per accendere un `llama-server` a più modelli.

Limiti: il primo caricamento di un modello si aspetta guardando i pallini; il testo del ragionamento non si vede; questi modelli non sono riconosciuti come «Vision» dal nome. Dettagli nel CHANGELOG `[1.20.0]` e nel manuale (Cap. 6.3 e 12.2).

### 🖼️ Novità v1.19.1 — I PDF senza testo si vedono, e la sorgente nuova aggiorna

Un PDF scansionato (solo immagini) non entrava nell'indice e l'app non lo diceva: ora c'è l'avviso «N PDF senza testo, non indicizzati», con i nomi, nell'esito dell'indicizzazione e sotto le statistiche dell'indice. E il pulsante di «➕ Indicizza una sorgente nuova», su una cartella che ha già un indice fatto con gli stessi parametri, lo **aggiorna** (solo i file cambiati) invece di rifarlo; la riga prima del pulsante dice quale delle due cose succederà.

Limiti: l'app non legge il testo dentro le immagini (niente OCR: va fatto prima, con un altro programma). Dettagli nel CHANGELOG `[1.19.1]` e nel manuale (Cap. 9.1, 14.2, 14.3, 14.4 e 14.5).

### 📂 Novità v1.19.0 — Le cartelle escluse, dal pannello

Le cartelle e i file che cominciano con il punto (`.claude/`, `.obsidian/`, `.nascosto.md`) non entrano più nell'indice; le **cartelle escluse** si vedono e si cambiano dal pannello «📚 Knowledge Base» («📂 Cartelle escluse», una per riga, con «💾 Salva»), e cambiarle non fa rifare l'indice: basta «🔄 Aggiorna». La KB Chat non lascia più cartelle sul disco quando cambia il modello degli embedding, e «🧹 Libera spazio» guarda anche le sue.

> **Gli indici che hai restano come sono.** Se dentro c'erano file di cartelle nascoste, il primo «🔄 Aggiorna» li toglie e lo dice: «3 tolti (3 perché ora esclusi o nascosti)». Niente da rifare.
>
> Fino a quel primo «🔄 Aggiorna» i file nascosti restano in un indice fatto prima della 1.19.0, e le risposte possono ancora trovarli: nel pannello non c'è un avviso, lo dice il riepilogo dell'aggiornamento.

Limiti: i nascosti non si possono rimettere, e nelle cartelle escluse non ci sono i caratteri jolly. Dettagli nel CHANGELOG `[1.19.0]` e nel manuale (Cap. 9.1, 14.2, 14.4 e 14.5).

### 🧹 Novità v1.18.1 — L'indice vecchio si toglie dal disco

Fino alla 1.18.0 ogni indice rifatto o cancellato lasciava sul disco la cartella dei suoi dati: nel mio indice di prova c'erano 41 cartelle per un indice solo, 175 MB su 277. Ora:

- la cartella dell'indice tolto **si cancella da sola** dopo «♻️ Rifai» (solo quando l'indice nuovo è al suo posto), «🗑️ Cancella» e «🗑️ Butta via»;
- per le cartelle già rimaste, nel pannello «📚 Knowledge Base» compare la riga «🗂️ Sul disco: 41 cartelle di indici vecchi, 175 MB che nessun indice usa più.» con il pulsante **🧹 Libera spazio**, che chiede conferma. Non parte mai da sola. Sulla copia del mio indice: da 277 a 102 MB, con le stesse risposte di prima.

Gli indici che hai restano come sono: non c'è niente da rifare.

#### Limiti

- **I file dell'indice tolto restano aperti finché l'app è accesa** (4 per ogni «Rifai», «Cancella» o «Butta via»): ChromaDB 1.4.1 non ha un modo per chiudere un indice solo. Su Linux e macOS lo spazio dell'indice appena tolto torna davvero alla chiusura dell'app.
- **Su Windows un file aperto non si cancella**: la cartella dell'indice appena tolto può restare, e si toglie con «Libera spazio» dopo aver riavviato l'app. Su Windows non l'ho provato.
- **`chroma.sqlite3` non rimpicciolisce**, e «Libera spazio» non guarda la KB Chat.

Dettagli nel CHANGELOG `[1.18.1]` e nel manuale (Cap. 9.4, 14.4 e 14.5).

### 📚 Novità v1.18.0 — Solo i file cambiati, e la ripresa

Nel pannello «📚 Knowledge Base», per l'indice scelto, c'è un pulsante nuovo: **🔄 Aggiorna**. Confronta la cartella con l'indice e ricalcola **solo i file nuovi o cambiati**; toglie quelli che non ci sono più. Non chiede conferma, perché non butta via niente, e alla fine lascia un riepilogo:

```
🔄 Ultimo aggiornamento: 1 nuovo, 1 cambiato, 1 tolto, 78 invariati · 4 chunk ricalcolati in 1 s
```

E un'indicizzazione interrotta **riprende**: se l'app si chiude a metà, al giro dopo il pannello dice «⏸️ Indicizzazione di «X» interrotta: 13 file su 80» e propone **▶️ Riprendi** e **🗑️ Butta via**.

> **Gli indici fatti con la 1.17.0 si aggiornano così come sono: non vanno rifatti.**
>
> **Gli indici più vecchi vanno rifatti una volta** (quelli adottati dalla 1.16.3 o da prima): «Aggiorna» lo dice e propone «Rifai». Nel frattempo rispondono come prima.

Ho misurato sul mio portatile (i7, CPU), il 06/12/2026, su una copia di un vault di 80 note (392 chunk a 1200/200):

| Che cosa | Tempo |
|---|---|
| Rifare tutto l'indice, dentro l'app | 66–70 s |
| «Aggiorna» con una nota cambiata, una aggiunta, una tolta (4 chunk ricalcolati) | 1,4 s |
| «Aggiorna» senza cambiamenti | 0,6 s |
| «Riprendi» dopo un'interruzione a 224 chunk su 392 (ne mancavano 136) | 19 s |

In più:

- se la cartella **non si vede** (disco non collegato, vault spostato) «Aggiorna» non toglie niente e lo dice; se più della metà dei file risulta sparita, prima chiede conferma;
- se dimensione dei chunk, modello degli embedding, estensioni o esclusioni non sono più quelli dell'indice, «Aggiorna» non parte: dice che cosa è cambiato e propone **♻️ Rifai** (che ha cambiato icona);
- niente parte da solo: né all'avvio, né aprendo una conversazione.

#### Limiti

- **Le wiki restano su «Rifai»**: «Aggiorna» e «Riprendi» valgono per cartelle e vault.
- **Un indice adottato dalla 1.16.3 o più vecchio va rifatto una volta**, poi si aggiorna.
- **Un vault spostato o rinominato è una sorgente nuova**: va indicizzato da capo nel posto nuovo; l'indice vecchio resta nel menu, si interroga e si cancella.
- **Per cambiare i parametri dei chunk serve «Rifai»**: «Aggiorna» usa quelli registrati con l'indice, non i cursori.
- **Un file cambiato si ricalcola tutto**, anche per una riga sola.
- **Un file modificato che tiene la stessa dimensione e la stessa data non viene visto** (raro: basta salvarlo di nuovo).
- **Ogni «Aggiorna» rilegge l'elenco dei file dall'indice**: 3,3 secondi per un indice finto da 50.000 chunk di 2.929 file (misurato sul mio portatile, 06/12/2026). È il tempo minimo su un vault grande, anche se non è cambiato niente.
- **«Aggiorna» scrive nell'indice vivo**: se viene interrotto l'indice resta interrogabile ma incompleto finché non lo premi di nuovo (il pannello lo dice).
- **Un clic su un altro pulsante mentre indicizza ferma il lavoro** (è Streamlit): non si perde niente, ma va premuto «Riprendi».
- **Un'indicizzazione rimasta a metà occupa spazio** finché non la riprendi o la butti via; la ripresa vale solo con gli stessi parametri, lo stesso modello e la cartella collegata.
- **Sul vault grande (2.929 note) non l'ho ancora misurato**: i numeri veri sono su 80 note.

Dettagli nel CHANGELOG `[1.18.0]` e nel manuale (Cap. 9 e 14, con il 14.5 «Limiti»).

### 📚 Novità v1.17.0 — Più indici insieme, e il menu degli indici già fatti

Ogni vault, cartella o wiki ha **il suo indice**, e gli indici convivono: indicizzarne uno non cancella più gli altri. Nel pannello «📚 Knowledge Base» c'è un menu, **«Indice in uso»**, con gli indici già fatti:

```
🟣 Ferrolago_Brain · 80 doc · 392 chunk · 06/12
📁 Rifugio_Monteluce · 4 doc · 4 chunk · 06/12
```

Ne scegli uno e fai subito le domande: **niente percorso da riscrivere, niente password, niente attesa**. Le risposte cercano solo nell'indice scelto. Sotto il menu ci sono le sue statistiche e due pulsanti, **♻️ Rifai** (🔄 fino alla 1.17.0) e **🗑️ Cancella**, tutti e due con conferma. Tutto quello che serve per indicizzare (tipo di sorgente, percorso, chunk, pulsante) sta nel riquadro richiudibile **«➕ Indicizza una sorgente nuova»**, chiuso se c'è almeno un indice.

> **Gli indici già fatti restano: non c'è niente da rifare.** Al primo avvio con la 1.17.0 l'indice che hai compare nel menu e si interroga subito.
>
> **Gli indici fatti con la 1.17.0 servono così come sono** all'aggiornamento dei soli file cambiati, arrivato con la 1.18.0: un vault grande si indicizza una volta sola.

In più:

- **rifare un indice non perde quello vecchio**: il nuovo prende il suo posto solo quando è completo; se interrompi, resta quello di prima;
- **aprire una conversazione salvata** mette in uso l'indice della sua sorgente, se c'è; se non c'è lo dice, e non indicizza da sola;
- un indice fatto con un altro modello degli embedding **non viene più cancellato in silenzio**: resta nel menu con «da rifare».

Un limite da sapere: cancellando un indice lo spazio su disco non torna subito (ChromaDB lascia i suoi file). Dettagli nel CHANGELOG `[1.17.0]` e nel manuale (Cap. 9 e 14).

### 📚 Novità v1.16.3 — L'indice della Knowledge Base che si vede

L'indice della Knowledge Base **resta su disco** fra un avvio e l'altro: non va rifatto ogni volta. Fino alla 1.16.2 l'Interface non lo faceva capire (dopo un riavvio il banner diceva «0 documenti») e lo rifaceva da sola aprendo una conversazione salvata. Ora:

- **il banner dice che cosa c'è nell'indice**, anche dopo un riavvio: «📚 Knowledge Base ATTIVA · Ferrolago_Brain · 80 documenti | 229 chunks · indice del 05/12 16:38 · chunk 2000/200»;
- **aprire una conversazione non reindicizza più**: se l'indice è della stessa cartella si usa com'è, altrimenti un avviso lo dice e il pulsante resta a te;
- **la barra dell'indicizzazione avanza** a ogni blocco di 32 chunk, con il tempo che manca; prima di sostituire l'indice di un'altra sorgente una riga avvisa;
- **chunk predefiniti 1200/200** (erano 1000/200), cursori 400–1600 e 0–400, «Documenti per query» fino a 15. L'embedder legge al massimo 512 token per chunk, circa 1.500–1.800 caratteri in italiano: quello che viene dopo non entra nella ricerca. Dopo ogni indicizzazione l'Interface dice quanti chunk superano il limite.

| Dimensione dei chunk | Chunk oltre il limite dell'embedder (due vault, misurato sul mio portatile, 06/12/2026) |
|---|---|
| 800, 1000, 1200 | nessuno |
| 1500 | 4–5% |
| 2000 | 33–39% |
| 3000 | 51–79% |

**Gli indici già fatti continuano a funzionare; per usare i valori nuovi vanno rifatti.** Il tempo: un vault di 80 note a 1200/200 (392 chunk) si indicizza in 37 secondi a macchina fredda (i7, CPU; tre giri: 37,2 · 37,7 · 37,3 s). Si rifà ancora tutto ogni volta; nella 1.16.3 l'indice era uno solo (dalla 1.17.0 ce n'è uno per sorgente).

Dettagli nel CHANGELOG `[1.16.3]` e nel manuale (Cap. 9 e 14).

### 🧠 Novità v1.16.2 — Il ragionamento del modello

Nei **⚙️ Parametri** c'è l'interruttore **«🧠 Ragionamento del modello»**: Spento (predefinito), Basso, Medio, Alto. Spento: risposte veloci, adatto a domande sui documenti. Acceso: il modello ragiona prima di rispondere, è più lento ma sbaglia meno sui calcoli. Vale per **Ollama locale e Remote host** (si manda `reasoning_effort` in ogni chiamata, anche con rizzo-pii); al cloud non si manda niente in più. Se il modello ragiona senza arrivare a una risposta, la domanda resta in chat con «🧠 Senza risposta» e il consiglio di riprovare.

| Modello (provati sull'Ollama della DGX) | Spento / acceso | Basso, Medio, Alto |
|---|---|---|
| `gpt-oss:120b` | sì | sì |
| `qwen3.6:35b-a3b` | sì | no: solo acceso o spento |
| Gemma 4 | sì | no: solo acceso o spento |

Dettagli nel CHANGELOG `[1.16.2]` e nel manuale (Cap. 12.4).

### 🛠️ Novità v1.16.1 — Correzioni di sicurezza e dati

Sette correzioni trovate rileggendo il manuale contro il codice:
- con la sezione `hybrid:` illeggibile, verso fuori casa non parte **niente** (prima si bloccava solo la chat: bottoni socratici, nudge e mappa partivano in chiaro);
- «🔄 Reset e usa Cloud» azzera come «🔄 Nuova», compresa la memoria dei dati tolti;
- le esclusioni dei vault (`.obsidian/`, `templates/`, `.trash/`, `logseq/bak/`…) valgono anche nell'indicizzazione: **chi ha già indicizzato un vault deve re-indicizzarlo** per togliere quei file;
- se il modello degli embedding non si carica, le KB non si usano e **non si svuotano**: l'app lo dice e la chat prosegue senza KB;
- «📂 Carica» e «🗑️ Elimina» agiscono sulla conversazione scelta anche con due voci uguali nel menu;
- «🗑️ Cancella storico» non dà più errore e si salva;
- l'installer Windows funziona su un computer pulito (la cartella si crea prima dei download).

Dettagli nel CHANGELOG `[1.16.1]`.

### 🛡️ Novità v1.16.0 — Ambiente ibrido

rizzo-pii prima del cloud (solo segnaposto al fornitore, valori veri ripristinati sul tuo computer), letture di Annona nella sidebar, gateway di Annona sperimentale, destinazione reale per tutti i blocchi. Opzionale e spento per default: vedi [Ambiente ibrido](#️-ambiente-ibrido-novità-v1160) qui sopra e il CHANGELOG.

### 👁️ Novità v1.15.3 — Vision local-only

- **Vision collegata davvero**: le immagini allegate in chat vengono ora inviate ai modelli vision (LLaVA, Moondream) tramite `MediaBlock` di Datapizza — colma il TODO rimasto aperto nelle versioni precedenti
- **Solo in locale**: funziona con provider Local (Ollama) e Remote host in LAN o Tailscale (dalla 1.16.0 un Remote host su IP pubblico è bloccato come il cloud); verso il cloud l'upload immagini resta bloccato, coerente con l'approccio privacy-first
- **Immagini effimere**: mai salvate in conversazioni, Knowledge Base o vault — in cronologia restano solo i nomi dei file
- **Regressione zero**: il ramo testuale della chat è invariato, con fallback automatico in caso di errore

*Dettagli in [CHANGELOG.md](CHANGELOG.md) e [ADR-0001](docs/adr/ADR-0001-vision-mediablock-local-only.md). Bug noto preesistente: "Nuova conversazione" non ripulisce visivamente il widget allegati — in lavorazione.*

### 🔒 Novità v1.15.2 — Security Audit (SSRF, privacy-first, hardening)
- **SSRF**: nuovo classificatore URL (`core/url_validator.py`) che blocca gli endpoint metadati cloud (`169.254.0.0/16`) su tutti i punti di uscita di rete — fetch modelli, chat, adapter MediaWiki/DokuWiki. Ollama locale, host in LAN e Tailscale restano pienamente supportati
- **Privacy-first rafforzata**: il blocco verso il cloud ora copre anche la KB Chat (le conversazioni locali indicizzate non partono più in silenzio); i banner di connessione riflettono la destinazione reale dell'URL invece dell'etichetta della modalità
- **Hardening**: HTML injection nel renderer chat neutralizzata, API key salvate con permessi `0600`, migrazione da PyPDF2 (deprecato) a `pypdf`, dipendenze aggiornate (CVE) e pinnate
- *12 finding analizzati (0 Critical, 4 High, 4 Medium, 4 Low), fix con verifica funzionale e commit atomici. Vedi [CHANGELOG.md](CHANGELOG.md)*

### 🩹 Novità v1.15.1 — Fix installer "bloccato" durante `pip install`

- **Problema**: dopo il merge di `sentence-transformers` (che porta `torch` ~250 MB - 1 GB), gli installer e gli updater apparivano congelati per 5-15 minuti durante il download. L'output di pip veniva redirezionato silenziosamente su un log → schermo immobile → utenti convinti che fosse un blocco
- **Fix**: output pip ora visibile a schermo (con `tee` su Linux/Mac, no redirect su Windows), banner esplicito "ATTESA LUNGA possibile, NON CHIUDERE LA FINESTRA", flag `--prefer-binary` per accelerare l'install, rimosso `--quiet` dagli script di update
- Pulizia generale: gestione errori pip esplicita con codice di ritorno e exit pulito su tutti i 6 script
- Aggiornato `INIZIA-QUI.txt` con nota sui tempi di installazione post v1.15.0
- *Patch UX dedicata, nessuna modifica al codice runtime*

### 🌍 Novità v1.15.0 — Embedding multilingua per RAG (qualità retrieval IT)

- **Sostituito il modello di embedding di default di ChromaDB** (`all-MiniLM-L6-v2`, principalmente inglese) con `intfloat/multilingual-e5-small`, multilingua nativo
- **Risultato**: retrieval significativamente migliore su contenuti italiani — vault Obsidian/LogSeq, wiki MediaWiki/DokuWiki, cartelle locali e Chat-KB epistemica
- **Strategia prefix**: `passage:` per i documenti in indicizzazione, `query:` per le query (richiesto dai modelli e5 per retrieval ottimale)
- **Override via env var** `DEEPAIUG_EMBEDDING_MODEL` per sperimentare con `e5-base`/`e5-large` o altri sentence-transformers
- **Migration automatica**: collection ChromaDB pre-esistenti vengono ricreate al cambio di modello (re-indicizzazione richiesta una volta sola)
- **First-run**: ~118 MB scaricati da HuggingFace al primo avvio, una sola volta
- ⚠️ *Breaking semantico*: utenti esistenti devono cliccare "Indicizza" sui propri vault/wiki e "🔄 Aggiorna KB Chat" per re-indicizzare con il nuovo modello

### 🩹 Novità v1.14.4 — Fix Visibilità Knowledge Base in Sidebar

- **Sezione Knowledge Base di nuovo visibile**: la configurazione di sorgenti wiki + vault era nascosta dentro l'expander "⚙️ Configurazione" (chiuso di default) dalla v1.12.0 e di fatto irraggiungibile a colpo d'occhio
- **Expander dedicato `📚 Knowledge Base (Wiki / Vault)`** aperto di default nella sidebar
- **Caption con elenco sorgenti** (Cartella locale, MediaWiki, DokuWiki, Obsidian Vault, …) mostrata anche quando il toggle è off, per migliorare la discoverability senza dover attivare la KB
- **Nessuna modifica** a routing wiki/vault, gate privacy, logica retrieval — intervento puramente UX

### 🌊 Novità v1.14.3 — Scroll Fix + Typing Indicator *(ultimo rilascio v1.x)*

- **Typing indicator animato**: 3 pallini teal (⬤⬤⬤) con animazione bounce appaiono appena l'utente invia la domanda e spariscono al primo token ricevuto
- **Scroll automatico**: la chat segue la risposta durante lo streaming — nessun salto manuale
- **Cursore `▌`**: visibile durante tutto lo streaming, rimosso a completamento
- **UX familiare**: esperienza analoga a Claude.ai e ChatGPT, riduce la curva di apprendimento
- *Allora era annunciata come l'ultima release del ciclo v1.x; poi sono arrivate la 1.14.4, le 1.15.x e la 1.16.0.*

### 🧠 Novità v1.14.2 — Vault Used Flag + Icona nel Selettore

- **Flag `vault_used`**: le conversazioni condotte con un vault attivo vengono marcate nel JSON
- **Icona 🧠** nel selettore conversazioni: identifica a colpo d'occhio le chat che hanno usato conoscenza da vault
- **Retrocompatibilità completa**: chat pre-v1.14.2 caricate senza crash (default `false`)

### 📚 Novità v1.14.0 — Chat Salvate come Knowledge Base Epistemica

- **Chat KB**: le conversazioni flaggate diventano sorgente RAG consultabile nelle sessioni future
- **Metadati epistemici**: rilevanza (⭐/⭐⭐/⭐⭐⭐), tipo (decisione / insight / memoria_aziendale / riferimento), note libere
- **Boost retrieval** proporzionale alla rilevanza (×1.0 / ×1.15 / ×1.30)
- **Pannello gestione KB** in sidebar: modifica metadati inline, rimozione, statistiche chunk
- **Icone indicatore** nel selettore chat: 📚 / 📚⭐ / 📚⭐⭐
- **Toggle "Usa KB Chat"** con filtro per tipo nel retrieval
- **Collection ChromaDB separata** `deepaiug_chat_kb` — indipendente da wiki e vault
- **23 test** su retrocompatibilità, chunking, indicizzazione, boost e filtro tipo
- **Privacy-first by design**: nessuna chat entra nella KB senza scelta esplicita dell'utente

### 🟣 Novità v1.13.x — Vault Support (F3) + UX Fix

- **Vault Obsidian, LogSeq, Notion Export** selezionabili direttamente dal menu Knowledge Base
- **Riconoscimento automatico** del tipo vault dal percorso inserito
- **Parser nativo .canvas** Obsidian (estrae testo dai nodi del canvas)
- **Aggiornamento incrementale** basato su timestamp file
- **ChromaDB batch fix** — supporto corpus grandi (testato su 808 file / 6693 chunk)
- **Progress bar** in tempo reale durante l'indicizzazione
- **Conferma a 2 step** prima del caricamento conversazioni con vault pesante (≥50 file)
- **Icone vault specifiche** nelle conversazioni salvate: 🧠🟣 Obsidian, 🧠🟤 LogSeq, 🧠⬛ Notion
- **Fix modello nei bottoni socratici** — ogni esplorazione mostra il modello che l'ha generata

### 🏗️ Novità v1.12.0 — Architettura Sidebar

- **Sidebar riorganizzata** in 5 sezioni con ordine fisso
- **⚙️ Configurazione** chiusa di default (`st.expander`) — connessione, modello, parametri, KB
- **💬 Conversazione**, **🗺️ Mappa**, **🧠 Socratica**, **📤 Export** — sempre visibili
- **Banner dinamico**: la versione nel banner segue automaticamente `VERSION`

### 🚀 Novità v1.11.2 — Installer multipiattaforma

- Installazione automatica su **Windows 11**, **Mac** e **Linux**
- Suggerimento modello AI in base alla RAM rilevata
- Progress bar durante i download, log installazione automatico
- Launcher e icona Desktop creati automaticamente
- Nessuna competenza tecnica richiesta

Vedi `installer/INIZIA-QUI.txt` per le istruzioni.

### 🎨 Novità v1.11.1 — Matrix Theme

- **Matrix Theme**: tema visivo completo (sfondo scuro, palette teal/green, glitch H1, scanlines CRT)
- **Matrix rain**: animazione canvas con katakana + hex + simboli matematici
- **Tipografia**: Cinzel (titoli), Exo 2 (contenuti), Share Tech Mono (input/bottoni)
- **Componenti stilizzati**: chat bubbles, bottoni, input, selectbox, metric, scrollbar

### 🎨 Novità v1.11.0 — Branding + UX Polish

- **branding.yaml**: personalizza titolo, icona e banner senza modificare codice
- **Nome modello + timestamp** in output socratici e mappa sessione
- **Mappa collassabile** + bottoni "Rigenera" e "Genera mappa" su conversazioni caricate
- **Fix parser frecce vuote**: nessuna freccia vuota con nessun modello

### 📊 Novità v1.10.0 — Mappa Sessione: attrito sul pensiero (Ligas/Quartarone/Floridi)

### 🧠 Novità v1.9.2 — Prompt Epistemologici Potenziati (Floridi/Eco/Quartarone)

## 🆕 Novità v1.9.1 - UI Polish + Cloud Config + Privacy Granulare 🎨

- **🎨 Chat Bubbles** - Rendering unificato con `markdown-it-py`, colori dark/light professionali
- **☁️ Cloud Models YAML** - File `cloud_models.yaml` per configurare provider e modelli senza toccare il codice
- **🔒 Privacy Granulare** - Icone specifiche (📚 Wiki, 📁 Cartella, 📎 Allegati) + warning cambio provider
- **⚙️ Parametri Collassabili** - System Prompt, Temperature, Max messaggi in expander

### Novità v1.9.0 - Socratic History + Persistence 📋

Tracciamento, visualizzazione e persistenza delle esplorazioni socratiche nelle conversazioni salvate.

### Novità v1.8.0 - UI Socratica Completa 🧠

5 bottoni socratici organizzati in 2 sezioni + toggle modalità (Veloce/Standard/Socratico)

---

## Novità v1.7.x - Remote Servers + Security 🖥️🔐

### Remote Servers YAML
- 3 modalità: fixed, selectable, custom_allowed
- Lista modelli dinamica
- File `remote_servers.yaml` opzionale: una voce per server, Ollama o compatibile con OpenAI (`llama-server`); il menu dei modelli segue il server scelto (dalla 1.20.0)

### Security Settings
- API Keys nascoste per default
- File `security_settings.yaml`

---

## I 5 Bottoni Socratici 🧠

### La Filosofia
> **L'AI produce significato plausibile, ma il SENSO lo costruisce l'umano.**

Ispirato al "capitale semantico" (Floridi/Quartarone).

**Sezione 1 - Analizza la risposta:**

| Bottone | Funzione |
|---------|----------|
| 🔄 Alternative | 3 interpretazioni diverse |
| 🤔 Assunzioni | Cosa si dà per scontato |
| ⚠️ Limiti | Quando non funziona |
| 🎭 Confuta | Avvocato del diavolo |

**Sezione 2 - Sfida la domanda:**

| Bottone | Funzione |
|---------|----------|
| 🪞 Rifletti | Meta-riflessione sulla domanda stessa |

**⚠️ Limiti**
- Identifica quando la risposta NON funziona
- Casi limite ed eccezioni
- Previene applicazioni errate

**Le 4 capacità che DeepAiUG vuole allenare:**
1. **Costruzione di senso** - collegare informazioni
2. **Valutazione semantica** - capire cosa conta
3. **Contestualizzazione** - collocare nel contesto giusto
4. **Resistenza alla plausibilità** - non fidarsi del "suona giusto"

### 🔮 Prossime Feature Socratiche
- **v2.0.0**: Semantic Layer + Knowledge Graph

---

## Novità v1.6.0

### 🌊 Streaming Responses
Le risposte dell'AI ora appaiono **token-by-token in tempo reale**, come in ChatGPT!

**Provider supportati:**
- ✅ **Ollama locale**: Streaming perfetto
- ✅ **Remote host**: Streaming perfetto
- ✅ **Cloud (OpenAI, Anthropic, Google, Custom)**: Streaming (oggi per tutti i provider; l'unica eccezione è il gateway di Annona, sperimentale, che consegna la risposta tutta insieme)

**Footer aggiornato:** 🤖 DeepAiUG by Gilles

---

## Novità v1.5.x

### 📎 File Upload in Chat
Allega file direttamente nella chat, come in ChatGPT/Claude.ai!

| Tipo | Formati | Note |
|------|---------|------|
| 📄 **Documenti** | PDF, TXT, MD, DOCX | Testo estratto e aggiunto al contesto |
| 🖼️ **Immagini** | PNG, JPG, JPEG, GIF, WEBP | Richiede un modello che accetta le immagini: lo dice il server (dalla 1.21.0) |

### 🔐 Privacy-First Protection
Sistema completo per proteggere i tuoi documenti sensibili:

| Protezione | Descrizione |
|------------|-------------|
| 🔒 **Upload bloccato fuori casa** | I file possono essere caricati solo verso destinazioni «in casa»: Ollama locale, Remote host in LAN o Tailscale (dalla 1.16.0 conta la destinazione reale: un Remote host su IP pubblico è bloccato come il cloud) |
| ⚠️ **Privacy Dialog** | Warning automatico quando passi da Local→Cloud con documenti in memoria |
| 📢 **Banner promemoria** | Ricorda che la sessione contiene dati estratti da documenti |

---

## 🏗️ Architettura v1.22.0

```
datapizza-streamlit-interface/
├── app.py                    # ⭐ Entry point principale
├── .streamlit/config.toml    # Tema Streamlit nativo (Matrix)
├── wiki_sources.yaml         # Configurazione sorgenti wiki
├── remote_servers.yaml       # I server di modelli della rete (Ollama, llama-server)
├── cloud_models.yaml         # Config modelli cloud
├── security_settings.yaml    # Impostazioni sicurezza
├── branding.yaml             # Personalizzazione titolo/icona/banner
├── requirements.txt          # Dipendenze pinnate (==)
├── requirements-dev.txt      # pytest, per i test
├── MANUALE_DeepAiUG.md       # Manuale completo (installazione, uso, limiti)
├── NOTICE / LICENSE          # Licenze (MIT; note su rizzo-pii e Annona)
├── installer/                # Installer e updater Linux/Mac/Windows, diagnostica
├── secrets/                  # Chiavi API salvate dalla UI (esclusa da git)
│
├── config/                   # 📁 Configurazione
│   ├── constants.py          # Costanti, WIKI_TYPES, VISION_MODEL_PATTERNS
│   ├── settings.py           # Loader settings, API keys
│   ├── branding.py           # load_branding() + 6 costanti
│   └── hybrid_settings.py    # v1.16.0: lettore della sezione hybrid:
│
├── core/                     # 📁 Logica core
│   ├── llm_client.py         # Factory client LLM
│   ├── conversation.py       # Gestione messaggi
│   ├── persistence.py        # Salvataggio/caricamento (+ kb_metadata v1.14.0)
│   ├── kb_chat_indexer.py    # ⭐ NEW v1.14.0: indicizzazione chat-KB ChromaDB
│   ├── file_processors.py    # Estrazione testo da file
│   ├── url_validator.py      # v1.15.2: classificatore URL (anti-SSRF)
│   ├── egress.py             # v1.16.0: destinazione reale (in casa / fuori casa)
│   ├── pii_client.py         # v1.16.0: client di rizzo-pii
│   ├── pii_guard.py          # v1.16.0: GuardedClient (segnaposto prima del cloud)
│   ├── pii_memory.py         # v1.16.0: valori già tolti, in memoria per la sessione
│   ├── annona_client.py      # v1.16.0: client di Annona
│   └── annona_bridge.py      # v1.16.0: letture e gateway di Annona
│
├── rag/                      # 📁 Sistema RAG
│   ├── models.py             # Document, Chunk
│   ├── chunker.py            # TextChunker intelligente
│   ├── vector_store.py       # ChromaDB + fallback; v1.17.0: un indice per sorgente; v1.18.1: le cartelle degli indici tolti
│   ├── chroma_folders.py     # v1.19.0: la regola per cancellare le cartelle degli indici tolti (KB e KB Chat)
│   ├── index_info.py         # v1.16.3: i dati dell'indice; v1.17.0: i nomi delle raccolte, il menu
│   ├── manager.py            # KnowledgeBaseManager; v1.18.0: update_index, resume_index
│   ├── incremental.py        # v1.18.0: solo i file cambiati, la scrittura a gruppi, la ripresa
│   ├── embeddings.py         # v1.15.0: embedding multilingua e5, scelta del device
│   ├── vault.py              # F3: detect, scan, parse canvas; v1.19.0: i nascosti, le cartelle escluse
│   └── adapters/             # Sorgenti dati
│       ├── base.py           # Classe base degli adapter
│       ├── local_folder.py   # File locali
│       ├── mediawiki.py      # API MediaWiki
│       └── dokuwiki.py       # DokuWiki
│
├── knowledge_base/           # 📁 Dati KB (generato a runtime)
│   ├── vectorstore/          # ChromaDB wiki/vault: una raccolta per sorgente (v1.17.0)
│   ├── active_index.json     # v1.17.0: l'indice in uso
│   ├── chat_kb_vectorstore/  # ⭐ NEW v1.14.0: ChromaDB chat-KB
│   └── chat_kb_meta.json     # ⭐ NEW v1.14.0: timestamp ultima indicizzazione
│
├── export/                   # 📁 Sistema export
│   └── exporters.py          # MD, JSON, TXT, PDF, ZIP
│
├── tests/                    # 📁 Test suite (pytest, servizi simulati)
│   ├── conftest.py, fakes_http.py
│   └── test_*.py             # 40 file: KB Chat, persistenza, egress, rizzo-pii, Annona, chat…
│
├── docs/                     # 📁 Documentazione
│   ├── SPEC_v1.16.0_hybrid.md     # SPEC dell'ambiente ibrido
│   ├── AUDIT_pre_v1.16.0.md       # Audit prima della 1.16.0
│   ├── adr/                       # Decisioni (ADR-0001 Vision local-only)
│   └── manuale_utente_kb_chat.md  # Guida utente KB Chat (v1.14.0)
│
└── ui/                       # 📁 Interfaccia utente
    ├── styles.py             # CSS
    ├── style.py              # Matrix Theme (CSS + rain animation)
    ├── chat.py               # Rendering chat
    ├── file_upload.py        # Widget upload file
    ├── privacy_warning.py    # Dialog privacy
    ├── conversation_reset.py # v1.16.1: azzeramento unico («Nuova» e «Reset e usa Cloud»)
    ├── socratic/             # 🧠 Modulo socratico
    │   ├── prompts.py        # Template prompt
    │   ├── buttons.py        # Bottoni UI + registrazione esplorazioni
    │   ├── history.py        # SocraticExploration + SocraticHistory
    │   ├── history_widget.py # Widget sidebar storico
    │   └── session_map.py    # SessionMap + SessionMapAnalyzer (F2)
    └── sidebar/
        ├── llm_config.py
        ├── loaded_models.py  # I modelli in memoria sul server e lo sgancio (v1.22.0)
        ├── knowledge_base.py
        ├── conversations.py
        ├── export_ui.py
        ├── session_map_widget.py  # Widget mappa sessione (F2)
        ├── annona_panel.py        # v1.16.0: sezione «🧭 Annona»
        └── kb_panel.py            # ⭐ NEW v1.14.0: pannello gestione KB Chat
```

---

## 🚀 Quick Start

### Prerequisiti

```bash
# Python 3.10+ (gli installer usano 3.12)
python --version

# Ollama (per modelli locali)
ollama --version
ollama list  # verifica modelli installati
```

---

## 🔍 Come scegliere il modello giusto per il tuo hardware

Uno degli ostacoli più comuni nell'adottare un'AI locale è capire **quale modello scaricare** senza sprecare tempo e spazio su modelli incompatibili con il proprio hardware.

Ti consigliamo di usare **[llmfit](https://github.com/AlexsJones/llmfit)** — uno strumento open source che analizza CPU, RAM e VRAM della tua macchina e ti mostra quali modelli LLM sono compatibili, con score, token/s stimati e quantizzazione ottimale.

### Installazione rapida (Linux/macOS)

```bash
curl -fsSL https://llmfit.axjns.dev/install.sh | sh
```

> ⚠️ È un singolo binario Rust — nessun ambiente virtuale, nessun conflitto con i tuoi venv Python esistenti.

### Utilizzo base

```bash
# Interfaccia TUI interattiva
llmfit

# Output tabellare (consigliato su VM o server)
llmfit --cli

# Solo i modelli perfettamente compatibili
llmfit fit --perfect -n 10

# Se hai una GPU ma llmfit non la rileva (VM, Jetson, ecc.)
llmfit --memory=8G --cli
```

### Guida rapida alla scelta del modello per DeepAiUG

| VRAM disponibile | Modelli consigliati per iniziare | Note |
|---|---|---|
| **< 4 GB** | `llama3.2:3b`, `qwen3:0.6b`, `qwen3.5:0.8b` | Inferenza CPU o ibrida |
| **4 GB** | `llama3.2:3b`, `qwen3.5:2b`, `ministral-3b` | GPU pura, ottima velocità |
| **8 GB** | `llama3.1:8b`, `qwen3.5:4b`, `gemma3:4b` | Sweet spot qualità/velocità |
| **16 GB+** | `qwen2.5-coder:7b`, `llama3.1:latest`, `deepseek-v2-lite` | Modelli capaci per uso professionale |
| **24 GB+** | `qwen3.5:4b`+ modelli 14-30B | Qualità paragonabile ai cloud |

> 💡 I pulsanti Socratici di DeepAiUG sono stati calibrati e testati su `llama3.2:3b` — è il punto di partenza consigliato per chi ha hardware limitato.

---

## 🔧 Installazione avanzata (sviluppatori)

### Metodo 1: Installer (da repo clonata)

Gli script `install.sh` e `install.bat` nella root rimandano soltanto agli installer veri, che stanno in `installer/`.

#### Linux / Mac
```bash
git clone https://github.com/EnzoGitHub27/datapizza-streamlit-interface.git
cd datapizza-streamlit-interface/installer
bash installa_deepaiug_linux.sh   # su Mac: bash installa_deepaiug_mac.sh
```

#### Windows
Tasto destro su `installer\INSTALLA_DeepAiUG.bat` → «Esegui come amministratore».

Gli installer mettono l'app in `~/DeepAiUG` (scaricando lo ZIP del ramo `main`), creano il venv, installano Ollama se manca e propongono un modello in base alla RAM. Dettagli nel Capitolo 3 di [MANUALE_DeepAiUG.md](MANUALE_DeepAiUG.md).

---

### Metodo 2: Installazione manuale (come fanno gli installer)

#### 1. Clona il repository
```bash
git clone https://github.com/EnzoGitHub27/datapizza-streamlit-interface.git
cd datapizza-streamlit-interface
```

#### 2. Crea un ambiente virtuale (Python 3.10 o più recente)
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# oppure
venv\Scripts\activate  # Windows
```

#### 3. Installa le dipendenze nell'ordine corretto
```bash
# 3.1 - Datapizza AI (PRIMA di requirements.txt: i client ne dipendono)
pip install datapizza-ai

# 3.2 - Tutto il resto, con le versioni fissate
pip install -r requirements.txt --prefer-binary

# 3.3 - Facoltativo: solo se usi Anthropic o Google (non sono in requirements.txt)
pip install datapizza-ai-clients-anthropic datapizza-ai-clients-google
```

`sentence-transformers` porta con sé `torch` (centinaia di MB): l'installazione può durare diversi minuti.

#### 4. Per i test (sviluppatori)
```bash
pip install -r requirements-dev.txt
python -m pytest
```

> **Poetry non è un percorso supportato**: `pyproject.toml` non elenca tutte le dipendenze (mancano chromadb, sentence-transformers, pypdf, mwclient, dokuwiki, reportlab, python-docx, Pillow). Usa `requirements.txt`.

---

## ▶️ Avvio

```bash
streamlit run app.py
```

---

## 🔧 Configurazione API Keys

### Opzione A: File .env
```env
OPENAI_API_KEY=sk-your-openai-key-here
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here
GOOGLE_API_KEY=your-google-gemini-key-here
```

### Opzione B: File secrets
```bash
mkdir -p secrets
echo "sk-your-key" > secrets/openai_key.txt
```

### Opzione C: Interfaccia Web
Puoi inserire le API keys direttamente dall'interfaccia Streamlit!

---

## 📚 Knowledge Base RAG

### Sorgenti Supportate

| Tipo | Descrizione | Pacchetto |
|------|-------------|-----------|
| 📁 **Cartella Locale** | File MD, TXT, HTML, PDF | - |
| 🟣 **Vault Obsidian** | Note .md + Canvas, riconoscimento automatico | - |
| 🟤 **Vault LogSeq** | Note .md e .org, esclusi file di backup | - |
| ⬛ **Notion Export** | Cartelle export Notion in formato MD | - |
| 🌐 **MediaWiki** | Wikipedia-like wikis | `mwclient` |
| 📘 **DokuWiki** | Wiki per documentazione | `dokuwiki` |

### Privacy Mode 🔒

Quando la Knowledge Base (o la KB Chat) è attiva:
- ☁️ **Le destinazioni «fuori casa» sono BLOCCATE**: i provider cloud e, dalla 1.16.0, un Remote host su IP pubblico
- 💻 Restano permessi **Ollama locale** e i **Remote host in LAN o Tailscale**
- 🔒 I tuoi documenti **non escono dalla tua rete** (con un Remote host in LAN escono dal computer, ma restano in casa)

---

## 🔧 Modelli Ollama Consigliati

```bash
# Modelli generali
ollama pull llama3.2
ollama pull mistral
ollama pull qwen2.5

# Modelli per coding
ollama pull qwen2.5-coder

# Modelli multimodali (per immagini)
ollama pull llava
ollama pull granite3.2-vision
```

Gli embedding della Knowledge Base **non usano Ollama**: li calcola `sentence-transformers` con `intfloat/multilingual-e5-small` (~118 MB, scaricato da HuggingFace al primo uso).

---

## 📋 Dipendenze

L'elenco esatto, con le versioni fissate (`==`), è in [requirements.txt](requirements.txt): Streamlit 1.53.1, `datapizza-ai` e `datapizza-ai-clients-openai-like`, ChromaDB, `sentence-transformers`, `pypdf`, `mwclient`, `dokuwiki`, `python-docx`, Pillow, `reportlab`. Anthropic e Google richiedono in più `datapizza-ai-clients-anthropic` e `datapizza-ai-clients-google`.

---

## 🗺️ Roadmap

Vedi [ROADMAP.md](ROADMAP.md) per il piano completo.

| Versione | Feature | Stato |
|----------|---------|-------|
| v1.16.0 | 🛡️ Ambiente ibrido — rizzo-pii prima del cloud, letture di Annona, destinazione reale (opzionale, spento per default) | ✅ |
| v1.15.4 | 🧩 Correzioni — blocchi di codice copiati interi, «Elimina» pulisce la KB Chat, file LICENSE, manuale allineato | ✅ |
| v1.15.3 | 👁️ Vision local-only — immagini allegate inviate ai modelli vision (LLaVA/Moondream), mai su cloud | ✅ |
| v1.15.2 | 🔒 Security Audit — SSRF, cloud-block esteso a KB Chat, banner onesti, hardening | ✅ |
| v1.15.1 | 🩹 Fix installer/updater "bloccato" durante pip install (output visibile a schermo) | ✅ |
| v1.15.0 | 🌍 Embedding multilingua e5-small per RAG (qualità retrieval IT) | ✅ |
| v1.14.4 | 🩹 Fix visibilità Knowledge Base sidebar + icone installer Linux/Win/Mac (SPEC in `docs/`) | ✅ |
| v1.14.3 | 🌊 Scroll fix + Typing indicator animato | ✅ |
| v1.14.2 | 🧠 vault_used flag + icona nel selettore conversazioni | ✅ |
| v1.14.1 | 🔧 UX fix KB Chat (ordine, caption, bulk-flag, warning) | ✅ |
| v1.14.0 | 📚 Chat salvate come Knowledge Base epistemica | ✅ |
| v1.13.9 | 🔧 Fix modello per esplorazione socratica specifica | ✅ |
| v1.13.8 | 🔧 Fix nome modello nei bottoni socratici | ✅ |
| v1.13.7 | 🧠 Conferma caricamento vault + icone vault in conversazioni | ✅ |
| v1.13.6 | 🔧 Fix progress callback + stima tempo caricamento | ✅ |
| v1.13.5 | 🟣 Warning + progress bar caricamento conversazioni vault | ✅ |
| v1.13.4 | 🔧 ChromaDB batch fix + progress bar indicizzazione | ✅ |
| v1.13.3 | 🟣 Banner vault rilevato coerente | ✅ |
| v1.13.2 | 🟣 Vault nel dropdown YAML | ✅ |
| v1.13.1 | 🟣 Vault nel dropdown custom | ✅ |
| v1.13.0 | 🟣 F3 Vault Support — Obsidian, LogSeq, Notion | ✅ |
| v1.12.0 | 🏗️ Architettura Sidebar — configurazione separata | ✅ |
| v1.11.2 | 🚀 Installer multipiattaforma Windows/Mac/Linux | ✅ |
| v1.11.1 | 🎨 Matrix Theme | ✅ |
| v1.11.0 | 🎨 Branding + UX Polish + Bug Fix parser | ✅ |
| v1.10.0 | 📊 Mappa Sessione — Attrito sul pensiero | ✅ |
| v1.9.1 | 🎨 UI Polish + ☁️ Cloud Config + 🔒 Privacy Granulare | ✅ |
| v1.9.0 | 📋 Socratic History + Persistence | ✅ |
| v1.8.0 | 🧠 UI Socratica Completa (5 bottoni + Toggle) | ✅ |
| v1.7.1 | 🖥️ Remote YAML + 🔐 Security | ✅ |
| v2.0.0 | Semantic Layer + Knowledge Graph | 🎯 |

---

## 🤝 Contributing

Contribuzioni benvenute! Vedi [CONTRIBUTING.md](CONTRIBUTING.md).

1. Fork del repository
2. Crea un branch (`git checkout -b feature/nuova-feature`)
3. Commit (`git commit -m 'feat: aggiungi nuova feature'`)
4. Push (`git push origin feature/nuova-feature`)
5. Apri una Pull Request

---

## 📜 License

MIT License - vedi [LICENSE](LICENSE)

---

## 👥 Credits

- **DeepAiUG** - Community italiana AI
- **Datapizza** - Framework LLM
- **Streamlit** - UI Framework

---

## 📞 Contatti

- 🌐 [DeepAiUG](https://deepaiug.it)
- 💬 Issues su GitHub
- 📧 info@deepaiug.it

---

*Made with ❤️ by Gilles - DeepAiUG*
