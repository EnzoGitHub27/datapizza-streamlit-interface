# 📝 CHANGELOG

Tutte le modifiche significative al progetto sono documentate in questo file.

Il formato è basato su [Keep a Changelog](https://keepachangelog.com/it/1.0.0/),
e il progetto aderisce a [Semantic Versioning](https://semver.org/lang/it/).

---
## [Unreleased]

---
## [1.22.0] — 2026-12-10

I modelli in memoria sul server e lo sgancio, le immagini dall'elenco di Ollama (giro 20). Un server di modelli tiene il modello in memoria dopo la domanda, e finché è lì occupa la scheda. Dall'app non si vedeva: per sapere se un modello era già caricato, o per liberare la scheda prima di usarne un altro, bisognava andare sulla macchina. E quando due server si dividono la stessa scheda (Ollama e un `llama-server` sulla stessa workstation), una domanda a uno mentre l'altro ha un modello caricato li mette tutti e due in memoria insieme.

> **Vale per «Local (Ollama)» e «Remote host». Per i fornitori cloud non cambia niente:** nessun riquadro, nessuna richiesta in più.

> **Lo stato si chiede con un pulsante.** Niente richieste a ogni ridisegno della pagina, niente aggiornamento a tempo: il riquadro dice a che ora risale quello che mostra.

### Aggiunto
- **Il riquadro «💾 In memoria sul server»**, sotto il menu «Modello» (`core/llm_client.py`: `fetch_loaded_models`; `ui/sidebar/loaded_models.py`, nuovo):
  - a **Ollama** l'app chiede `/api/ps`: per ogni modello il nome, quanto occupa sulla scheda (`size_vram`, in GB) e quando Ollama lo scarica da solo (`expires_at`): «🟢 `llama3.2:latest` · 6,0 GB sulla scheda · si scarica da solo alle 13:32 (fra 4 min) · **il modello scelto**»
  - a un **`llama-server` a più modelli** legge lo stato da `/v1/models` (`status.value`): `loaded` e `loading` sono «in memoria»; `sleeping` e `unloaded` non occupano la scheda e non contano. Quanta memoria occupa il `llama-server` non lo dice, e l'app non lo inventa
  - un server compatibile con OpenAI che nell'elenco non scrive lo stato: «Il server non lo dice.», che è diverso da «Nessun modello in memoria.»
  - il modello scelto nel menu, se è in memoria, si riconosce (🟢 e «il modello scelto»)
  - che server è lo sa già l'elenco dei modelli; se l'elenco non è stato chiesto, l'app prova `/api/ps` e poi `/v1/models`
- **Quando si chiede:** con «🔄 Aggiorna modelli» (in Local: «🔄 Aggiorna») e con «🔄 Aggiorna stato», nel riquadro. In fondo: «Stato delle 13:27:03: non è in diretta.»
- **«Scarica dalla memoria»** accanto a ogni modello in memoria (`unload_model`): a Ollama `POST /api/generate` con `keep_alive` 0, al `llama-server` `POST /models/unload`. Non chiede conferma, perché il modello si ricarica da solo alla domanda dopo. Sotto, la riga: «Se qualcun altro lo sta usando, la sua risposta si interrompe.» Dopo lo sgancio l'app rilegge lo stato e dice com'è andata: «✅ `…` scaricato dalla memoria.», oppure il perché in una riga (server spento, chiave rifiutata, un server che non conosce il comando). L'app sa solo scaricare dalla memoria: non carica un modello in anticipo e non cancella file
- **L'altra voce della stessa macchina.** Se in `remote_servers.yaml` c'è un'altra voce con lo stesso `host` e un'altra porta, quando si chiede lo stato l'app lo chiede anche a lei (una richiesta in più, 3 secondi al massimo) e il riquadro lo dice: «⚠️ Sulla stessa macchina, «Ollama · P6000» ha in memoria `llama3.2:latest` (6,0 GB)», con lo stesso pulsante per scaricarlo. Nessun campo nuovo nel file. Se quella voce è spenta: una riga, senza errori rossi. È un avviso: la domanda non viene bloccata. In «Local» e con un indirizzo scritto a mano non c'è
- **«🖼️ legge le immagini»**, una riga piccola sotto il menu «Modello», quando il server l'ha già detto: lo si sa prima di allegare un'immagine. Niente se il modello non le legge o se non si sa. Niente anche per un modello che dichiara `vision` ma non `completion` (un modello di embedding come `embeddinggemma-2`): è solo la riga, la risposta sulle immagini per l'invio non cambia. Le voci del menu e le chiavi dei widget non cambiano
- La chiave del campo «API Key (opzionale)» e il blocco di sicurezza sugli indirizzi valgono per lo stato e per lo sgancio, come per l'elenco

### Cambiato
- **Le immagini: Ollama lo dice già nell'elenco.** Gli Ollama di oggi scrivono `capabilities` per ogni modello in `/api/tags`: quando c'è, la risposta viene da lì (serve `vision`), senza la richiesta a `/api/show` della 1.21.0. `/api/show` resta per un Ollama che nell'elenco non lo dà. Le tre risposte (sì, no, non si sa) e la regola «vale il server, anche contro il nome» non cambiano; le immagini continuano a partire solo verso una destinazione in casa
- **In «Local (Ollama)» l'elenco dei modelli si chiede via HTTP** a `/api/tags` del Base URL (`fetch_local_models`), con `ollama list` come ripiego se la richiesta non riesce. L'elenco e l'ordine sono gli stessi di `ollama list` (controllato sul portatile: 33 modelli, stesso ordine)
- **In «Local» il menu «Modello» c'è già all'apertura della pagina.** Fino alla 1.21.0 non compariva: l'app apriva la sessione con un elenco vuoto, e con quello già presente l'elenco vero non arrivava mai al menu, che restava il campo di testo con `llama3.2` fino al primo «🔄 Aggiorna». Ora l'elenco si chiede una volta per sessione, poi solo con il pulsante (prima `ollama list` partiva a ogni ridisegno, senza che il risultato servisse). **Che cosa si vede di diverso:** all'apertura è già scelto un modello dell'elenco, non più `llama3.2` scritto nel campo
- **Senza una scelta tua, il menu «Modello» parte dal primo modello che risponde alle domande** (`first_chat_index`): il primo che in `/api/tags` dichiara `completion`, non un modello di embedding che Ollama mette in cima. Vale per «Local» e per un Ollama in «Remote host». L'elenco e l'ordine non cambiano: i modelli di embedding restano nel menu, al loro posto. Una scelta già fatta non viene toccata: né al ridisegno, né con «Aggiorna», né cambiando server e tornando. Se l'elenco non porta `capabilities` (un Ollama vecchio, `ollama list`, un server compatibile con OpenAI) o nessun modello dichiara `completion`, resta il primo
- Versione 1.22.0 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta il riquadro

### Limiti
- **Lo stato non è in diretta.** È quello dell'ora scritta nel riquadro: dopo una domanda resta com'era finché non premi «🔄 Aggiorna stato» o «🔄 Aggiorna modelli»
- **Il `llama-server` non dice i GB:** per i suoi modelli il riquadro dice solo che sono in memoria. Con Ollama i GB e la scadenza ci sono
- **Lo sgancio interrompe chi sta usando il modello.** Il server non dice se qualcuno lo sta usando in quel momento, e l'app non chiede conferma: lo dice la riga sotto il pulsante
- **Chi è nella rete di casa poteva già farlo dal server:** scaricare un modello dalla memoria è una richiesta che Ollama e il `llama-server` accettano da chiunque li raggiunga (o da chi ha la chiave, se c'è). L'app non aggiunge un permesso: mette un pulsante
- **Subito dopo lo sgancio un `llama-server` può dire ancora «loaded» per un attimo** (visto sulla workstation, 10/12/2026): l'app rilegge lo stato dopo 1 e dopo 2 secondi prima di scrivere «risulta ancora in memoria». In quel caso la pagina resta ferma fino a 3 secondi
- **«Stessa macchina» vale solo per due voci con lo stesso indirizzo scritto uguale** nel campo `host`: una voce con l'indirizzo IP e una con il nome di rete della stessa macchina non si riconoscono come sorelle
- **La chiave del campo «API Key» non viene mandata alla voce sorella:** è quella del server scelto. Se la sorella chiede una chiave risulta «non risponde», e da lì non si scarica
- **Il menu può partire da un modello che non risponde quando il server non dice chi risponde:** con un elenco senza `capabilities` (un Ollama vecchio, il ripiego su `ollama list`) il menu parte dal primo, che può essere un modello di embedding. Va scelto dal menu
- **Con un server che non risponde** «🔄 Aggiorna stato» tiene ferma la pagina fino a 5 secondi (più 3 per la voce sorella); all'apertura, «Local» con un Ollama che non risponde fino a 5 secondi, una volta
- **Caricare un modello in anticipo, scaricare o cancellare i file dei modelli:** l'app non lo fa
- **Il testo del ragionamento continua a non vedersi:** è per un'altra versione

### Test
- `tests/test_loaded_models.py` (124), con la sessione finta di `tests/fakes_http.py`: `/api/ps` con uno, due e nessun modello, e con i campi che mancano; `/v1/models` con `loaded`, `loading`, `sleeping` e `unloaded`; un server senza `status` (non si sa); `args` e `preset` che non escono dalla funzione, non vengono stampati e non finiscono nella sessione; il tipo di server noto e non noto; lo sgancio riuscito e fallito sui due tipi di server, con il comando e il corpo giusti; il server che dice ancora «loaded» per un attimo; la chiave mandata al server scelto e non alla voce sorella; l'indirizzo bloccato; il cloud senza riquadro e senza richieste; nessuna richiesta di stato a un ridisegno senza pulsante; la voce sorella trovata dallo stesso host, con un modello, spenta e assente, e mai con un indirizzo scritto a mano; `capabilities` in `/api/tags` con e senza `vision`, e l'elenco senza `capabilities` che passa da `/api/show`; «Local» via HTTP, il ripiego su `ollama list`, l'elenco all'apertura con la sessione che parte vuota; la riga «🖼️» che non cambia le voci del menu né le chiavi; il menu che parte dal primo modello con `completion` (Local e Remote host), dal primo senza `capabilities` o senza nessun `completion`; la scelta dell'utente che resiste a ridisegno, «Aggiorna» e cambio di server; la riga «🖼️» assente per un embedding con `vision`
- `tests/test_remote_models.py`: due confronti dell'elenco ora si aspettano anche il campo «chat» (chi dichiara `completion`)
- `tests/conftest.py`: una protezione in più, accanto a quella dei file aperti (non toccata): nessun test chiede a un server vero l'elenco di «Local», lo stato della memoria o lo sgancio
- La suite: 766 test, verdi con il limite di 1024 file aperti

### Documentazione
- Manuale (intestazione; Cap. 12.1, 12.2, 12.5 nuovo, 13.1; Appendice A e B), README (novità, `loaded_models.py`, i file di test sono 40), `ROADMAP.md` (la 1.22.0)

---
## [1.21.0] — 2026-12-09

La riga durante il caricamento, e le immagini chieste al server (giro 19). Sono due dei limiti scritti nella 1.20.0. Con un modello da caricare la chat mostrava solo i tre pallini, anche per un minuto, senza dire niente. E se un modello accetta le immagini l'app lo decideva dal nome, con un elenco di undici nomi (LLaVA, Moondream, Granite Vision…): un modello come `gemma4:26b-a4b` o `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M`, che le immagini le accetta, se le vedeva scartare.

> **Le immagini partono sempre e solo verso una destinazione in casa** (Ollama locale, server in LAN o Tailscale): questo non cambia. Cambia come l'app riconosce il modello, non dove le immagini possono andare.

> **Per i fornitori cloud non cambia niente:** nessuna riga nuova, nessuna richiesta in più.

### Aggiunto
- **Una riga accanto ai pallini quando la prima risposta tarda** (`ui/chat.py`, `ui/styles.py`). Con «Local (Ollama)» e «Remote host», se dopo dieci secondi la risposta non è cominciata, accanto ai tre pallini compare: «Il server potrebbe stare caricando il modello: la prima risposta può chiedere anche un minuto.» Sparisce con i pallini, al primo testo. Prima dei dieci secondi non si vede niente di nuovo. La riga è già nella pagina, nascosta, e la fa comparire il foglio di stile: mentre aspetta la risposta l'app non può ridisegnare niente. Il tempo massimo d'attesa e i tentativi del client non cambiano
- **Se un modello accetta le immagini lo dice il server** (`core/llm_client.py`: `fetch_model_vision`, e `fetch_remote_models` che ora torna anche «vision»; `ui/file_upload.py`: `images_verdict`):
  - un server compatibile con OpenAI (`llama-server` di llama.cpp) lo scrive in `/v1/models`, nel campo `architecture.input_modalities` di ogni modello: l'app lo legge dalla stessa risposta che dà già i nomi, con «🔄 Aggiorna modelli». Nessuna richiesta in più
  - a Ollama, in «Remote host» e in «Local», l'app lo chiede con `/api/show` (campo `capabilities`: serve `vision`): una richiesta per il modello scelto, la prima volta che c'è un'immagine da mandare, non una per ogni modello dell'elenco
- **La risposta si ricorda per server e per modello**, finché la pagina è aperta: nessuna richiesta a ogni ridisegno. «🔄 Aggiorna modelli» (in Local: «🔄 Aggiorna») la rinfresca. Cambiando server o modello non resta quella di prima
- La chiave del campo «API Key (opzionale)» e il blocco di sicurezza sugli indirizzi valgono anche per `/api/show`, come per l'elenco

### Cambiato
- **Con sì o con no vale il server, anche contro il nome.** Un modello che si chiama `llava` ma a cui il server dice no non riceve le immagini; un modello con un nome qualsiasi a cui il server dice sì le riceve
- **Quando il server non lo dice, decide il nome, come prima** (`VISION_MODEL_PATTERNS`, non cambiato): un Ollama vecchio senza `capabilities`, un server spento o che risponde con un errore, una voce di `/v1/models` senza `architecture`, un `llama-server` a cui l'elenco non è stato ancora chiesto
- **L'avviso dice chi l'ha detto.** Se il server dice no: «⚠️ **Immagini rilevate** ma il modello `…` non supporta Vision: lo dice il server.» Se il server non lo dice e il nome non è fra quelli riconosciuti: «⚠️ **Immagini rilevate**, ma non risulta che il modello `…` supporti Vision: il server non lo dice, e il nome non è fra quelli riconosciuti…», con l'invito a premere «🔄 Aggiorna»
- **Al momento dell'invio le immagini non partono mai verso una destinazione fuori casa**, qualunque cosa dica il server (`app.py`). Già prima il riquadro degli allegati fuori casa era disabilitato, quindi un'immagine non poteva restare in attesa; ora il controllo c'è anche nel punto da cui la domanda parte
- La riga dell'attesa ha il suo colore (il verde chiaro del tema), non quello del tema di Streamlit: l'app tiene il fondale scuro anche con il tema chiaro, e un testo scuro non si leggerebbe
- Versione 1.21.0 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta le immagini e la riga

### Limiti
- **La riga non sa che cosa fa il server.** Compare dopo dieci secondi senza risposta, qualunque sia il motivo: un modello che si carica, ma anche un modello che ragiona a lungo o un server occupato da un'altra richiesta. Per questo dice «potrebbe». Non mostra quanto manca
- **Il server dice se il modello accetta le immagini, non se le legge bene.** Provato il 09/12/2026 con un'immagine fatta apposta (una scritta e due forme colorate), una prova per modello: hanno risposto giusto Qwen4 35B, Gemma 4 12B, Inkling 2 Mini e Nemotron 3.5 Bolt su un `llama-server`, Gemma 4 26B su un altro `llama-server` e su Ollama. Con immagini più difficili non l'ho provato
- **Un `llama-server` a cui non hai chiesto l'elenco:** se scrivi il nome del modello a mano senza premere «🔄 Aggiorna modelli», l'app non sa che server è, prova con `/api/show`, non ottiene risposta e decide dal nome. Premuto il pulsante, lo sa
- **Un server spento al momento della domanda resta «non si sa»** finché non premi «🔄 Aggiorna»: l'app non richiede da sola. Con un server che non risponde la pagina può restare ferma fino a 5 secondi, una volta per server e modello
- **Audio e video:** alcuni modelli li dichiarano (`audio`, `video`). L'app guarda solo `image`, e gli allegati restano documenti e immagini
- **Con il gateway di Annona** la risposta non arriva in streaming e i pallini non ci sono: lì la riga non compare
- **Il testo del ragionamento continua a non vedersi** (limite della 1.20.0): è per un'altra versione
- **Il tema chiaro di Streamlit non è un tema dell'app:** il fondale resta scuro e molti testi si leggono male. Era già così; la riga nuova si legge in tutti e due i casi

### Test
- `tests/test_vision_from_server.py` (52), con la sessione finta di `tests/fakes_http.py`: l'HTML dei pallini con la riga per Local e Remote host e senza per il cloud; il foglio di stile che la tiene nascosta per dieci secondi; l'app che passa ai pallini il tipo di connessione; un server OpenAI che dichiara `image`, uno che non lo dichiara, una voce senza `architecture` o con un `architecture` che non si legge; Ollama con e senza `vision`; `/api/show` che dà errore, non risponde o non si legge (vale il nome); il server che dice no a un nome dell'elenco e sì a un nome sconosciuto; una richiesta sola per due ridisegni, anche quando la risposta è «non si sa»; «Aggiorna modelli» e «Aggiorna» che richiedono; il cambio di server, e la risposta di un server che non segue a un altro; la chiave mandata; l'indirizzo bloccato; il cloud a cui non si chiede niente; l'app intera che verso un indirizzo pubblico manda solo il testo anche con un'immagine in attesa e un server che direbbe sì; il riquadro degli allegati nei tre casi, con i due avvisi; nessuna richiesta senza immagini
- `tests/test_remote_models.py` (44): **il test che nella 1.20.0 fissava il limite delle immagini è cambiato.** Dal nome quei tre modelli restano non riconosciuti, ma ora il test verifica che lo dica il server. Due test dell'elenco ora si aspettano anche il campo «vision»
- La suite: 642 test, verdi con il limite di 1024 file aperti

### Documentazione
- Manuale (intestazione; Cap. 11.2, 12.2, 13.1 riscritto sui modelli Vision; Appendice A e B), README (novità, i file di test sono 39), `ROADMAP.md` (la 1.21.0; i file di test erano fermi a 36)

---
## [1.20.0] — 2026-12-09

Il menu dei modelli anche per un server che non è Ollama (giro 18). «Remote host» parla da sempre il protocollo di OpenAI, quindi la chat funzionava già con un `llama-server` di llama.cpp: bastava scrivere a mano il nome del modello. Ma l'elenco dei modelli l'app lo chiedeva solo a Ollama: con un altro server «🔄 Aggiorna modelli» non trovava niente, senza dire perché, e un nome come `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M` andava scritto lettera per lettera.

> **Con Ollama non cambia niente:** stessa richiesta, stesso elenco, nessuna richiesta in più. E in `remote_servers.yaml` non serve un campo nuovo: l'app capisce da sola che server ha davanti, basta una voce con l'indirizzo e la porta.

> **Il tuo `remote_servers.yaml` resta com'è:** gli aggiornamenti non lo toccano. Le voci nuove della repo sono un esempio da copiare.

### Aggiunto
- **«🔄 Aggiorna modelli» chiede l'elenco anche a un server compatibile con OpenAI** (`core/llm_client.py`: `fetch_remote_models`, `get_remote_models`). Prima chiede `/api/tags`, come sempre; se il server non è Ollama (risponde 404, un altro codice, o qualcosa che non è l'elenco di Ollama) chiede `/v1/models` e prende i nomi dal campo `id`. Il menu «Modello», il numero accanto e la scelta che resta dopo un altro «Aggiorna» sono quelli di prima. Provato con il `llama-server` di llama.cpp a più modelli (tre modelli GGUF, porta 8080) e con l'Ollama della stessa macchina
- **Se l'elenco non arriva, la sidebar dice perché**, in una riga sotto il pulsante: «Elenco dei modelli non disponibile: 192.168.1.21:8099 non ha risposto entro 10 secondi. Scrivi il nome del modello a mano.» Distingue il server che non risponde (spento o indirizzo sbagliato), il tempo scaduto, la chiave rifiutata o mancante (401, 403), l'indirizzo bloccato, la risposta che non si legge e il server che risponde senza modelli. Prima il motivo finiva solo nel terminale. Il campo «Modello» resta da scrivere a mano, come prima
- **La chiave del campo «API Key (opzionale)» parte anche con la richiesta dell'elenco** («Authorization: Bearer …»). Prima l'elenco non la mandava: con un server protetto da chiave la chat funzionava e il menu no
- **`remote_servers.yaml` con cinque server veri come esempio**, al posto della «Proxmox P6000»: due macchine, ciascuna con Ollama (porta 11434) e con un `llama-server` a più modelli (porta 8080), più un Jetson. Sono i server della mia rete di casa: gli indirizzi vanno cambiati con i propri. Nel menu «Server» si passa da uno all'altro senza scrivere indirizzi né porte. I commenti del file sono riscritti per chi lo apre la prima volta: a che cosa serve, i due tipi di server, che cosa vuol dire ogni campo, come si aggiunge un server
- **`examples/llama-server/`**: il preset e il servizio di systemd di un `llama-server` a più modelli, quelli in uso sulla mia workstation, con un `LEGGIMI.md` (a che cosa serve, i tre comandi per accenderlo, la porta aperta solo alla rete di casa)
- Commenti per chi apre il file la prima volta anche in `cloud_models.yaml` e `wiki_sources.yaml` (solo commenti)

### Cambiato
- **Il menu dei modelli segue il server scelto** (`ui/sidebar/llm_config.py`). Fino alla 1.19.1, cambiando server senza premere «Aggiorna modelli», il menu restava quello del server di prima, e un nome di Ollama poteva partire verso un altro server. Ora ogni server ha il suo elenco: scegliendone uno non ancora interrogato il menu non c'è, e una riga dice «👆 Premi «🔄 Aggiorna modelli» per vedere i modelli di questo server.»; tornando a un server già interrogato nella stessa sessione si ritrovano l'elenco e il modello scelto lì, senza premere di nuovo. Lo stesso per il nome scritto a mano e per la riga di un elenco non arrivato. L'app non chiede l'elenco da sola quando si cambia server: con un server spento la pagina resterebbe ferma fino a 10 secondi a ogni scelta
- **Il menu «Server» parte dal `default_server`** anche nelle modalità `selectable` e `custom_allowed`: prima partiva sempre dalla prima voce del file, e `default_server` valeva solo in `fixed`
- Il campo «Host» di «Inserisci manualmente» propone `http://192.168.1.100:11434/v1`, un indirizzo d'esempio (prima quello di una mia macchina che non c'è più)
- **Il campo «Modello» di «Remote host», quando si scrive a mano, parte vuoto**, con il suggerimento «scrivi qui il nome» (prima proponeva `llama3.2`, che su un `llama-server` non c'è e dava «model 'llama3.2' not found» alla prima domanda). Senza un modello la domanda non parte: resta nella casella e la pagina dice «❌ Scegli un modello: premi «🔄 Aggiorna modelli» o scrivi il nome.» Il campo di «Local (Ollama)» non cambia
- **Il blocco di sicurezza sugli indirizzi** (gli endpoint dei metadati cloud) si controlla per tutte e due le richieste dell'elenco
- **`connection_timeout` di `remote_servers.yaml` ora vale** per la richiesta dell'elenco (10 secondi di serie, come prima). Era letto e non usato
- L'indirizzo del server si legge togliendo solo il «/v1» finale (prima si toglieva ogni «/v1» trovato nell'indirizzo)
- `get_remote_ollama_models` resta, come alias di `get_remote_models`
- Versione 1.20.0 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta il menu dei modelli

### Limiti
- **Il primo caricamento si aspetta guardando i tre pallini.** Un `llama-server` a più modelli carica il modello alla prima domanda e lo scarica dopo un po' che è fermo: la prima risposta arriva dopo il caricamento, e intanto la chat mostra solo i pallini, senza dire che il server sta caricando. Misurato dall'app sulla mia workstation (Quadro P6000, 24 GB, 09/12/2026, una prova per modello): prima risposta dopo 17,6 secondi con Qwen4 35B, 7,6 con Gemma 4 12B, 10,8 con Inkling 2 Mini; a modello caldo, da 1 a 8 secondi. Una volta, con il server occupato da un'altra richiesta, i pallini sono rimasti 113 secondi. La domanda non va persa: l'app aspetta fino a dieci minuti
- **Il testo del ragionamento non si vede.** Un modello che ragiona lo manda in un campo a parte (`reasoning_content`), che l'app non mostra: si vedono i pallini finché non arriva la risposta. L'interruttore «🧠 Ragionamento del modello» arriva anche al `llama-server`, ma ogni modello lo intende a modo suo: Qwen4 lo rispetta; **Gemma 4 lo tratta come acceso o spento** (con «Spento» non ragiona, con «Basso» e con «Alto» ha ragionato allo stesso modo: circa 2.000 token e da 25 a 38 secondi prima della risposta, su un conto in tre passaggi)
- **Le immagini: questi modelli non sono riconosciuti come «Vision».** L'app decide dal nome (LLaVA, Moondream, Granite Vision…), e in nomi come `unsloth/gemma-4-12b-it-GGUF:Q8_K_XL` non c'è niente che lo dica, anche se il modello le immagini le accetta: le immagini allegate vengono ignorate, con l'avviso di sempre
- **L'elenco di un server si chiede a mano, una volta per sessione:** scelto un server nuovo va premuto «Aggiorna modelli». Gli elenchi e le scelte si ricordano finché la pagina è aperta: ricaricandola si riparte da capo
- **Nella sidebar stretta i nomi del menu «Server» si leggono tagliati** quando il menu è chiuso: per questo le voci d'esempio hanno nomi corti, con il tipo di server davanti: «Ollama · DGX» e «Unsloth · DGX» si leggono intere, le altre quasi («Ollama · P60…», «Unsloth · P6…», «Ollama · Dop…») e si distinguono. Il nome intero si legge aprendo il menu; che cosa c'è dietro lo dice la descrizione sotto
- **Niente chiave, niente protezione:** un `llama-server` aperto sulla rete di casa senza chiave risponde a chiunque sia in quella rete, come Ollama. L'app non scarica e non cancella modelli dal server
- Provato con `llama-server` (llama.cpp) e con Ollama. LM Studio e vLLM usano lo stesso elenco (`/v1/models`), ma non li ho provati

### Test
- `tests/test_remote_models.py` (44), con il server finto di `tests/fakes_http.py`: Ollama che risponde a `/api/tags` con una chiamata sola, anche senza modelli; il 404 che porta a `/v1/models`; un `/api/tags` che non è di Ollama; il server spento (una richiesta sola) e il tempo scaduto; la risposta malformata; la chiave mandata, rifiutata e mancante; l'indirizzo bloccato, e il blocco controllato anche per la seconda richiesta; la sidebar (il menu, il numero, la scelta che resta, la riga del perché, la chiave passata); i nomi con «/» e «:» che non diventano nomi di file (conversazioni, esportazioni, ZIP); la destinazione «in casa»; i tre nomi non riconosciuti come Vision; il file dei server della repo che dà le cinque voci; il menu «Server» che parte dal `default_server` e non chiede niente da solo; il menu dei modelli al cambio di server, al ritorno e con un server spento; il modello scelto o scritto a mano che non resta quello di un altro server; il campo «Modello» che parte vuoto, ricorda il nome scritto e, senza modello, non fa partire la domanda (l'app intera, con il client del modello finto)
- La suite: 590 test, verdi con il limite di 1024 file aperti

### Documentazione
- Manuale (intestazione; il Cap. 6.3 riscritto intorno alle voci dei server; Cap. 12.2, 12.4, 13.1, Appendice A e B), README (novità, i file di test sono 38, la cartella `examples/llama-server/`), `ROADMAP.md` (la 1.20.0)

---
## [1.19.1] — 2026-12-08

I PDF senza testo si vedono, e la sorgente nuova aggiorna (giro 17). Un PDF fatto di sole immagini, come una scansione, dà zero caratteri: non entrava nell'indice e l'app non lo diceva, nel pannello c'era solo un documento in meno. E il pulsante di «Indicizza una sorgente nuova», su una cartella che aveva già un indice, lo rifaceva sempre per intero: sul vault su cui lavoro sono due ore.

> **Gli indici che hai restano come sono: non c'è niente da rifare.** Un indice fatto prima si apre come prima; se nella sua cartella ci sono PDF senza testo, la riga che lo dice compare al primo «🔄 Aggiorna».

### Aggiunto
- **L'avviso per i PDF senza testo e per quelli non letti** (`rag/adapters/local_folder.py`: `_read_pdf`; `rag/incremental.py`; `rag/index_info.py`: `pdf_notice`, `pdf_counts_text`). L'app distingue «senza testo» (il PDF si apre e ha pagine, ma il testo estratto è vuoto o di soli spazi) da «non letto» (`pypdf` dà errore: rovinato, protetto, senza pagine). L'esito di un'indicizzazione e quello di «Aggiorna» lo dicono, con i primi dieci nomi e poi «e altri N»: «⚠️ 1 PDF senza testo, non indicizzato: verbale_4471_scansione.pdf. L'app non legge il testo dentro le immagini: per farli entrare vanno passati prima da un programma di riconoscimento del testo (OCR). 1 PDF non letto (rovinato o protetto): verbale_4472_rovinato.pdf.»
- **La riga resta in vista sotto le statistiche dell'indice** (`ui/sidebar/knowledge_base.py`): «⚠️ 2 PDF senza testo, non indicizzati · 1 PDF non letto», che si apre sui nomi e su che cosa fare. Numero e nomi si registrano con i dati dell'indice e si aggiornano a ogni «Aggiorna»; se i PDF spariscono, o vengono rifatti con il testo, la riga sparisce
- **La riga prima del pulsante, in «Indicizza una sorgente nuova», dice che cosa succederà** a un indice che c'è già: «verrà aggiornato, solo i file cambiati», oppure «verrà rifatto, perché è cambiato: la dimensione dei chunk (era 1200, ora 800). Stima: circa 588 chunk, ~1 min.»

### Cambiato
- **Il pulsante della sorgente nuova, su una cartella che ha già un indice, lo aggiorna** (`rag/manager.py`: `new_source_plan`, `refresh_source`; `rag/index_info.py`: `new_source_plan`). Se dimensione dei chunk, sovrapposizione, estensioni, sottocartelle e modello degli embedding sono quelli dell'indice che c'è (gli stessi confronti di «Aggiorna»), fa quello che fa «Aggiorna»: solo i file nuovi, cambiati e tolti, con lo stesso riepilogo e le stesse protezioni (la cartella che non si vede, più della metà dei file sparita). Le cartelle escluse scritte nel campo, se diverse da quelle registrate, si salvano e ci pensa l'aggiornamento. Alla fine quell'indice è l'indice in uso. Sulla copia di un vault di 80 note: meno di un secondo e nessun embedding, contro 51 secondi per rifarlo. Se una di quelle cose è diversa rifà tutto, come prima. Non cambiano le wiki, un indice costruito prima della 1.17.0, un'indicizzazione rimasta a metà (il pulsante riparte da capo, «Riprendi» continua) e «♻️ Rifai», che rifà sempre
- **Un PDF di soli spazi è «senza testo»**, come già per i PDF allegati a un messaggio: prima passava come documento senza chunk e veniva contato fra i documenti
- **Un «Aggiorna» che non trova niente da fare registra l'elenco dei PDF, se è cambiato**: è l'unico dato che scrive in quel caso (la data dell'indice resta quella)
- Versione 1.19.1 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta l'avviso dei PDF

### Corretto
- **Il riquadro «➕ Indicizza una sorgente nuova» si richiudeva mentre si scriveva il percorso** (`ui/sidebar/knowledge_base.py`; c'era dalla 1.17.0). Succedeva quando sopra il riquadro compariva o spariva qualcosa: l'esito di un «Aggiorna» o di un'indicizzazione che se ne va al primo gesto, la conferma di «Rifai» o di «Cancella», la riga dei PDF, le righe di un altro indice scelto dal menu. Streamlit riconosce un riquadro dal posto che occupa fra gli elementi del pannello, e quando il posto cambiava lo ridisegnava chiuso; quello che c'era scritto dentro restava. Ora tutto quello che sta sopra è in un contenitore solo e il riquadro è sempre allo stesso posto: aperto a mano, resta aperto mentre si scrive il percorso, si spuntano le caselle, si cambia tipo di sorgente o si muovono i cursori. Si richiude, come prima, dopo un'indicizzazione o un aggiornamento riusciti

### Limiti
- **L'app non legge il testo dentro le immagini.** Segnala i PDF scansionati e non li legge: niente riconoscimento del testo (OCR) nell'app, e nessuna dipendenza nuova. Va fatto prima, con un altro programma. È fra i piani della ROADMAP
- **L'avviso riguarda solo i PDF.** I file di testo vuoti restano fuori senza avviso, come prima. Con la casella `.pdf` non spuntata i PDF non si guardano
- **Un PDF senza testo viene riaperto a ogni «Aggiorna»**: nell'indice non c'è, e l'app non si ricorda di averlo già letto. Misurato sul mio portatile: con 50 scansioni da una pagina (A4 a 200 dpi, 273 KB l'una) un «Aggiorna» senza niente di cambiato prende 0,12 secondi contro 0,05 senza, cioè 0,07 secondi in più. Con migliaia di scansioni o con PDF di molte pagine non l'ho misurato
- **Dei PDF non indicizzati si registrano al massimo 100 nomi** per tipo; il numero è quello vero
- **Niente caratteri jolly né file singoli nelle cartelle escluse**, come nella 1.19.0
- **I file nascosti restano in un indice fatto prima della 1.19.0 fino al primo «Aggiorna»**, che li toglie e lo dice nel riepilogo: nel pannello non c'è un avviso per questo
- Restano i limiti della 1.19.0: i nascosti non si possono rimettere; i file dell'indice tolto restano aperti fino al riavvio dell'app; Windows non è provato

### Test
- `tests/test_kb_pdf_and_refresh.py` (22), con i PDF di prova costruiti nel test (`tests/pdf_di_prova.py`: con il testo, di soli spazi, una scansione, uno rovinato): i tre tipi di PDF e i soli spazi, la cartella con i quattro file e la scansione sostituita, «.pdf» non spuntato, i file di testo vuoti, l'indice fatto prima senza il dato, le scansioni tolte, il riepilogo con i primi dieci nomi e «e altri N», il pannello nell'app; il pulsante della sorgente nuova con gli stessi parametri (nessun embedding, stessi id e stessi vettori), con una nota cambiata e una cartella esclusa in più, con i chunk diversi, la wiki, l'indice senza i dati registrati, un altro modello, l'indicizzazione a metà, l'indice in uso alla fine, la protezione dei file spariti; la riga dei PDF che sparisce al primo «Aggiorna», un «Aggiorna» fermato da un errore, il riquadro della sorgente nuova che non cambia posto
- Adeguato un test della 1.16.3 che aspettava la riga di prima («verrà rifatto con chunk…»)
- In tre test del pannello («Libera spazio», la conferma dei file spariti) un giro in più della pagina prima di guardare che cosa non c'è più: lo strumento dei test somma il giro interrotto e quello nuovo, il browser no
- La suite: 546 test, verdi con il limite di 1024 file aperti

### Documentazione
- Manuale (intestazione, Cap. 9.1, 14.2, 14.3, 14.4, 14.5), README (novità, una riga sui file nascosti negli indici vecchi, i file di test sono 37)
- `ROADMAP.md`: la 1.19.1; nella tabella delle dipendenze `pypdf` al posto di `PyPDF2`, più `sentence-transformers` e `pytest`; fra le cose pianificate, senza versione né data: più indici insieme, «Aggiorna» per le wiki, Windows da provare, il riconoscimento del testo per i PDF scansionati

---
## [1.19.0] — 2026-12-08

Le cartelle escluse, dal pannello (giro 16). Nell'indice di un vault finivano anche le cartelle nascoste (`.claude/`, `.strumenti/`: 89 file su 2.939 nel vault su cui lavoro), e per togliere una cartella che non c'entra (`_demo/`, `Excalidraw/`) non c'era un posto dove scriverlo: bisognava cambiare a mano i dati dell'indice. Ora i nascosti restano fuori, le cartelle escluse si scrivono nel pannello, e cambiarle non fa rifare l'indice.

> **Gli indici che hai restano come sono: non c'è niente da rifare.** Se dentro c'erano file di cartelle nascoste, il primo «🔄 Aggiorna» li toglie e lo dice nel riepilogo. Le esclusioni registrate con i tuoi indici, anche quelle scritte a mano, si leggono e si mostrano così come sono.

### Aggiunto
- **«📂 Cartelle escluse» nell'indice in uso** (`ui/sidebar/knowledge_base.py`, `rag/manager.py`: `set_exclusions`). Sotto «Rifai» e «Cancella», per cartelle e vault, un riquadro chiuso con l'elenco registrato con l'indice, una cartella per riga, e «💾 Salva». Dopo il salvataggio una riga dice quanti file usciranno e quanti entreranno al prossimo «Aggiorna» («Al prossimo «🔄 Aggiorna» 13 file usciranno dall'indice e 0 entreranno. Non è partito niente…»): li conta sul disco, senza calcolare embedding, e non fa partire niente
- **Lo stesso campo in «➕ Indicizza una sorgente nuova»**, per cartelle e vault: già riempito con le esclusioni di serie del tipo di vault riconosciuto, e il numero dei file trovati segue il campo. Se la cartella scritta **ha già un indice**, il campo si apre con le esclusioni registrate con quell'indice, non con quelle di serie
- **Che cosa si può scrivere** (`rag/vault.py`: `parse_exclusions`): nomi di cartelle o pezzi di percorso a partire dalla sorgente (`_demo`, `Excalidraw`, `logseq/bak`), confrontati pezzo per pezzo come prima. Si rifiutano, dicendo la riga: i percorsi assoluti, `..` e `.`, le righe vuote in mezzo, i doppioni, i caratteri jolly
- **Il riepilogo di «Aggiorna» dice quanti file tolti lo sono perché ora sono esclusi o nascosti**: «0 nuovi, 0 cambiati, 13 tolti (13 perché ora esclusi o nascosti), 67 invariati · nessun chunk ricalcolato»
- **«🧹 Libera spazio» conta e pulisce anche la KB Chat** (`knowledge_base/chat_kb_vectorstore/`): una riga sola con il totale e una conferma sola

### Cambiato
- **Le cartelle e i file nascosti non si indicizzano** (`rag/vault.py`: `is_hidden`, dentro `list_files`). Per cartelle e vault di ogni tipo, un file non entra se il suo nome, o il nome di una cartella del suo percorso dentro la sorgente, comincia con il punto. Conta il percorso relativo: una sorgente che sta dentro una cartella nascosta (`~/.config/appunti`) si indicizza lo stesso. La regola sta in un posto solo: la usano il conteggio del pannello, la stima del tempo, l'indicizzazione e «Aggiorna». Sui due vault su cui lavoro, con le esclusioni di serie: da 2.939 a 2.850 file (escono 82 file di `.claude/` e 7 di `.strumenti/`) e da 80 a 80
- **Cambiare le cartelle escluse non fa rifare l'indice** (`rag/index_info.py`: `rebuild_reasons`; `rag/incremental.py`). Basta «🔄 Aggiorna»: i file usciti sono «tolti», quelli entrati sono «nuovi», gli altri restano come sono, con gli stessi chunk e gli stessi vettori. «Da rifare» resta per la dimensione dei chunk, la sovrapposizione, le estensioni, le sottocartelle e il modello degli embedding
- **L'elenco registrato con l'indice è quello che vale, così com'è** (`exclusion_patterns`). Fino alla 1.18.1 le esclusioni di serie del tipo di vault si aggiungevano sempre a quelle date: una cartella che diventava un vault Obsidian (compariva `.obsidian/`) faceva risultare l'indice «da rifare», e una voce di serie non si poteva togliere. Ora quelle di serie servono a riempire il campo la prima volta, e valgono da sole solo quando chi indicizza non dà nessun elenco (una cartella di `wiki_sources.yaml`)
- **La domanda «più della metà dei file non si trova più»** non scatta per i file usciti perché esclusi o nascosti: sul disco ci sono, non c'è un disco staccato da temere
- Versione 1.19.0 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta le cartelle escluse

### Corretto
- **La KB Chat non lascia più cartelle sul disco** (`core/kb_chat_indexer.py`). Quando cambia il modello degli embedding la sua raccolta si toglie e si rifà: la cartella di quella vecchia restava in `knowledge_base/chat_kb_vectorstore/`, una a ogni cambio. Ora si cancella, con la regola della 1.18.1 (figlia diretta della cartella del vectorstore, nome a UUID, non un collegamento, non un segmento vivo nel database riletto in quel momento; se il database non si legge non si cancella niente). Se la cancellazione non riesce l'app va avanti e la cartella resta per «Libera spazio»
- La regola non è copiata: sta in `rag/chroma_folders.py`, e la usano sia `rag/vector_store.py` sia la KB Chat

### Limiti
- **I nascosti non si possono rimettere.** Non c'è una casella per far entrare nell'indice una cartella o un file che comincia con il punto, e non è una voce dell'elenco delle esclusioni. Per indicizzare il contenuto di una cartella nascosta la si indica come sorgente a sé
- **Niente caratteri jolly** nelle cartelle escluse, e si escludono cartelle, non file singoli. Un nome solo (`templates`) toglie tutte le cartelle con quel nome, a ogni livello
- **Dopo «Salva» l'indice non cambia finché non premi «Aggiorna»**: nel frattempo le risposte usano ancora i file che usciranno. Lo stesso per i nascosti di un indice fatto prima: restano fino al primo «Aggiorna»
- **Il conto dopo «Salva» legge i dati di tutti i chunk dell'indice**: su un indice da 50.000 chunk prende qualche secondo (3,3 s misurati nel giro 13 per la stessa lettura). Non l'ho misurato sull'indice grande in questo giro
- **Indicizzare dal riquadro «sorgente nuova» una cartella che ha già un indice lo rifà per intero**, come prima: tiene le esclusioni registrate, ma ricalcola tutti i chunk. Per cambiare solo le esclusioni c'è «📂 Cartelle escluse»
- **Le wiki non hanno il campo**: vale per cartelle e vault
- Restano i limiti della 1.18.1: i file dell'indice tolto restano aperti fino al riavvio dell'app; Windows non è provato

### Test
- `tests/test_kb_exclusions.py` (27): i nascosti che non entrano (cartella, file, sorgente dentro una cartella nascosta), il campo che accetta e che rifiuta, aggiungere e togliere una cartella esclusa passando da «Aggiorna» (stessi id e stessi vettori per i chunk rimasti, nessun embedding calcolato), l'indice fatto prima con dentro i nascosti, «da rifare» che resta per chunk, estensioni, sottocartelle e modello, la ripresa di un'indicizzazione, il pannello nell'app (il campo nell'indice in uso, la sorgente nuova, la cartella con un indice che si riapre con le sue esclusioni)
- `tests/test_kb_chat_folders.py` (7): tre cambi di modello di fila lasciano una cartella sola, la cartella viva e quello che non è una cartella a UUID non si toccano, il database che non si legge, la cancellazione che fallisce, la ricerca uguale prima e dopo la pulizia, «Libera spazio» nell'app con una riga sola
- Adeguati tre test delle versioni di prima che descrivevano le esclusioni di serie sempre aggiunte (`test_vault_excludes.py`, `test_kb_incremental.py`)
- La suite: 524 test, verdi con il limite di 1024 file aperti

### Documentazione
- Manuale (intestazione, Cap. 8.1, 9.1, 9.4, 14.1, 14.2, 14.4, 14.5, Appendice B), README (novità, l'albero dei file: i file di test sono 36)
- `ROADMAP.md`: la 1.19.0, le versioni che mancavano in «Completate» (1.15.3, 1.15.4, 1.16.1, 1.16.2), «Architettura Attuale» rifatta dai file, la nota sulla v1.x corretta, «Ambiente ibrido, il seguito» al posto di «v1.16.x», la v2.0.0 senza data

---
## [1.18.1] — 2026-12-07

L'indice vecchio si toglie dal disco (giro 15), più i test e la ROADMAP del giro 14. Fino alla 1.18.0 ogni indice rifatto o cancellato lasciava sul disco la cartella dei suoi dati: ChromaDB lo toglie dal database, la cartella no. Nell'indice di prova c'erano 41 cartelle per un indice solo, 175 MB su 277. Ora la cartella dell'indice tolto si cancella, e quelle rimaste si tolgono con un pulsante

> **Gli indici che hai restano come sono: non c'è niente da rifare.** Le cartelle vecchie già sul disco non si toccano da sole: le toglie solo «🧹 Libera spazio», dopo la conferma.

### Corretto
- **La cartella dell'indice tolto si cancella dal disco** (`rag/vector_store.py`). Vale per «♻️ Rifai» (l'indice vecchio), «🗑️ Cancella», «🗑️ Butta via», la raccolta provvisoria di un'indicizzazione fallita e quelle tolte all'avvio. In «Rifai» la cartella vecchia si toglie solo quando l'indice nuovo è al suo posto: se il calcolo si interrompe resta tutto com'era. Dopo 20 «Rifai» e 20 «Butta via» di prova le cartelle sono 2 per 2 indici (prima 42)
- **Che cosa si può cancellare, e nient'altro:** una cartella che sta direttamente dentro `knowledge_base/vectorstore/`, ha per nome un UUID come lo scrive ChromaDB, non è un collegamento, e non è il segmento di nessuna raccolta presente nel database (`chroma.sqlite3`, tabella `segments`, letta in sola lettura). Se il database non si legge non si cancella niente. Nessun percorso viene dal testo scritto dall'utente
- **Se la cancellazione non riesce l'app va avanti**: lo scrive nel terminale e la cartella resta per «Libera spazio»
- **I test passano con il limite di serie di 1024 file aperti** (`tests/conftest.py`). Nei terminali dove `ulimit -n` dà 1024 (il valore di serie di Linux) la suite cadeva a metà con «OSError: [Errno 24] Too many open files», dalla 1.17.0. Ogni test apriva un ChromaDB in una cartella temporanea, e ChromaDB lo teneva aperto fino alla fine: 221 ChromaDB e 2.171 file aperti a fine suite. Ora ogni test, quando finisce, ferma i ChromaDB che ha aperto: il massimo lungo la suite è di 25 file aperti. Era un difetto dei test, non dell'app, che apre sempre le stesse due cartelle
- **I test non aprono più `knowledge_base/chat_kb_vectorstore` della repo**: la KB Chat di ogni test sta in una cartella temporanea, come dalla 1.16.3 l'indice della Knowledge Base

### Aggiunto
- **«🧹 Libera spazio»** nel pannello «📚 Knowledge Base», sotto «Rifai» e «Cancella» (`ui/sidebar/knowledge_base.py`). Se sul disco ci sono cartelle che nessun indice usa più, una riga lo dice («🗂️ Sul disco: 41 cartelle di indici vecchi, 175 MB che nessun indice usa più.») con il pulsante e una conferma; poi il riepilogo («🧹 Spazio liberato: tolte 41 cartelle di indici vecchi, 175 MB.»). Mai da sola, nemmeno all'avvio. Se non c'è niente da togliere la riga non compare. Sulla copia dell'indice di prova: da 277 a 102 MB, da 41 cartelle a 1; l'indice dà ancora 80 documenti e 392 chunk e le ricerche rispondono come prima, anche dopo un riavvio
- **La pulizia aspetta** se in una scheda qualunque c'è un'indicizzazione in corso, o se c'è un'indicizzazione a metà da riprendere o buttare via: la riga lo dice e il pulsante non c'è
- **Una protezione nei test**: se lungo la suite i file aperti superano 256, la suite fallisce anche con tutti i test verdi, e in fondo dice dopo quale test («TROPPI FILE APERTI»)

### Limiti
- **I file dell'indice tolto restano aperti fino al riavvio dell'app.** ChromaDB 1.4.1 tiene in memoria l'indice di ogni raccolta che ha aperto, con i suoi 4 file, e non offre un modo per chiuderne uno solo: l'unico è fermare tutto il suo motore, che è condiviso da tutte le schede del browser, e questa versione non lo fa. Quindi ogni «Rifai», «Cancella» o «Butta via» lascia 4 file aperti finché l'app resta accesa (con il limite di serie di 1024 file aperti servono circa 230 «Rifai» senza riavviare per esaurirli). La cartella sparisce subito, ma **su Linux e macOS lo spazio dell'indice appena tolto torna davvero solo quando l'app si chiude**
- **Su Windows un file aperto non si cancella**: lì la cartella dell'indice appena tolto può restare, e si toglie con «Libera spazio» dopo aver riavviato l'app. Non l'ho provato su Windows
- **`chroma.sqlite3` non rimpicciolisce**: i chunk tolti lasciano il loro spazio nel file del database, come prima
- **La KB Chat non è toccata**: «Libera spazio» guarda solo `knowledge_base/vectorstore/`, non `knowledge_base/chat_kb_vectorstore/`
- Le cartelle vecchie pesano nel conto finché non premi «Libera spazio»: la riga le conta a ogni apertura del pannello

### Test
- `tests/test_kb_old_folders.py` (13): le cartelle dopo «Rifai» ripetuti, la cartella vecchia che resta finché il nuovo indice non è al suo posto, «Cancella», «Butta via» e le provvisorie tolte all'avvio, l'indice vicino che resta intatto, che cosa non si tocca mai (nomi non UUID, file, collegamenti, cartelle di raccolte vive), il database che non si legge, la cancellazione che fallisce, la provvisoria da riprendere che non è orfana e ferma la pulizia, un'altra scheda che indicizza, il pannello nell'app, e i file aperti dopo 20 «Rifai» (dove `/proc` non c'è si salta)

### Documentazione
- Manuale (intestazione, Cap. 8.1, 9.4, 14.1, 14.4, 14.5, Appendice B), README (novità, limiti, l'albero dei file: i file di test sono 34, non 22) e ROADMAP (una riga per la 1.18.1)
- `ROADMAP.md`, che era ferma alla 1.16.0: le versioni dalla 1.16.1 alla 1.18.0 nell'elenco, e una voce per le tre versioni dell'indice della Knowledge Base

---
## [1.18.0] — 2026-12-06

Solo i file cambiati, e la ripresa (giro 13). Dalla 1.17.0 ogni sorgente ha il suo indice, ma «Rifai» ricalcolava ancora tutto: un minuto per un vault di 80 note, circa due ore (stimate) per uno di 2.929; e un'interruzione faceva ripartire da capo. Ora «🔄 Aggiorna» ricalcola solo i file nuovi o cambiati, e un'indicizzazione interrotta riprende da dove era arrivata. Vale per cartelle e vault.

> **Gli indici fatti con la 1.17.0 si aggiornano così come sono: non vanno rifatti.** È la promessa scritta nel CHANGELOG `[1.17.0]`, e c'è un test apposta.
>
> **Gli indici più vecchi vanno rifatti una volta.** Un indice adottato dalla 1.16.3 o da prima (la raccolta `wiki_knowledge_base`) non ha nei chunk i dati dei file: «Aggiorna» lo dice («va rifatto una volta») e propone «Rifai». Continua a rispondere alle domande come prima.

### Aggiunto
- **«🔄 Aggiorna»**, il pulsante principale dell'indice scelto (`rag/incremental.py`, `rag/manager.py`: `update_index`). Confronta la cartella con l'indice e fa solo il necessario: i **file nuovi** si aggiungono; i **file cambiati** (dimensione o data diverse, e impronta del contenuto diversa) si tolgono e si rimettono; i **file toccati senza cambiare contenuto** (data diversa, stessa impronta) aggiornano solo la data, senza ricalcolare niente; i **file che non ci sono più** si tolgono; i **file uguali** non si toccano. Un file rinominato o spostato dentro la cartella è un file tolto più uno nuovo, ma se il contenuto è identico i suoi vettori si riusano. Non chiede conferma, perché non butta via niente: dice che cosa ha trovato, mostra la barra con il tempo che manca, e alla fine il riepilogo, che resta in vista sotto le statistiche: «🔄 Ultimo aggiornamento: 1 nuovo, 1 cambiato, 1 tolto, 78 invariati · 4 chunk ricalcolati in 1 s». Se non è cambiato niente: «✅ Niente da aggiornare: 80 file invariati»
- **I tempi, misurati sul mio portatile (i7, CPU) il 06/12/2026** su una copia di un vault di 80 note (392 chunk a 1200/200): con una nota cambiata, una aggiunta e una tolta, **1,4 secondi** dal clic al riepilogo (4 chunk ricalcolati), contro 66–70 secondi per rifare tutto dentro l'app; senza cambiamenti, **0,6 secondi**
- **La ripresa di un'indicizzazione interrotta.** Cartelle e vault si indicizzano a gruppi di file (circa 320 chunk per gruppo, con i chunk ordinati per lunghezza dentro il gruppo), e a ogni blocco di 32 chunk scritto il lavoro è salvato. Se l'app viene chiusa, se c'è un errore, o se premi un altro pulsante mentre lavora, al giro dopo il pannello dice «⏸️ Indicizzazione di «X» interrotta: 13 file su 80. Quello che era già scritto è salvato (256 chunk).» e propone **«▶️ Riprendi»** e **«🗑️ Butta via»**. «Riprendi» riparte dai chunk che mancano, con i parametri di quando era cominciata, e controlla i file già scritti: quelli cambiati nel frattempo si rifanno, quelli spariti si tolgono. Vale per la prima indicizzazione e per «Rifai»; con «Rifai» l'indice vecchio resta in uso fino alla fine, come nella 1.17.0. Ho misurato (06/12/2026): app fermata a 224 chunk su 392, alla ripresa ne mancavano 136, finiti in **19 secondi** invece di 66–70
- **Un clic durante l'indicizzazione**: Streamlit fa ripartire subito la pagina mentre il lavoro di prima finisce il blocco in corso. Il pannello lo sa, lo aspetta («⏳ Fermo l'indicizzazione di «X»: finisce il blocco in corso…») e poi propone «Riprendi»
- **Un aggiornamento interrotto non lascia file a metà.** L'indice resta interrogabile; sotto le statistiche compare «⚠️ L'ultimo aggiornamento è rimasto a metà … premi «🔄 Aggiorna» per finirlo». Al giro dopo il file che era a metà viene riconosciuto (ogni chunk sa quanti chunk ha il suo file) e completato, o rifatto se nel frattempo è cambiato
- **Una protezione per la cartella che non si vede.** Se la cartella non c'è (disco non collegato, vault spostato) «Aggiorna» non toglie niente e lo dice. Se più della metà dei file dell'indice risulta sparita, prima chiede conferma, dicendo quanti sono: «⚠️ 61 file su 80 … non si trovano più … Li tolgo dall'indice?»
- **Quando l'aggiornamento a pezzi non vale, «Aggiorna» non parte**: dice che cosa è cambiato (dimensione dei chunk, sovrapposizione, modello degli embedding, estensioni, esclusioni, sottocartelle) e propone «Rifai», con la stima. Per «Aggiorna» valgono i parametri registrati con l'indice, non i cursori: lo dice l'aiuto del pulsante
- In ogni chunk di cartelle e vault, in più: `file_chunks`, il numero dei chunk del suo file. Fra i dati dell'indice: `seconds_chunks` (i chunk a cui si riferiscono i secondi misurati) e `last_update` (il riepilogo dell'ultimo «Aggiorna»)
- Test: `test_kb_incremental` (47 test). Per ogni caso (file nuovo, cambiato, tolto, rinominato, spostato, toccato, svuotato, in una sottocartella, diventato escluso) dopo «Aggiorna» nell'indice ci sono esattamente i chunk di una ricostruzione da capo, e si contano gli embedding calcolati

### Cambiato
- **Gli ID dei chunk di cartelle e vault vengono dal percorso relativo alla sorgente** e dal numero del chunk (`rag/models.py`). Fino alla 1.17.0 venivano dal percorso assoluto e dai primi 50 caratteri del testo. I due tipi convivono nello stesso indice senza doppioni: i chunk di un file si tolgono per percorso relativo, non per ID. Wiki e KB delle chat tengono gli ID di prima
- **Dopo un «Aggiorna»** documenti, chunk, chunk oltre il limite e data dell'indice si ricalcolano. I secondi a chunk, che servono alla stima, si misurano solo sui chunk ricalcolati, e solo se sono almeno 20: sotto, resta la misura di prima
- **Un'indicizzazione che si ferma per un errore non butta più quello che ha scritto**: resta da riprendere. Fino alla 1.17.0 la raccolta provvisoria veniva tolta subito (errore) o all'avvio successivo (app chiusa). Le provvisorie delle wiki si tolgono ancora all'avvio
- **«Rifai» ha l'icona ♻️** (era 🔄, che ora è di «Aggiorna»)
- **Due schede del browser:** una scheda non propone «Riprendi» né «Butta via» per un'indicizzazione che un'altra sta facendo («⏳ … in corso in un'altra scheda»), e due schede non scrivono insieme nello stesso indice
- **Il tempo di un'indicizzazione completa non è cambiato.** Ho misurato a macchina fredda (06/12/2026, 150 secondi di pausa prima di ogni misura, tre giri) il vault di 80 note a 1200/200: 43,4 · 43,7 · 44,0 s con la 1.18.0, contro 42,1 · 42,0 · 42,4 s per il solo modello, nello stesso giro e senza ChromaDB. La differenza, 1,3–1,8 secondi, è tutto quello che non è il modello. I 37 secondi della 1.16.3 erano con la macchina più fredda alla partenza (41–48 °C, oggi 51–54 °C)
- Versione 1.18.0 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta «Aggiorna» e la ripresa

### Tolto
- `get_files_to_update` in `rag/vault.py`: guardava solo la data e nessuno la chiamava

### Limiti
- **Le wiki restano su «Rifai».** «Aggiorna» e «Riprendi» valgono per cartelle e vault. Per MediaWiki e DokuWiki l'indice si rifà per intero, e un'indicizzazione interrotta non si riprende: riparte da capo, come nella 1.17.0. Il motivo: per sapere se una pagina è cambiata bisogna comunque chiederla alla wiki, che è la parte lenta, e non ho avuto una wiki vera su cui provarlo
- **Un indice adottato dalla 1.16.3 o più vecchio va rifatto una volta.** Nei suoi chunk mancano i dati dei file (dimensione, data, impronta): «Aggiorna» lo dice e propone «Rifai». Dopo, si aggiorna
- **Un vault spostato o rinominato è una sorgente nuova.** L'indice è legato al percorso della cartella: quello vecchio resta nel menu (si interroga e si cancella, ma «Aggiorna» dice che la cartella non si vede), e la cartella nel posto nuovo va indicizzata da capo
- **Per cambiare i parametri serve «Rifai».** «Aggiorna» usa dimensione dei chunk, sovrapposizione, estensioni ed esclusioni registrati con l'indice. Se nel frattempo la cartella è diventata un vault Obsidian (compare `.obsidian/`) le esclusioni non sono più quelle: «Aggiorna» non parte e propone «Rifai»
- **Un file cambiato si ricalcola tutto**, anche per una riga sola: non si confrontano i singoli chunk
- **Un file modificato che tiene la stessa dimensione e la stessa data non viene visto.** Il confronto guarda prima dimensione e data, e apre il file solo se una delle due è diversa. Succede di rado (uno strumento che rimette la data di prima): in quel caso basta salvare di nuovo il file, o «Rifai»
- **Ogni «Aggiorna» rilegge l'elenco dei file dall'indice**, cioè i dati di tutti i chunk: ho misurato sul mio portatile (06/12/2026) 3,3 secondi per un indice finto da 50.000 chunk di 2.929 file. È il tempo minimo di un «Aggiorna» su un vault grande, anche quando non è cambiato niente
- **«Aggiorna» scrive nell'indice vivo**, non in una copia. Mentre lavora, i file cambiati del gruppo in corso mancano per qualche secondo dalle risposte. Se viene interrotto l'indice resta interrogabile ma incompleto finché non premi di nuovo «Aggiorna» (il pannello lo dice). «Rifai», invece, tiene l'indice vecchio fino alla fine
- **Un clic su un altro pulsante mentre indicizza o aggiorna ferma il lavoro** (è il modo di funzionare di Streamlit). Il lavoro fatto non si perde: il pannello aspetta qualche secondo che finisca il blocco in corso, poi propone «▶️ Riprendi»; per un «Aggiorna» basta premerlo di nuovo. Ma un'indicizzazione lunga va lasciata lavorare senza toccare altro
- **Un'interruzione costa al massimo il blocco in corso** (32 chunk). La ripresa vale solo con gli stessi parametri e lo stesso modello degli embedding, e con la cartella collegata; altrimenti lo dice, e resta «Butta via»
- **Un'indicizzazione rimasta a metà occupa spazio** sul disco finché non la riprendi o la butti via: non si toglie più da sola all'avvio
- **Due copie dell'app aperte sulla stessa cartella `knowledge_base/`** (due processi, non due schede) non si coordinano: non usarle per indicizzare insieme la stessa sorgente
- **Niente parte da solo:** né all'avvio né aprendo una conversazione. Se le note sono cambiate, l'indice resta quello di prima finché non premi «Aggiorna»
- **Lo spazio su disco non torna**, come nella 1.17.0: i chunk tolti da un «Aggiorna» lasciano il loro spazio in ChromaDB
- **Sul vault grande non l'ho ancora misurato.** I numeri veri di questa versione sono su un vault di 80 note; quelli per 2.929 note sono stime

### Documentazione
- Manuale (intestazione, Cap. 8.1, 9.1, 9.4, 14.1, 14.3, 14.4, 14.5 nuovo «Limiti», Appendice A, B e C) e README

---
## [1.17.0] — 2026-12-06

Più indici insieme, e il menu degli indici già fatti (giro 12). Fino alla 1.16.3 l'indice della Knowledge Base era uno solo: indicizzare una sorgente cancellava quella di prima, e per tornare a un vault bisognava riscriverne il percorso e ricalcolare tutto. Ora ogni sorgente ha il suo indice, gli indici convivono, e il pannello li propone in un menu.

> **Che cosa succede agli indici già fatti.** Al primo avvio con la 1.17.0 l'indice che hai **si adotta così com'è: non c'è niente da rifare**. Compare nel menu «Indice in uso» con il nome della sua sorgente (se è stato fatto con la 1.16.3) oppure come «indice precedente (sorgente non registrata)» (se è più vecchio): si interroga subito, e si può cancellare.
>
> **Gli indici fatti con la 1.17.0 serviranno così come sono all'aggiornamento dei soli file cambiati** (previsto per la 1.18.0): in ogni chunk sono già scritti i dati del suo file. Un vault grande si indicizza una volta sola, adesso.

### Aggiunto
- **Un indice per sorgente.** Ogni vault, cartella o wiki ha la sua raccolta in ChromaDB, con un nome stabile ricavato dal tipo e da una chiave della sorgente (`rag/index_info.py`: `source_key`, `collection_name`), per esempio `kb_local_ferrolago-brain_a4c06fb67e6c`. Per cartelle e vault la chiave è il percorso assoluto risolto (la stessa cartella scritta con la barra finale, in modo relativo o con `~` è la stessa sorgente); per MediaWiki l'indirizzo più il percorso dell'API; per DokuWiki l'indirizzo più i namespace. **Mai le credenziali**: dall'indirizzo si tolgono nome utente, password e quello che segue `?`. Indicizzare una sorgente non tocca gli indici delle altre. La KB delle chat non cambia
- **Il menu «Indice in uso»** nel pannello «📚 Knowledge Base»: gli indici già fatti, uno per riga, con l'icona del tipo, il nome, i documenti, i chunk e la data («🟣 Ferrolago_Brain · 80 doc · 392 chunk · 06/12»). Si sceglie e si interroga subito: niente percorso da riscrivere, niente password, niente attesa. Vale per vault, cartelle, MediaWiki e DokuWiki. All'avvio è scelto l'ultimo indice usato. Sotto il menu, le statistiche dell'indice scelto
- **«🔄 Rifai» e «🗑️ Cancella»** per l'indice scelto, tutti e due con conferma. «Rifai» mostra prima la stima (chunk e tempo) e usa percorso, estensioni ed esclusioni registrati con l'indice, se la cartella c'è ancora (se non c'è lo dice); per una wiki di `wiki_sources.yaml` usa la configurazione del file; per una wiki configurata a mano dice di ripassare da «Indicizza una sorgente nuova», perché le credenziali non si conservano con l'indice. «Cancella» toglie quell'indice e solo quello
- **Il riquadro richiudibile «➕ Indicizza una sorgente nuova»** con tutto quello che c'era: tipo di sorgente, percorso o indirizzo, parametri dei chunk, pulsante. È chiuso se c'è almeno un indice, aperto se non ce n'è nessuno. Se la sorgente scritta ha già un indice lo dice («ha già un indice del 06/12: verrà rifatto») invece di farne un doppione; se no, dice che gli altri indici restano
- **Rifare un indice non perde quello vecchio** (`rag/vector_store.py`: `begin_index`, `commit_index`, `abort_index`). L'indice nuovo si costruisce in una raccolta provvisoria, che prende il posto della vecchia solo quando è completa. Se l'indicizzazione si interrompe o dà errore, l'indice di prima resta com'era e si continua a interrogare; le raccolte provvisorie rimaste si tolgono all'avvio successivo. Fino alla 1.16.3 l'indice veniva svuotato prima di avere i chunk nuovi
- **I dati per file in ogni chunk** di cartelle e vault (`rag/adapters/local_folder.py`, `rag/models.py`): il percorso relativo alla sorgente (`rel_path`), la dimensione (`file_size`), la data di modifica in nanosecondi (`file_mtime_ns`) e un'impronta del contenuto (`file_hash`, BLAKE2b a 128 bit). `source` resta il percorso assoluto, per le citazioni. Servono alla 1.18.0 per ricalcolare solo i file cambiati. L'impronta costa pochissimo: ho misurato sul mio portatile (06/12/2026) 0,1 secondi per i 2.929 file (38 MB) di un vault grande, 1 millisecondo per le 80 note di Ferrolago
- **Con l'indice si registrano anche** il nome da mostrare, il tipo di vault, l'id della sorgente in `wiki_sources.yaml` (se viene da lì), le estensioni, le esclusioni, la ricorsione. Il modello degli embedding c'era già. Mai password o token
- **Con la conversazione si salva l'indice in uso** (`kb_index`), così riaprendola torna il suo indice anche se è di una wiki
- Test: `test_kb_more_indexes` (31 test)

### Cambiato
- **Il registro degli indici sono le raccolte stesse**, con i loro metadati `index_…`: non c'è un file a parte che li elenchi, quindi l'elenco non può restare vecchio. Leggerlo costa poco: i metadati e il numero dei chunk di ogni raccolta, mai i chunk. L'indice in uso è una preferenza, in `knowledge_base/active_index.json`; se manca o indica un indice che non c'è più, vale l'indice più recente
- **La raccolta di prima (`wiki_knowledge_base`) si adotta lasciandole il suo nome**: non si rinomina e non si ricalcola. Se è stata fatta con la 1.16.3 le si aggiungono, una volta, la chiave della sorgente e il tipo di vault. Prende il nome nuovo la prima volta che la rifai
- **Un indice fatto con un altro modello degli embedding non viene più azzerato in silenzio.** Fino alla 1.16.3 la raccolta veniva cancellata all'avvio. Ora resta: nel menu ha «· da rifare», un avviso dice con quale modello è stata fatta, e finché non la rifai non si interroga (i suoi vettori sono di un altro modello). Vale per ogni raccolta
- **Aprire una conversazione salvata attiva l'indice della sua sorgente**, se c'è. Se non c'è, l'avviso della 1.16.3, adattato: «⚠️ Questa conversazione usava la cartella «A», che non ha un indice. L'indice in uso è «B» (…): le risposte cercano lì. Per usare «A» aprila in «➕ Indicizza una sorgente nuova»: l'indicizzazione non parte da sola.» Il riquadro si apre con il tipo giusto e il percorso già scritto
- **La ricerca usa l'indice in uso, e solo quello.** Interrogare più indici insieme non c'è ancora
- La data dell'indice si registra con i microsecondi, per elencare gli indici dal più recente
- Con la conversazione si salva la cartella dell'indice in uso, non più il percorso scritto nel campo (che ora può essere un altro)
- Versione 1.17.0 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta il menu degli indici

### Corretto
- **Il campo del percorso del vault si riempie aprendo una conversazione salvata** (restava vuoto: la sua chiave è per tipo di vault e nessuno la riempiva)
- **Due schede del browser**: se una rifà o cancella l'indice che l'altra ha in uso, l'altra non dà più un errore di ChromaDB. Rilegge l'elenco e lo dice: «ℹ️ L'indice in uso è stato rifatto da un'altra scheda: ora uso quello nuovo.» oppure «ℹ️ L'indice che era in uso non c'è più (…). Ora è in uso «B».»

### Tolto
- **La riga «l'indice di «X» verrà sostituito»** della 1.16.3: indicizzare una sorgente non sostituisce più l'indice di un'altra
- Il riquadro verde «🟣 Vault Obsidian attivo · Ultima sync …» sotto le statistiche: le stesse cose le dicono il menu e la riga «🕐 Indice del …»

### Limiti
- **Lo spazio su disco dopo una cancellazione non torna subito.** ChromaDB toglie l'indice dal database ma lascia sul disco le cartelle dei suoi dati e non rimpicciolisce `chroma.sqlite3`. Nella prova, la cartella `vectorstore/` è rimasta di 278 MB anche dopo aver cancellato tutti gli indici (quasi tutto era già lì da indicizzazioni di versioni precedenti). Per riavere lo spazio: a app spenta, e senza indici da tenere, cancellare la cartella `knowledge_base/vectorstore/`
- Una wiki configurata a mano non si rifà con «Rifai»: si ripassa da «Indicizza una sorgente nuova» riscrivendo le credenziali
- Rifare un indice occupa, per il tempo del calcolo, lo spazio di due indici della stessa sorgente
- Si rifà ancora tutto l'indice di una sorgente: l'aggiornamento dei soli file cambiati è per la 1.18.0

### Documentazione
- Manuale (intestazione, Cap. 8.1, 9.1, 9.3, 9.4, 14.1, 14.2, 14.3, 14.4, 18.2, Appendice C) e README

---
## [1.16.3] — 2026-12-06

L'indice della Knowledge Base che si vede (giro 11). L'indice ChromaDB restava già su disco fra un avvio e l'altro, ma l'Interface non lo faceva capire e lo rifaceva senza motivo: al talk del 5 dicembre, con «0 documenti» nel banner, si è premuto «Indicizza» e in sala sono passati 45 secondi. In questa versione **non cambia come si costruisce l'indice** (si rifà sempre tutto, e la raccolta è una sola): lo si rende visibile e non lo si butta via.

### Corretto
- **Il contatore dei documenti dopo un riavvio**. Il banner diceva «0 documenti | 229 chunks»: i chunk si contavano dal disco, i documenti da una lista in memoria, vuota a ogni avvio. Ora il numero dei documenti è registrato con l'indice (`rag/manager.py`: `get_stats`), e dopo un riavvio è quello giusto senza premere niente
- **Aprire una conversazione salvata non reindicizza più** (`ui/sidebar/conversations.py`). Fino alla 1.16.2, se la conversazione aveva la KB accesa su una cartella o un vault, all'apertura l'indice veniva svuotato e rifatto da solo: 34 secondi per le 80 note di Ferrolago, più di un'ora per un vault grande, e l'indice di un'altra sorgente spariva senza avviso. Ora: se l'indice su disco è della stessa cartella si usa com'è; se è di un'altra cartella, o è vuoto, un avviso nella barra laterale lo dice e il pulsante «Indicizza» resta a te. Non c'è più la conferma per le KB «pesanti» (≥ 50 file): non c'è più niente da aspettare
- **La barra dell'indicizzazione avanza**. Restava ferma all'80% per tutto il tempo degli embedding, perché i chunk andavano a ChromaDB in blocchi da 500. Ora gli embedding si calcolano a blocchi da 32 e la barra avanza a ogni blocco, con i chunk fatti e il tempo che manca («🧮 Embedding: 128/392 chunk · mancano ~31s»). I chunk si ordinano per lunghezza, così il blocco piccolo non costa di più: ho misurato su Ferrolago a 1200/200, tre giri a macchina fredda sul mio portatile (06/12/2026), 37,2 · 37,7 · 37,3 s con i blocchi da 32 contro 37,3 · 37,5 · 37,1 s con il blocco unico
- **La stima del tempo prima di indicizzare una cartella o un vault** si fa dai chunk e non più dai file (1,1 secondi a file sbagliava sulle note lunghe): chunk × secondi a chunk, tarati sull'ultima indicizzazione registrata su quella macchina, oppure 0,15 s a chunk pieno la prima volta. Le wiki restano come prima
- Un'indicizzazione che si interrompe a metà restituisce errore («❌ Errore indicizzazione») invece di «completata»

### Cambiato
- **I chunk predefiniti: 1200 caratteri con sovrapposizione 200** (erano 1000/200). **Il cursore della dimensione va da 400 a 1600** (era 200–3000), **quello della sovrapposizione da 0 a 400** (era 0–500). Il motivo: l'embedder `multilingual-e5-small` legge al massimo 512 token per chunk, circa 1.500–1.800 caratteri in italiano; quello che viene dopo non entra nella ricerca. Ho misurato su due vault (06/12/2026): fino a 1200 nessun chunk supera il limite, a 1500 il 4–5%, a 2000 il 33–39%, a 3000 il 51–79%
- **Gli indici già fatti continuano a funzionare; per usare i valori nuovi vanno rifatti.** Una conversazione salvata o un indice con valori fuori dall'intervallo nuovo (per esempio 2000) non dà errore: i cursori si fermano al limite, e una riga dice con che cosa è fatto l'indice
- **«Documenti per query» arriva a 15** (era 10; il predefinito resta 5): con chunk più corti ne servono di più per dare al modello la stessa quantità di testo (12 chunk da 1200 sono circa come 8 da 2000)
- Versione 1.16.3 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta l'indice che si vede

### Aggiunto
- **Il banner dice che cosa c'è nell'indice**: «📚 Knowledge Base ATTIVA · Ferrolago_Brain · 80 documenti | 229 chunks · indice del 05/12 16:38 · chunk 2000/200». Nelle statistiche della barra laterale: la sorgente (il percorso intero nell'aiuto), la data dell'indice e i parametri dei chunk
- **I dati dell'indice, scritti con l'indice** (`rag/index_info.py`, `rag/vector_store.py`: `set_index_info`, `get_index_info`): sorgente, tipo, documenti, chunk, dimensione e sovrapposizione, data e ora, chunk oltre il limite, secondi impiegati. Stanno nei metadati della raccolta di ChromaDB: se la raccolta si svuota o si ricrea spariscono con lei, e non possono restare vecchi. Per un indice costruito prima della 1.16.3 il numero dei documenti si ricava una volta dai chunk, e sorgente, data e parametri si mostrano come «non registrato»
- **Due righe prima del pulsante «Indicizza»**: se la sorgente scelta non è quella dell'indice, «l'indice di «X» (N documenti | M chunks) verrà sostituito»; se è la stessa ma i cursori sono cambiati, «l'indice è stato costruito con 2000/200: per usare i valori nuovi va rifatto»
- **Il conto dei chunk oltre il limite dell'embedder**, dopo ogni indicizzazione, con il tokenizer del modello già caricato; il limite si legge dal modello. Nelle statistiche, solo se sono più di zero: «75 chunk su 229 superano il limite dell'embedder: la loro coda non entra nella ricerca». Il conto costa 0,06 secondi su 392 chunk
- Test: `test_kb_index_visible` (21 test); i test non aprono più `knowledge_base/vectorstore` della repo (`tests/conftest.py`)

### Documentazione
- Manuale (intestazione, Cap. 9.1, 9.2, 9.4, 11.1, 14.1, 14.2, 14.3, 14.4, 18.2, Appendice A, B e C) e README

---
## [1.16.2] — 2026-11-10

Il ragionamento del modello (giro 10). Con `qwen3.6:35b-a3b` sull'Ollama della DGX le risposte tardavano 30–40 secondi perché il modello ragiona prima di rispondere, e l'Interface non aveva modo di spegnerlo.

### Aggiunto
- **L'interruttore «🧠 Ragionamento del modello»** nei ⚙️ Parametri della sidebar: **Spento** (predefinito), **Basso**, **Medio**, **Alto** (`ui/sidebar/llm_config.py`: `render_reasoning_level`). Per **Local (Ollama)** e **Remote host** ogni chiamata al modello porta `reasoning_effort` = `none`, `low`, `medium`, `high`: la chat, i bottoni socratici, il nudge, la generazione, la rigenerazione e l'aggiornamento progressivo della mappa, anche attraverso rizzo-pii (`core/llm_client.py`: `ReasoningOpenAILikeClient`, `reasoning_effort_for`; `create_client` lo passa anche alla factory del `GuardedClient`). Per il cloud (OpenAI, Anthropic, Gemini, «Custom») **nessun parametro in più**: l'interruttore non si mostra, al suo posto una riga che lo spiega. Il livello resta nella sessione, anche passando dal cloud e tornando. Test: `test_reasoning`
- **Una risposta vuota non lascia la chat muta** (`app.py`, `ui/chat.py`). Se il modello risponde senza testo (succede con Qwen acceso, che può ragionare fino al limite dei token), la domanda resta in chat con «🧠 **Senza risposta** — il modello ha ragionato senza arrivare a una risposta: riprova con il ragionamento spento o una domanda più semplice», si salva così e non viene rimandata al modello. Prima restava una risposta vuota

I modelli provati sull'Ollama della DGX (richieste dirette a `/v1/chat/completions`, 10/11/2026):

| Modello | Spento / acceso | Livelli Basso, Medio, Alto |
|---|---|---|
| `gpt-oss:120b` | sì | **sì** (442 / 616 / 1.893 token di ragionamento) |
| `qwen3.6:35b-a3b` | sì | no: solo acceso o spento |
| Gemma 4 | sì | no: solo acceso o spento |
| `llama3.2` (non ragiona) | `none` accettato, nessun errore | — |

Ollama accetta solo `reasoning_effort`: `think: false` nella richiesta OpenAI, `/no_think` nel testo e `PARAMETER think` nel Modelfile non funzionano.

### Cambiato
- Versione 1.16.2 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» presenta l'interruttore
- Con l'interruttore su Spento (il predefinito) a Ollama locale e al Remote host si manda `reasoning_effort: "none"`: i modelli che ragionano rispondono subito. Per riavere il comportamento della 1.16.1 su un modello che ragiona, scegli Alto

### Documentazione
- Manuale (intestazione, Cap. 1, 11.1, 12.2, 12.4, 13.2, Appendice A e B) e README: l'interruttore, la tabella dei modelli provati, «🧠 Senza risposta»

---
## [1.16.1] — 2026-11-08

Correzioni di sicurezza e dati: le sette voci scelte fra i possibili difetti trovati rileggendo il manuale contro il codice della 1.16.0 (giro 8). Niente funzioni nuove; con l'ibrido spento l'app si comporta come la 1.16.0, con questi difetti in meno.

> ⚠️ **Chi ha già indicizzato un vault** (Obsidian, LogSeq) con la 1.16.0 o prima ha nell'indice anche i file di `.obsidian/`, `templates/`, `.trash/`, `.archive/`, `logseq/bak/`, `logseq/version-files/`: **re-indicizzalo** («🔄 Indicizza Vault …») per toglierli. E chi ha un indice creato mentre il modello e5 non si caricava (nelle statistiche «🔤 Embedding: ChromaDB default») lo ritrova vuoto alla prima apertura con il modello a posto: va re-indicizzato anche quello.

### Corretto
- **Configurazione ibrida illeggibile: verso fuori casa non parte niente, da nessuna via** (`core/llm_client.py`, `core/pii_guard.py`: `HybridConfigBlockedClient`). Se la sezione `hybrid:` di `security_settings.yaml` non si leggeva, si bloccava solo il messaggio della chat: bottoni socratici, nudge, generazione e rigenerazione della mappa andavano al cloud in chiaro. Ora ogni chiamata verso fuori casa si blocca con lo stesso messaggio della chat («🛡️ Configurazione ibrida non valida, messaggio non inviato: …»); in casa (Ollama locale, LAN, Tailscale) tutto come prima. Test: `test_hybrid_error_side_calls`
- **«🔄 Reset e usa Cloud» azzera come «🔄 Nuova»** (`ui/conversation_reset.py`, una funzione sola per i due bottoni). Il reset del dialogo privacy azzerava solo messaggi e flag: restavano la memoria dei dati tolti, i riquadri «👁️ Cosa ha visto il modello» (per posizione: la chat nuova poteva mostrare quello della vecchia), i conteggi, la cache e lo storico socratici, la mappa e i contatori. Test: `test_privacy_reset`
- **Le esclusioni dei vault valgono anche nell'indicizzazione** (`rag/adapters/local_folder.py`, `rag/vault.py`: `list_files`, `exclusion_patterns`). `LocalFolderAdapter` ignorava `exclude_patterns`: i file di `.obsidian/`, `templates/`, `.trash/`, `logseq/bak/`… finivano nella KB, anche se il pannello non li contava. Ora conteggio, stima del tempo e indicizzazione usano la stessa lista; le esclusioni del tipo di vault valgono anche da «Percorso cartella» e dalla ricarica di una conversazione; il nome si confronta con le cartelle dentro il vault, non con una parte del percorso intero. Test: `test_vault_excludes`
- **Un modello degli embedding che non si carica non svuota mai le KB** (`rag/embeddings.py`: `embedding_unavailable`, `rag/vector_store.py`, `rag/manager.py`, `core/kb_chat_indexer.py`). Un errore nel caricamento di e5 (anche passeggero) cambiava il tag in `chromadb_default` e la KB documentale e la KB Chat venivano svuotate, e di nuovo al ritorno del modello. Ora il tag è sempre quello del modello configurato e non si passa mai a un altro embedding: se il modello non si carica le KB non si aprono, non si indicizzano e non si svuotano; l'app lo dice («🧮 Il modello degli embedding … non si carica …») e la chat prosegue senza KB. Eliminare una conversazione toglie ancora i suoi pezzi dalla KB Chat. Si riprova a caricare il modello dopo un minuto. Test: `test_embedding_failure_keeps_kb`
- **Carica ed Elimina per identificativo** (`ui/sidebar/conversations.py`). Il menu «Carica» usava l'etichetta (data, modello, numero di messaggi) come valore: con due conversazioni con la stessa etichetta si caricava o si **eliminava** sempre la prima. Ora il valore è l'identificativo; l'etichetta si mostra soltanto. Test: `test_conversations_by_id`
- **«🗑️ Cancella storico» funziona** (`ui/socratic/history_widget.py`). Dava `StreamlitAPIException` (si scriveva la chiave della casella «Conferma cancellazione» dopo averla creata) e la cancellazione non si salvava. Ora sta nel callback del bottone, toglie la conferma e fa salvare la conversazione. Test: `test_clear_socratic_history`
- **L'installer Windows su un computer pulito** (`installer/INSTALLA_DeepAiUG.bat`). La cartella `%USERPROFILE%\DeepAiUG` si creava dopo i download di Python e Ollama, che si salvano lì dentro: senza Python o senza Ollama l'installazione falliva. Ora si crea per prima, con un errore chiaro se non si può. Inoltre: Ollama si cerca anche in `%LOCALAPPDATA%\Programs\Ollama` (dove lo mette `OllamaSetup.exe`, la stessa cartella aggiunta al PATH), il Python trovato nel PATH si prova (almeno 3.10: l'alias del Microsoft Store si scarta), e dopo l'installazione di Python si controlla che l'eseguibile ci sia. **Non provato su Windows**: test sul testo dello script (`test_windows_installer`); la prova su un Windows pulito resta da fare

### Cambiato
- Versione 1.16.1 (`config/constants.py`, `pyproject.toml`); il banner «✨ Novità» descrive le correzioni
- Il tag del modello degli embedding non è più calcolato caricando il modello: la stima del tempo di indicizzazione non lo carica più da sola

### Documentazione
- Manuale (intestazione, Cap. 3.3, 9.3, 13, 14, 15, 16, 18, 20, 21, Appendice B) e README allineati alle correzioni; tolti dall'Appendice B i «possibili difetti» corretti
- **Manuale rivisto per intero contro il codice** (giro 8, prima delle correzioni) (`MANUALE_DeepAiUG.md`, tutti i capitoli e le appendici): testi a schermo presi dal codice, niente che il codice non fa. Le correzioni principali:
  - **aggiornamento e sezione `hybrid:`** (Cap. 4.1, 21.2-21.3): l'updater preserva `security_settings.yaml`, quindi chi aggiorna non ha la sezione e l'ibrido resta spento; i passi per aggiungerla a mano. Scritto anche che l'updater non copia `docs/`, `tests/`, README, manuale e CHANGELOG, sovrascrive `.streamlit/` e tiene un solo backup delle conversazioni, senza data
  - **destinazione reale ovunque** (Cap. 10, 11, 12, 13, 14, 15, 18, 20): blocchi, banner, titolo, bordo, allegati e caricamento delle conversazioni guardano «in casa / fuori casa», non l'etichetta; tolte le frasi della 1.15.x sul Remote host su Internet «solo avvisato»
  - **messaggi esatti** di blocchi, errori d'invio («⚠️ Non inviata», «⛔ Rifiutata»), bottoni socratici, mappa, KB, KB Chat, export e sezione Annona
  - **ambiente ibrido** (Cap. 21): il testo vero di «rizzo-pii non risponde», la modalità definitiva che blocca solo se ci sono dati, la configurazione illeggibile che blocca solo la chat, `on_service_down.local` senza effetto, il badge che conta tutto il testo partito, il gateway che manda ad Annona anche system prompt e cronologia, e il **registro di Annona 0.1.3** che può contenere in chiaro i percorsi di file inventati dal modello
  - **limiti noti** nell'Appendice B: l'avviso rosso del blocco che sparisce al rerun mentre il testo resta nella casella (correzione prevista in una 1.16.x) e il riquadro allegati che non si svuota; le esclusioni dei vault, la KB svuotata se il modello e5 non si carica e «Reset e usa Cloud» erano scritti come limiti e sono corretti in questa versione (sopra, «Corretto»)
  - configurazione (Cap. 6): esempi YAML uguali ai file, chiavi `local`/`folder_path`, il client scelto dal `name` del provider, «Custom» con `base_url` vuoto non utilizzabile, `.env` letto solo per le chiavi API, `connection_timeout` senza effetto
  - Appendice A con i valori dell'ambiente ibrido; indice e intestazione aggiornati
- **README** allineato al codice: lo streaming vale per tutti i provider (la riga «Cloud: In arrivo» era della 1.6.0), Python 3.10+, installazione dagli installer veri e da `requirements.txt` (Poetry non supportato), embedding senza Ollama, struttura delle cartelle della 1.16.0, Mappa Sessione e ambiente ibrido fra le funzioni
- `docs/SPEC_v1.16.0_hybrid.md` §8: il testo del blocco «rizzo-pii non risponde» com'è nel codice
- CHANGELOG `[1.16.0]`, «Limiti»: la tabella vive in memoria per la sessione, non «durante la chiamata» (corretto dopo il rilascio)

---
## [1.16.0] — 2026-11-06

Ambiente ibrido, **opzionale e spento per default** (sezione `hybrid:` di `security_settings.yaml`): con l'ibrido spento l'app si comporta come la 1.15.4, salvo la destinazione reale (sotto, «Cambiato»). Provata dal vivo con rizzo-pii vero e OpenAI: al fornitore solo segnaposto, nella chat e con «Limiti», e la risposta torna con i valori veri. Dettagli in `docs/SPEC_v1.16.0_hybrid.md` e nel Capitolo 21 di `MANUALE_DeepAiUG.md`.

### Aggiunto
- **rizzo-pii prima del cloud** (`core/pii_client.py`, `core/pii_guard.py`, `GuardedClient` dentro `create_client()`): verso fuori casa partono solo i segnaposto (`[FULLNAME_1]`, `[CF_1]`…), system prompt compreso, in una chiamata sola; la risposta, anche in streaming, torna con i valori veri ripristinati in locale. Coperte tutte le vie verso il modello: chat, bottoni socratici, nudge, generazione e rigenerazione della mappa, mappa progressiva. rizzo-pii giù, in modalità definitiva o con risposta rotta → **niente parte** e il testo torna nella casella. La tabella segnaposto → valore vive solo in memoria, per la sessione: mai su disco, in log, cronologia, KB Chat o export
- **Annona in sola lettura** (`core/annona_client.py`, `core/annona_bridge.py`, sezione «🧭 Annona» della sidebar): stato, ultime decisioni del registro (mai il testo) e verifica della catena; Annona giù → la sidebar lo dice e l'app procede; le risposte da fuori casa portano «📒 non registrato in Annona»
- **Gateway di Annona, sperimentale** (`mode: gateway`): verso fuori casa decide, redige, chiama il modello e registra Annona; si perdono streaming, scelta del modello e chiavi dell'Interface. Annona giù, senza policy, in errore o `held` → niente parte. Le chiamate che non passano da Annona passano da rizzo-pii o, con rizzo-pii spento, si bloccano
- **Nella chat**: il dialogo privacy offre «🛡️ Procedi con anonimizzazione»; il badge «🛡️ N dati tolti prima dell'invio» (si salva il solo numero); il riquadro «👁️ Cosa ha visto il modello» (solo nella sessione corrente, non si salva)
- **L'errore del cloud resta visibile** accanto alla domanda, segnata «non inviata» o «rifiutata», anche dopo il rerun; la risposta interrotta a metà non si salva
- `config/hybrid_settings.py` (lettore della sezione `hybrid:`: errori espliciti, `on_service_down.cloud` fisso a `block`), `NOTICE` (rizzo-pii MIT con la nota AGPL sui binari, Annona Apache-2.0, la dichiarazione «non retribuito»), `.graphifyignore`
- Test con servizi finti (rizzo-pii, Annona e cloud simulati; conversazioni in cartelle temporanee): `test_pii_client`, `test_annona_client`, `test_egress`, `test_hybrid_settings`, `test_pii_guard`, `test_pii_guard_app`, `test_egress_labels`, `test_cloud_error_visible`, `test_annona_panel`, `test_annona_gateway`, `test_pii_badge`, `test_gateway_side_calls`

### Cambiato
- **La destinazione reale** (`core/egress.py`, `classify_destination()`): blocchi di KB, KB Chat, allegati e immagini, anonimizzazione, dialogo privacy, icone 🔒, bordo e titolo guardano dove va davvero il testo, non l'etichetta. Cloud OpenAI/Anthropic/Google sempre fuori casa; loopback, LAN e Tailscale in casa; **un Remote host su IP pubblico ora si comporta come il cloud** (prima riceveva KB e allegati con il solo banner «Host esterno»), anche con l'ibrido spento; nel dubbio (nome non risolvibile, URL rotto) si blocca

### Corretto (dalla prova dal vivo)
- **Il gateway di Annona non resta muto** (`core/annona_bridge.py`, `AnnonaGatewayEmpty`): nella prova, Annona offriva gli strumenti al modello, `llama3.2:3b` tentava `explorer`, Annona lo tratteneva e la bolla restava vuota. Ora una risposta vuota non crea la bolla: la domanda resta in chat con «🧭 Senza risposta» e, se nel passo c'è un `tool_call` trattenuto, il nome dello strumento. Annona 0.1.3 non permette di non offrire gli strumenti (nessun campo in `/api/kernel/ask`; `read-nothing` li nega senza toglierli): scritto come limite nel manuale
- **I valori già tolti si tolgono sempre** (`core/pii_memory.py`, `PIISessionMemory`): nella prova dei casi di Giacomo, in «Limiti» il nome «Paolo» è uscito in chiaro due volte, perché rizzo-pii alla seconda passata sul testo del modello non l'ha riconosciuto. Ora il guard tiene in memoria, per la sessione, i valori già tolti: si coprono per confronto di testo con lo stesso segnaposto prima di rizzo-pii, i dati nuovi si rinumerano dopo i noti, il ripristino usa la tabella unita. Si azzera con «Nuova», al cambio di conversazione e alla chiusura della sessione; mai su disco. Test: `test_pii_session_memory`
- **I segnaposto spiegati al modello** (`core/pii_guard.py`, `PLACEHOLDER_NOTE`): il modello commentava i segnaposto e, ripristinata, la frase diventava «l'uso di segnaposto (ad esempio, Mario Rossi, via Garibaldi)». Con il guard il system prompt ha ora una riga: usali così come sono, senza commentarli né inventare valori. Passa da rizzo-pii nella stessa chiamata e il ripristino non la tocca. Test: `test_placeholder_instruction`
- **Il testo rimesso nella casella dopo un blocco ci resta** (`app.py`): prima spariva al primo rerun, anche per un'azione nella sidebar, e «Invia» partiva a vuoto. Ora la casella ha una chiave e il testo resta finché non invii di nuovo o non la svuoti tu; lo rimettono anche i blocchi prima dell'invio (modello, chiave, KB fuori casa, URL bloccato, configurazione ibrida illeggibile) **Nel browser vero** (giro 7c) spariva ancora spostando la temperatura: il form aveva `clear_on_submit=True`, che svuota la casella nel browser e al rerun successivo copre il testo rimesso dal server. Ora il form non si svuota da sé; la casella la svuota il server dopo un invio partito. Verificato nel browser con l'app avviata da una copia pulita: blocco, temperatura spostata due volte, chiave mostrata, Configurazione chiusa, cambio di connessione → il testo resta; invio riuscito → la casella si svuota e non torna
- **La domanda bloccata non resta nella stima dei token**: tolta dalla chat, esce anche dal contatore «🪙 Token»
- **Niente chiamate a huggingface.co all'avvio con il modello già sul disco** (`rag/embeddings.py`, `load_sentence_transformer()`): prima `SentenceTransformer` faceva oltre trenta richieste a ogni avvio; ora dalla cache si carica con `local_files_only=True` e si va in rete solo al primo uso o con la cache incompleta, con una riga nel terminale. Test: `test_restore_input`, `test_embeddings_offline`

### Limiti
- **Pseudonimizzato non è anonimo** (GDPR): la tabella dei valori veri esiste sul computer, in memoria per tutta la sessione (si azzera con «Nuova», al caricamento di una conversazione e alla chiusura della scheda; mai su disco). *Correzione di documentazione dell'08/11/2026, dopo il rilascio: la prima versione di questa voce diceva «durante la chiamata», com'era prima del giro 7b*
- **Il contesto si perde**: il modello vede `[FULLNAME_1]`, non chi è; la numerazione vale per la sessione, solo per le forme che rizzo-pii ha già tolto
- **rizzo-pii su codice e testo tecnico** toglie troppo; importi, date e URL si tolgono per default (`exclude_tags` per lasciarli)
- **Con il gateway** la domanda arriva ad Annona in chiaro su loopback e Annona scrive il testo del passo nel suo log
- **RAG e upload verso il cloud restano bloccati**, anche con rizzo-pii
- **Dalla prova dal vivo**: una data come «12 novembre» può diventare due segnaposto e il modello leggerli come giorno e ora; una seconda passata (es. «Limiti») anonimizza il testo del modello, che può avere forme che rizzo-pii non riconosce (una data storpiata è uscita in chiaro); il fornitore conserva input e output nei suoi log, a soli segnaposto
- Le prestazioni di rizzo-pii con cronologie lunghe sono da misurare

---
## [1.15.4] — 2026-11-06

Versione di sole correzioni, dall'audit `docs/AUDIT_pre_v1.16.0.md` (ramo `feat/hybrid-pii-annona`).

### Corretto
- **Blocchi di codice e «[object Object]»** (`ui/chat.py`, `ui/styles.py`): copiando dalla chat il codice scritto dal modello (es. Python) e incollandolo in un editor comparivano scritte «[object Object]». Causa: il Markdown veniva convertito in HTML (`markdown_it`) e `st.markdown` lo rileggeva come Markdown; alla prima riga vuota del codice il blocco HTML si chiudeva, il resto diventava un blocco annidato e il frontend di Streamlit scriveva «[object Object]», anche nel testo copiato. Ora la bolla è un contenitore Streamlit con `key` e il contenuto passa a `st.markdown` nativo (lo stesso dello streaming), senza HTML grezzo; il CSS delle bolle è sulle classi `st-key-*-bubble-N`
- **«🗑️ Elimina» non toglieva la chat dalla KB Chat** (`core/kb_chat_indexer.py`, `ui/sidebar/conversations.py`): veniva cancellato solo il file, i pezzi indicizzati restavano recuperabili dalla ricerca e la chat spariva dal pannello di gestione. Nuova `delete_conversation_and_kb()`: prima i chunk, poi il file. «🗑️ Elimina» ora chiede conferma
- **«🔄 Aggiorna KB Chat» toglie le chat orfane** (`remove_orphan_chats_from_kb()`): file eliminato o `includi_in_kb` spento. Decide chat per chat dal file; nel dubbio (file illeggibile) tiene
- **Il modello in testata era quello della sidebar, non quello che aveva risposto** (`app.py`, `core/conversation.py`, `core/persistence.py`, export): cambiando modello dopo una risposta, il salvataggio scriveva in testa il modello e il provider scelti in quel momento (es. «gpt-4o-mini» per una chat a cui aveva risposto `llama3.2:3b`), e il pannello KB lo mostrava. Ora ogni risposta registra anche `provider`; la testata prende modello e provider dall'ultima risposta (`conversation_models()`), con `models_used` se hanno risposto più modelli; senza risposte resta la sidebar. Per le chat vecchie lista, pannello KB ed export ricavano il modello dai messaggi, senza riscrivere i file; il provider resta vuoto se non è ricavabile
- **Indicizzazione in errore sulle GPU che torch non supporta** (`rag/embeddings.py`): con `torch 2.13.0+cu130` (sm_75 e superiori) `torch.cuda.is_available()` risponde True anche su una MX250 (sm_61), `SentenceTransformer` sceglieva la GPU e «🔄 Aggiorna KB Chat» e l'indicizzazione fallivano in `torch.gather` («no kernel image»). Ora `select_device()` usa `cuda` solo se l'architettura della scheda è nella `get_arch_list()` di torch (anche via stessa generazione o PTX), altrimenti `cpu`; ogni errore nel controllo → `cpu`; `DEEPAIUG_EMBEDDINGS_DEVICE=cpu|cuda` forza la scelta; una riga nel terminale dice device e motivo. Non era una regressione della 1.15.4

### Aggiunto
- **`LICENSE`** (MIT): il README lo citava ma il file mancava
- **`requirements-dev.txt`** con `pytest`, e `tests/conftest.py`: i test girano con `venv/bin/python -m pytest`, sempre su CPU (con la build di torch installata alcune GPU, es. MX250, davano «CUDA error: no kernel image» negli embedding)
- Test: `tests/test_chat_render.py` (AppTest), `tests/test_delete_kb_chat.py`, `tests/test_embeddings_device.py`, `tests/test_conversation_model_label.py`
- `graphify-out/` nel `.gitignore`

### Documentazione
- **`MANUALE_DeepAiUG.md`** allineato alla v1.15.4: tutte le voci di gravità alta e media dell'audit (limiti privacy scritti come stanno, limite file reale 200 MB, Anthropic/Google con pacchetti aggiuntivi, Windows, Poetry non supportato, KB con una sola sorgente attiva, finding di sicurezza, ecc.)

### Note
- **Limiti noti ancora aperti** (scritti nel manuale): il widget allegati non si svuota dopo l'invio né con «Nuova»; `MAX_FILE_SIZE_MB` non è controllato; Anthropic e Google richiedono `datapizza-ai-clients-anthropic` / `-google`; un Remote host su IP pubblico riceve KB, allegati e immagini con il solo banner «Host esterno»; una chat caricata e poi usata sul cloud manda tutta la cronologia

---
## [1.15.3] — 2026-08-04

### Aggiunto
- **Vision local-only (ADR-0001)**: le immagini allegate in chat vengono ora inviate davvero ai modelli vision (es. LLaVA, Moondream) — chiuso il TODO Vision di `app.py`. L'input passa al client Ollama esistente come lista `[TextBlock, MediaBlock...]` di Datapizza (nuovo helper `build_media_blocks` in `core/llm_client.py`), nessuna modifica al client
- Funzionalità attiva **solo su Local (Ollama) / Remote host**: verso i provider cloud l'upload immagini resta bloccato (policy privacy-first)
- **Immagini effimere**: mai persistite in conversazioni, KB o vault — nella cronologia restano solo i nomi dei file allegati
- Decisione e collaudo documentati in `docs/adr/ADR-0001-vision-mediablock-local-only.md`

### Note
- Ramo testuale invariato (regressione zero): senza immagini, o con modello non-vision, il prompt resta una stringa come prima; se la costruzione dei MediaBlock fallisce, fallback automatico al percorso testuale con warning a log, senza rompere lo streaming
- **Bug noto (preesistente)**: "Nuova conversazione" non ripulisce visivamente il widget allegati finché non si ricarica la pagina — da affrontare in branch dedicato

---
## [1.15.2] — 2026-07-13

### Sicurezza
Audit di sicurezza completo su branch dedicato (`security-audit-1.15.1`). 12 finding analizzati (0 Critical, 4 High, 4 Medium, 4 Low), nessuna RCE. Fix applicati con verifica funzionale per ciascuno.

**High**
- **Blocco cloud esteso a KB Chat (H2)**: il blocco privacy-first verso il cloud controllava solo `use_knowledge_base`. Ora copre anche `use_chat_kb`: le conversazioni locali indicizzate non vengono più inviate al provider cloud in silenzio
- **SSRF — classificatore URL e blocco metadati cloud (H1a-H1d)**: nuovo modulo `core/url_validator.py` che classifica gli host (loopback/private/link-local/public). Blocco degli endpoint metadati cloud (`169.254.0.0/16`) su tutti i punti di egress: fetch modelli remoti, creazione client chat, adapter MediaWiki e DokuWiki. Per DokuWiki il check precede l'invio delle credenziali. Range CGNAT/Tailscale (`100.64.0.0/10`) riconosciuto come rete fidata
- **Banner privacy onesti (H3a, H3b)**: i banner di connessione riflettono ora la destinazione reale dell'URL (`classify_url`) invece dell'etichetta della modalità. Corretto un testo fuorviante che dichiarava falsamente che i contenuti locali non venivano inviati al cloud

**Medium**
- **HTML injection nel renderer chat (M1)**: disabilitato il rendering di HTML grezzo (`html=False`, le tabelle restano attive) ed escape dei nomi dei file allegati
- **Permessi API key (M2)**: le chiavi salvate in `secrets/` ora hanno permessi `0600` (solo proprietario)
- **Migrazione PyPDF2 → pypdf (M4a)**: sostituita la libreria PDF deprecata con `pypdf` manutenuto
- **Aggiornamenti di sicurezza dipendenze (M4b)**: `streamlit` 1.53.1 e `python-dotenv` 1.2.2 (CVE note); tutte le dipendenze pinnate con `==` per build riproducibili

### Note
- **Rischi accettati/documentati**: limiti TOCTOU/DNS-rebinding e IPv4-only del classificatore URL (adeguati allo scopo di bloccare gli endpoint metadati); finding Low L1/L2/L4 valutati come falsi positivi allo stato attuale
- **Rimandato a v2.0**: allowlist di host fidati configurabile (utile in scenari multi-utente/deployer)
- Nessuna modifica al comportamento per l'uso legittimo (Ollama locale, host in LAN, Tailscale): i fix bloccano solo gli endpoint metadati cloud e rendono onesta la UI

---

## [1.15.1] — 2026-05-06

### Fix
- **Installer/updater bloccati visivamente durante `pip install -r requirements.txt`**: tutti i 6 script (`installa_*` + `aggiorna_*` Linux/Mac/Windows) redirigevano l'output di pip su file di log silenzioso. Con l'aggiunta di `sentence-transformers` in v1.15.0 (porta `torch` come transitiva, ~250 MB - 1 GB), pip può richiedere 5-15 minuti — durante i quali l'utente vedeva il terminale "bloccato" e premeva Ctrl+C
- Output pip ora visibile a schermo (con `tee -a $LOG` su Linux/Mac, no redirect su Windows) — l'utente vede le barre di download in tempo reale
- Banner di avviso prima del comando: "ATTESA LUNGA possibile (5-15 min, fino a 30) — NON CHIUDERE LA FINESTRA"
- Aggiunto flag `--prefer-binary` per privilegiare wheel pre-compilati ed evitare build da source di alcune transitive
- Rimosso flag `--quiet` dagli script di update (mascherava lo stato)
- Aggiunti `if [[ $PIP_RC -ne 0 ]]` / `if !errorlevel! neq 0` con exit pulito + log esplicito sull'errore di pip

### Modificato
- `installer/INIZIA-QUI.txt`: nota in apertura sul tempo di installazione post v1.15.0

### Note
- Nessuna modifica al codice runtime. Solo installer/updater + bump versione
- v1.15.1 è una patch dedicata interamente alla UX dell'installer: errore funzionale di v1.15.0 emerso al primo test su laptop secondario (terminale appariva bloccato durante il download di torch)

---
## [1.15.0] — 2026-05-06

### Aggiunto
- **Embedding multilingua per RAG**: ChromaDB ora usa `intfloat/multilingual-e5-small` al posto del default `all-MiniLM-L6-v2` (principalmente inglese). Migliora significativamente la qualità del retrieval su contenuti italiani (vault, wiki, cartelle, Chat-KB)
- Nuovo modulo `rag/embeddings.py` con helper, EmbeddingFunction ChromaDB-compatible, singleton e fallback graceful
- Strategia prefix `passage:` per i documenti in indicizzazione e `query:` per le query (richiesta dai modelli e5 per retrieval ottimale)
- Costante `DEFAULT_EMBEDDING_MODEL` in `config/constants.py` + override via env var `DEEPAIUG_EMBEDDING_MODEL` (es. `intfloat/multilingual-e5-base` per qualità superiore)
- Migration check automatico nelle collection ChromaDB: rileva mismatch del modello di embedding e ricrea la collection (re-indicizzazione richiesta). Tratta anche le collection legacy senza il campo `embedding_model` come "da migrare" (presumibilmente costruite con MiniLM pre-1.15.0)
- Indicatore del modello embedding attivo nelle statistiche KB della sidebar (utile per debug e verifica)
- **Banner stima tempo di indicizzazione** prima dello start, adattivo al modello attivo. Compare per tutti i tipi di sorgente: cartella locale, vault Obsidian/LogSeq/Notion, MediaWiki, DokuWiki. Usa fattori secondi/file specifici per ciascun modello (`e5-small`, `e5-base`, `e5-large`, `MiniLM-L12`, default ChromaDB) e per le wiki considera anche il delay HTTP. Sopra i 5 minuti aggiunge l'etichetta "operazione lunga". Stessa stima viene usata anche nel banner di **ri-indicizzazione al caricamento conversazione** (`_show_load_warning` in `ui/sidebar/conversations.py`), prima hardcoded a `0.4 s/file` ora allineato agli helper centralizzati
- Helper `get_seconds_per_file()`, `get_seconds_per_wiki_page()`, `format_eta()` in `rag/embeddings.py`
- Vettori normalizzati (`normalize_embeddings=True`) per cosine similarity ottimizzata

### Modificato
- `rag/vector_store.py`: `_init_store` con embedding_function multilingua + migration; `add_chunks` pre-computa embedding con prefix "passage:"; `clear` preserva embedding_function
- `core/kb_chat_indexer.py`: stesso pattern applicato alla collection `deepaiug_chat_kb`
- `requirements.txt`: aggiunto `sentence-transformers>=2.2.0` (porta `torch` come dipendenza transitiva)

### ⚠️ Breaking change (semantico, non API)
- Le collection ChromaDB esistenti pre-1.15.0 contengono vettori MiniLM inglese: dopo l'aggiornamento le query verranno embedded con e5 in spazio vettoriale diverso → risultati casuali. **L'utente deve re-indicizzare** cliccando "Indicizza" sui propri vault/wiki/cartelle e "🔄 Aggiorna KB Chat" per la KB epistemica
- Al primo avvio post-aggiornamento il modello e5 viene scaricato da HuggingFace (~118 MB, una sola volta, cached in `~/.cache/huggingface/`)

### Fix
- **Caricamento chat archiviate con KB su Remote host**: il check privacy in `ui/sidebar/conversations.py` trattava erroneamente "Remote host" come Cloud, bloccando il caricamento. Solo "Cloud provider" deve bloccare (`is_cloud = connection_type == "Cloud provider"` invece del precedente `!= "Local (Ollama)"`). Anche l'icona 🔒 sul selettore conversazioni ora compare solo per Cloud, non per Remote

### Note
- Indicizzazione ~1.5× più lenta per il modello più ricco; ricerca pochi ms più lenta per query (trascurabile)
- Fallback automatico a default ChromaDB se `sentence-transformers` non disponibile (warning a console, sistema funzionante con qualità ridotta)
- Documentazione tecnica completa in `docs/SPEC_v1.15.0_multilingual_embeddings.md`

---
## [1.14.4] — 2026-05-06

### Fix
- Sidebar: la sezione Knowledge Base (sorgenti wiki + vault) era nascosta dentro l'expander "⚙️ Configurazione" (chiuso di default) e diventata di fatto invisibile dopo v1.12.0
- Spostata in un proprio expander dedicato `📚 Knowledge Base (Wiki / Vault)` aperto di default
- Aggiunta caption con elenco delle sorgenti disponibili (Cartella locale, MediaWiki, DokuWiki, Obsidian Vault, …) anche quando il toggle "Usa Knowledge Base" è off, per migliorare la discoverability senza dover attivare la KB

### Note
- Intervento puramente UX: nessuna modifica a routing wiki/vault, gate privacy o logica di retrieval
- Toggle `🔍 Usa Knowledge Base` invariato — resta come interruttore esplicito e gate del warning privacy su Cloud provider

---
## [1.14.3] — 2026-04-04

### Aggiunto
- Typing indicator animato (tre pallini bounce teal) visibile durante la generazione della risposta
- Scroll automatico a fondo pagina al termine dello streaming
- Cursore lampeggiante `▌` durante lo streaming della risposta
- Loop di streaming manuale con `st.empty()` al posto di `st.write_stream()` per supportare indicatori UX

### Note
- Ultimo rilascio del ciclo v1.x — il progetto entra in maintenance mode
- Nessuna modifica alla logica applicativa: intervento puramente UX/CSS/JS

---
## [1.14.2] — 2026-04-03

### Aggiunto
- Flag `vault_used` nel JSON conversazione: marca le chat condotte con vault attivo
- Icona 🧠 nel selettore conversazioni per chat che hanno usato un vault
- Getter `get_vault_used()` in `core/persistence.py` con fallback retrocompatibile
- Test unitari per `get_vault_used()` (default False, True esplicito, False esplicito)

### Retrocompatibilita
- Chat salvate prima di v1.14.2 senza campo `vault_used` vengono lette normalmente (default `False`)

---
## [1.14.1] — 2026-03-16

### Fix
- KB Chat sidebar: riordino sezioni (includi → aggiorna → gestione → usa)
- Aggiunte caption contestuali su tutti gli elementi KB Chat
- Bulk-flag per chat pre-v1.14.0: selezione multipla con rilevanza di default

## [1.14.0] — 2026-03-16

### Aggiunto
- Chat salvate come Knowledge Base epistemica: le conversazioni flaggate
  diventano sorgente RAG consultabile nelle sessioni future
- Schema `kb_metadata` nel JSON delle chat (includi_in_kb, rilevanza, tipo, note)
- Sezione "Includi nella Knowledge Base" nel dialog di salvataggio (sidebar)
- Collection ChromaDB separata `deepaiug_chat_kb` per le chat indicizzate
- Boost retrieval per rilevanza (1.0 / 1.15 / 1.30)
- Pannello gestione KB in sidebar: vista tabellare, modifica metadati inline,
  rimozione dalla KB senza eliminare la chat
- Toggle "Usa KB Chat" con filtro per tipo nel retrieval
- Pulsante "Aggiorna KB Chat" per re-indicizzazione manuale
- Icone nel selettore chat: 📚 / 📚⭐ / 📚⭐⭐ per rilevanza
- File `chat_kb_meta.json` per timestamp ultima indicizzazione
- Test suite completa (23 test) in `tests/test_kb_chat_indexer.py`
- Documentazione utente in `docs/manuale_utente_kb_chat.md`

### Retrocompatibilita
- Chat esistenti senza `kb_metadata` vengono lette normalmente con default sicuri

---

## [1.13.9] — 2026-03-09

### Fix
- Ogni esplorazione socratica ora mostra il modello che l'ha generata,
  non il modello attualmente selezionato nella sidebar
- Cache modello dedicata per ogni esplorazione (socratic_model_{action}_{idx})

### Modificato
- ui/socratic/buttons.py: _get_model_cache_key(), salvataggio modello
  in tutti e 5 i generate_*(), _render_model_timestamp() con priorità
  cache specifica

---

## [1.13.8] — 2026-03-09

### Fix
- Nome modello nei bottoni socratici ora mostra il modello che ha
  generato quella risposta, non il modello attualmente selezionato
- Cambiare modello nella sidebar non altera più il footer delle
  risposte già generate

### Modificato
- ui/chat.py: passa model_used a render_socratic_buttons()
- ui/socratic/buttons.py: _render_model_timestamp() accetta model_name
  esplicito con fallback a current_model

---

## [1.13.7] — 2026-03-08

### Aggiunto
- Conferma a 2 step prima del caricamento conversazioni con vault pesante
  (>=50 file): bottoni "✅ Procedi" / "❌ Annulla" con avviso e stima tempo
- Icone vault specifiche nelle conversazioni salvate:
  🧠🟣 Obsidian, 🧠🟤 LogSeq, 🧠⬛ Notion (sostituisce 📁 generico)

### Modificato
- core/persistence.py: kb_folder_path esposto in list_saved_conversations()
- ui/sidebar/conversations.py: _get_conversation_icon() con detect_vault_type()
- ui/sidebar/conversations.py: logica caricamento con _has_heavy_kb() e pending_load_id

---

## [1.13.6] — 2026-03-08

### Fix
- _progress_cb: firma universale (*args) compatibile con tutte le fasi
  di indicizzazione (caricamento documenti + batching ChromaDB)
- Stima tempo ri-indicizzazione corretta: ~0.4s per file invece di 0.01s
  con formattazione automatica in secondi/minuti

---

## [1.13.5] — 2026-03-08

### Aggiunto
- Avviso informativo prima del caricamento conversazioni con KB attiva:
  mostra tipo vault, numero file e stima tempo ri-indicizzazione
- Progress bar durante la ri-indicizzazione al caricamento conversazione
- Aggiornamento automatico stato vault in session_state dopo ri-indicizzazione

### Modificato
- ui/sidebar/conversations.py: _show_load_warning() + progress_callback
  in _load_conversation()

---

## [1.13.4] — 2026-03-08

### Fix
- **ChromaDB batch limit**: indicizzazione di vault e cartelle grandi
  non crasha più (ValueError: Batch size exceeded).
  I chunk vengono ora inseriti in batch da 500 elementi.

### Aggiunto
- Progress bar in tempo reale durante l'indicizzazione —
  mostra chunk processati e numero di batch
- Parametro progress_callback in add_chunks() (rag/vector_store.py)
  per aggiornamenti dal backend senza accoppiamento UI
- Propagazione callback attraverso index_documents() → add_chunks()

### Modificato
- rag/vector_store.py: batching ChromaDB con CHROMA_BATCH_SIZE = 500
- rag/manager.py: index_documents() propaga progress_callback
- ui/sidebar/knowledge_base.py: _sync_source() con st.progress bar

---

## [1.13.3] — 2026-03-08

### Modificato
- _render_vault_config(): banner "Vault rilevato" ripristinato con st.info
  (era caption — ora coerente con _render_local_folder_config)

---

## [1.13.2] — 2026-03-08

### Aggiunto
- Vault Obsidian, LogSeq, Notion Export visibili nel dropdown anche
  in modalità YAML (selectable/fixed) — sempre disponibili in coda

### Modificato
- _render_source_selector(): estesa con vault types in coda alle sorgenti YAML

---

## [1.13.1] — 2026-03-08

### Aggiunto
- Vault Obsidian, LogSeq, Notion Export visibili direttamente nel dropdown "Tipo sorgente"
- Nuova funzione _render_vault_config() — UI dedicata per vault (senza checkbox manuali)
- Conteggio file automatico e caption estensioni al cambio percorso vault

### Modificato
- _render_custom_source_selector(): esteso con VAULT_TYPES (escluso 'folder')
- config/__init__.py: VAULT_TYPES e session key esportati da config direttamente

---

## [1.13.0] — 2026-03-07

### Aggiunto
- **F3 Vault Support**: riconoscimento automatico Obsidian, LogSeq, Notion Export
- Banner UI dedicato con icona e conteggio file per tipo vault
- Parser nativo .canvas Obsidian (estrae testo dai nodi)
- Aggiornamento incrementale vault basato su timestamp file
- Filtro file per tipo vault (esclude .obsidian/, logseq/bak/, ecc.)
- Costanti VAULT_TYPES in config/constants.py
- Nuovo modulo `rag/vault.py` con funzioni detect, scan, parse, update

### Modificato
- `ui/sidebar/knowledge_base.py`: flusso selezione con riconoscimento vault automatico
- `rag/adapters/local_folder.py`: supporto file .canvas in `_load_single_file()`
- `config/constants.py`: VERSION → 1.13.0

---

## [1.12.1] - 2026-03-03 — Fix installer Windows

### Fixed

- `installer/INSTALLA_DeepAiUG.bat`: aggiornamento PATH dopo installazione Ollama (fix popup "file non trovato")
- `installer/INSTALLA_DeepAiUG.bat`: sostituito WebClient con Invoke-WebRequest (fix errore DownloadProgressChanged)
- `installer/INSTALLA_DeepAiUG.bat`: stderr Ollama serve reindirizzato a nul (eliminato messaggio "handle is invalid")

---

## [1.12.0] - 2026-03-03 — Architettura Sidebar

### Changed

- Sidebar riorganizzata in 5 sezioni distinte con ordine fisso
- ⚙️ **Configurazione** in `st.expander` chiuso di default (connessione, modello, parametri, Knowledge Base)
- 💬 **Conversazione**, 🗺️ **Mappa Sessione**, 🧠 **Modalità Socratica**, 📤 **Export** — aperte di default
- Banner "Novità" ora dinamico: legge `VERSION` da `config/constants.py` invece di valore hardcoded
- `render_llm_config()` accetta parametro `container` per supporto expander
- `render_knowledge_base_config()` accetta parametro `container` con pattern `_container` a livello di modulo
- `render_socratic_mode_settings()` estratta come funzione indipendente

### 🔧 Modifiche Tecniche

- `ui/sidebar/llm_config.py`: +`container` param, return 8 valori (era 9), +`render_socratic_mode_settings()`
- `ui/sidebar/knowledge_base.py`: +`container` param, `_container` modulo per ~10 helpers privati
- `ui/sidebar/conversations.py`: Header rinominato "💬 Conversazione"
- `ui/sidebar/export_ui.py`: Header rinominato "📤 Export"
- `ui/sidebar/__init__.py`: +export `render_socratic_mode_settings`
- `app.py`: Sidebar ristrutturata con `st.sidebar.expander` + nuovo ordine 5 sezioni
- `config/constants.py`: VERSION → 1.12.0, VERSION_DESCRIPTION → "Architettura Sidebar"
- `config/branding.py`: default `news_banner.version` usa `VERSION` invece di stringa hardcoded
- `branding.yaml`: rimossi `text` e `version` hardcoded (delegati ai default dinamici)

### 📝 Note

- **Solo UI**: nessuna modifica alla logica applicativa, session_state o prompt socratici
- La logica session map (nudge, genera, rigenera) resta identica, solo riposizionata nella sidebar

---

## [1.11.1] - 2026-02-27 — Matrix Theme

### ✨ Nuove Funzionalità

- **🎨 Matrix Theme**: Tema visivo completo ispirato a The Matrix
  - Background scuro `#020c06` con scanlines CRT overlay
  - Palette teal/green: `#00d4aa` (primary), `#00ff41` (accent), `#c8ffd4` (text)
  - Glitch animation su titolo H1 (Cinzel serif)
  - Tipografia: Cinzel (H1), Exo 2 (H2/H3/chat), Share Tech Mono (bottoni/input/metric)
  - Chat bubbles, bottoni, input, selectbox, expander, metric, alert tutti stilizzati
  - Scrollbar personalizzata teal 3px
  - Matrix rain canvas animation (katakana + hex + simboli matematici, opacity 5.5%)
  - `branding.yaml`: `matrix_rain` (on/off) e `matrix_rain_intensity` (opacità) configurabili

### 📁 Nuovi File

```
.streamlit/config.toml   # Tema Streamlit nativo (primaryColor, bg, font monospace)
ui/style.py              # inject_matrix_style(), _inject_css(), _inject_matrix_rain()
```

### 🔧 Modifiche Tecniche

- `app.py`: +import `inject_matrix_style`, chiamata subito dopo `st.set_page_config()`
- `ui/__init__.py`: +import e +`__all__` entry per `inject_matrix_style`
- `config/constants.py`: VERSION → 1.11.1, VERSION_DESCRIPTION → "Matrix Theme"
- `config/branding.py`: +`MATRIX_RAIN_ENABLED`, +`MATRIX_RAIN_INTENSITY`, merge scalari in `load_branding()`
- `branding.yaml`: +`matrix_rain`, +`matrix_rain_intensity`

### 📝 Note

- **Solo stile**: nessuna modifica alla logica applicativa esistente
- Il tema Streamlit nativo (`.streamlit/config.toml`) imposta i colori base; il CSS custom in `ui/style.py` aggiunge tipografia, animazioni e dettagli
- La matrix rain usa `streamlit.components.v1.html()` con `height=0` per non occupare spazio nel layout

---

## [1.11.0] - 2026-02-24 — Branding + UX Polish

### ✨ Nuove Funzionalità

- **🎨 branding.yaml**: Titolo, icona e banner novità personalizzabili
  senza modificare il codice. Fallback silenzioso se file assente.
- **🤖 Nome modello + timestamp** negli output socratici (tutti e 5 i bottoni)
- **🤖 Nome modello + timestamp** nella mappa sessione
- **📊 Mappa collassabile**: expander sidebar per recuperare spazio
- **🔄 Bottone "Rigenera mappa"**: rigenera dopo ulteriori domande
- **📊 Bottone "Genera mappa"**: disponibile su conversazioni caricate

### 🐛 Bug Fix

- **Parser frecce vuote**: `_parse_llm_response()` riscritto con regex +
  separatori multipli (→, ->, :) + fallback testo grezzo.
  Nessuna freccia vuota con nessun modello.
- **Posizione nudge**: spostato dentro la sezione "Mappa sessione" in sidebar
- **Reset mappa su caricamento**: la mappa della sessione precedente
  non resta più visibile quando si carica un'altra conversazione

### 🔧 Modifiche Tecniche

- `branding.yaml` (root): Nuovo file configurazione personalizzazione UI
- `config/branding.py`: `load_branding()` + 6 costanti modulo (APP_TITLE, APP_ICON, APP_SUBTITLE, NEWS_BANNER_*)
- `config/__init__.py`: +12 export (6 branding + 4 session map da costanti precedenti)
- `app.py`: Valori hardcoded sostituiti con costanti branding, nudge spostato in sidebar
- `ui/socratic/buttons.py`: +`_render_model_timestamp()` in 5 expander
- `ui/socratic/session_map.py`: Parser riscritto con `re.match`, `import re` al top
- `ui/sidebar/session_map_widget.py`: +`render_generate_map_button()`, expander collassabile, popover tooltip, parametro `model_name`
- `ui/sidebar/conversations.py`: Reset stato F2 su caricamento conversazione

---

## [1.10.0] - 2026-02-23 — Mappa Sessione (F2)

### Filosofia
I bottoni socratici (v1.8.0) restituiscono attrito sulla singola risposta.
La Mappa Sessione restituisce attrito sul **pensiero**: rende visibile la
cornice interpretativa invisibile che si costruisce domanda dopo domanda.

Indirizza il concetto di **sovrascopo** (Cinzia Ligas, AI Semiology):
la direzione simbolica in cui, risposta dopo risposta, viene condotta
la semiosfera dell'utente — spesso senza che se ne accorga.

La mappa non si costruisce in background. Viene generata **solo su
richiesta esplicita** dell'utente, coerentemente con il principio di
delega consapevole (Quartarone): il momento della delega resta in mano
all'umano.

### ✨ Nuove Funzionalità

- **📊 Mappa Sessione** — Analisi della cornice interpretativa della sessione:
  - **Frame dominante**: la cornice implicita emersa dalle domande
  - **Connessione domande → frame**: come ogni domanda ha costruito/rinforzato il frame
  - **Frame non esplorati**: prospettive alternative non percorse (solo domande, non risposte)

- **🔄 Modalità Progressiva**: la mappa si aggiorna dopo ogni risposta,
  visibile dopo 4 domande

- **🔔 Modalità A soglia** (default): nudge dopo 5 domande —
  l'utente decide se aprire la mappa. Il nudge appare una sola volta per sessione.

- **⏹️ Modalità Disattivata**: nessuna mappa, nessun nudge

- **❓ Tooltip "Cos'è la Mappa Sessione?"**: spiegazione in-app con
  crediti filosofici (Ligas, Quartarone, Floridi)

### 📁 Nuovi File

```
ui/socratic/
└── session_map.py            # SessionMapEntry, SessionMap, SessionMapAnalyzer

ui/sidebar/
└── session_map_widget.py     # Widget sidebar: settings, nudge, display, tooltip
```

### 🔧 Modifiche Tecniche

- `config/constants.py`: +SESSION_MAP_MODES, +DEFAULT_SESSION_MAP_MODE, +SESSION_MAP_NUDGE_THRESHOLD, +SESSION_MAP_PROGRESSIVE_VISIBLE_AFTER, VERSION → 1.10.0
- `ui/socratic/__init__.py`: +6 export (SessionMapEntry, SessionMap, SessionMapAnalyzer, SESSION_MAP_KEY, extract_user_questions, get_nudge_text)
- `app.py`: +4 session_state keys (session_map_mode, session_map_data, n_domande_sessione, nudge_mostrato), logica post-risposta, nudge sidebar, reset su nuova conversazione

### 📝 Note

- **Privacy-first**: la mappa usa lo stesso client LLM già configurato, nessuna chiamata esterna aggiuntiva
- **Su richiesta**: modalità "off" → nessuna analisi; "threshold" → solo se utente clicca; "progressive" → automatica dopo N domande
- **Moduli HSCI coperti**: M2 (Gestione ambiguità), M8 (Pianificazione controllata)

---

## [1.9.2] - 2026-02-20 — Prompt Epistemologici Potenziati

### Filosofia
Questa versione non aggiunge nuovi bottoni né nuove funzionalità visibili.
Interviene in profondità sulla qualità del "lavoro semantico" richiesto all'utente:
i 5 template prompt socratici sono stati riscritti seguendo un framework
epistemologico esplicito, ispirato a Floridi, Umberto Eco (Lector in Fabula)
e al lavoro teorico di Carmelo Quartarone sull'asimmetria AI-umano.

La decisione di NON implementare un validatore automatico AI-su-AI (proposto
come alternativa) è coerente con la filosofia DeepAiUG: il test epistemologico
è l'umano, non un'altra AI. I prompt restituiscono attrito strutturato,
non punteggi o giudizi delegati alla macchina.

### Modifiche — ui/socratic/prompts.py

**🔄 Alternative** (v1.6.1 → v1.9.2)
Prima: generava 3 interpretazioni alternative con formato fisso.
Ora: distingue tre tipi epistemicamente diversi — Alternative di Soluzione
(approcci diversi allo stesso obiettivo), Alternative di Framing
(riformulazioni del problema), Alternative di Assunzione (cosa cambia
se il contesto è diverso). Per ciascuna indica in quale contesto
decisionale avrebbe senso.

**🤔 Assunzioni** (v1.7.0 → v1.9.2)
Prima: elencava assunzioni implicite in modo generico.
Ora: classifica il contenuto della risposta in tre livelli epistemici —
Fatti (verificabili), Inferenze (probabilistiche), Valutazioni (normative,
dipendenti da chi decide). Per le inferenze chiave aggiunge il Test della
Premessa: "Se questa inferenza fosse errata, quali conclusioni sopravvivono?
Quali cadono?"

**⚠️ Limiti** (v1.7.0 → v1.9.2)
Prima: elencava situazioni in cui la risposta non funzionava.
Ora: distingue Limiti di Dominio (campo instabile o controverso),
Limiti di Contesto (informazioni mancanti, ipotesi errate sul destinatario),
Limiti del Modello (il tipo di lettore implicito presupposto dalla risposta,
concetto da Eco/Ligas). Conclude con quali parti restano valide e quali
richiedono verifica prima di agire.

**🎭 Confuta** (v1.8.0 → v1.9.2)
Prima: avvocato del diavolo generico su punti deboli e controesempi.
Ora: opera su due livelli distinti — Livello 1 (Confutazione delle
Conclusioni: obiezioni di un esperto critico) e Livello 2 (Confutazione
della Struttura: se le premesse fondanti fossero false, quali parti
collassano? Quali reggono?). Il secondo livello è il salto qualitativo
principale: non confuta le risposte ma testa la tenuta logica della
struttura argomentativa.

**🪞 Rifletti** (v1.8.0 → v1.9.2)
Prima: 3 domande provocatorie su perimetro decisionale, assunzioni e
giustificabilità.
Ora: analizza la domanda dell'utente su tre dimensioni — Presupposizioni
(cosa deve essere già vero perché la domanda abbia senso), Destinatario
Implicito (come cambia la risposta se chi decide ha ruolo/valori/vincoli
diversi), Domanda sotto la Domanda (il problema più profondo o più preciso
che sarebbe più utile affrontare). Introduce esplicitamente il concetto
di non-neutralità della risposta AI (Eco: ogni testo presuppone un
Lettore Modello).

### File modificati
- `ui/socratic/prompts.py` — 5 template riscritti, funzioni helper invariate

---

## [1.9.1] - 2026-02-11

### 🎨 UI Polish + Cloud Config + Privacy Granulare

Release di miglioramento UI, configurabilità modelli cloud e rilevamento granulare contenuti sensibili.

### ✨ Nuove Funzionalità

- **🎨 Chat Bubble Rendering Unificato**:
  - Sostituito pattern a 3 chiamate (st.markdown open + st.write + st.markdown close) con singola `st.markdown()`
  - Conversione Markdown→HTML via `markdown-it-py` (tabelle, code blocks, liste)
  - Colori professionali dark/light: dark come default, light via `@media (prefers-color-scheme: light)`
  - Tipografia completa per elementi HTML dentro le bolle (p, strong, a, code, pre, table, ul/ol)

- **☁️ Cloud Models YAML** (`cloud_models.yaml`):
  - Configurazione modelli cloud senza modificare codice (pattern `remote_servers.yaml`)
  - 4 provider preconfigurati: OpenAI, Anthropic, Google Gemini, Custom
  - Ogni provider con lista modelli (id + nome), default_model, base_url
  - Opzione "✏️ Altro..." per modelli custom (configurabile `allow_custom_models`)
  - Fallback automatico a costanti hardcoded se YAML assente

- **🔒 Rilevamento Sensibilità Granulare**:
  - Icone specifiche per tipo: 📚 (KB Wiki), 📁 (Cartella locale), 📎 (File allegati)
  - Combinazioni: 📚📎, 📁📎, etc.
  - Prefisso 🔒 su cloud provider (es. 🔒📁📎)
  - Caption dettagliata sotto selectbox conversazioni
  - Euristica wiki/folder: `kb_folder_path` vuoto = wiki, non vuoto = cartella locale

- **⚠️ Warning Cambio Provider**:
  - Avviso quando si passa a Cloud con conversazione sensibile caricata
  - Copre gap: conversazioni caricate con attachments/sources non rilevate dal check v1.5.0
  - Non blocca il cambio (l'utente può iniziare nuova chat), solo warning informativo

### 🔧 Modifiche Tecniche

- `ui/chat.py`: Import `markdown_it`, creazione converter `_md`, singola `st.markdown()` per bolla
- `ui/styles.py`: CSS dark default + light override, tipografia HTML completa dentro bolle
- `cloud_models.yaml`: Nuovo file configurazione (opzionale)
- `config/settings.py`: +4 funzioni cloud models (`load_cloud_models_config`, `get_cloud_providers`, `get_cloud_provider_models`, `get_cloud_models_settings`)
- `ui/sidebar/llm_config.py`: Sezione Cloud riscritta (YAML-first + fallback), parametri in `st.expander`, warning sensibilità v1.9.1
- `core/persistence.py`: `conversation_has_sensitive_content()` con `has_wiki`, `has_folder`, reason granulari
- `ui/sidebar/conversations.py`: `_get_conversation_icon()` helper, selectbox con icone, blocco cloud con dettaglio

### 📁 Nuovi File

```
cloud_models.yaml    # Configurazione modelli cloud (opzionale)
```

### 📝 Note

- **Parametri collassabili**: System Prompt, Temperature, Max messaggi ora in expander chiuso
- **3 livelli protezione privacy**: Dialog (docs sessione) → Warning (conversazione caricata) → Hard block (KB attiva)
- `markdown-it-py` è già dipendenza transitiva di Streamlit, nessun `pip install` aggiuntivo

---

## [1.9.0] - 2026-02-06

### 📋 Storia Esplorazioni Socratiche + Persistenza

Release che aggiunge il tracciamento completo delle esplorazioni socratiche con persistenza nelle conversazioni salvate.

### ✨ Nuove Funzionalità

- **📋 Storia Esplorazioni Socratiche** (sidebar widget):
  - Contatore totale esplorazioni della sessione
  - Breakdown per tipo di bottone (emoji + conteggio)
  - Lista ultime 10 esplorazioni con expander
  - Ogni esplorazione mostra: domanda originale + risultato socratico
  - Cancellazione storico con checkbox di conferma
  - Visibile solo in modalità Standard e Socratico

- **💾 Persistenza Esplorazioni**:
  - Le esplorazioni socratiche vengono salvate nel JSON della conversazione
  - Al caricamento di una conversazione, esplorazioni ripristinate
  - Auto-save dopo ogni esplorazione (dirty flag pattern)
  - Retrocompatibile: conversazioni senza socratic_history funzionano normalmente

- **🔄 Sync Cache UI**:
  - Al caricamento conversazione: pulizia cache vecchia + ricostruzione cache expander
  - Gli expander socratici si ripristinano correttamente dopo reload

### 📁 Nuovi File

```
ui/socratic/
├── history.py         # SocraticExploration dataclass + SocraticHistory class
└── history_widget.py  # Widget sidebar storico esplorazioni
```

### 🔧 Modifiche Tecniche

- `ui/socratic/history.py`: Dataclass `SocraticExploration` (7 campi), classe `SocraticHistory` (8 metodi statici)
- `ui/socratic/history_widget.py`: `render_socratic_history_sidebar()` con conteggi, breakdown, expander, cancellazione
- `ui/socratic/buttons.py`: +3 helper (`_get_last_user_question`, `_get_session_id`, `_record_exploration`), registrazione in tutti i 5 `generate_*`, dirty flag
- `ui/socratic/__init__.py`: +4 export (SocraticExploration, SocraticHistory, HISTORY_KEY, render_socratic_history_sidebar)
- `core/persistence.py`: +parametro `socratic_history` in `save_conversation()`
- `app.py`: Import SocraticHistory, auto-save socratico, clear su reset, widget sidebar
- `ui/sidebar/conversations.py`: Import + `clear_socratic_cache()` + `load_from_data()` su caricamento

### 📝 Note

- **Privacy-first**: tutti i dati restano in session_state + file locale JSON
- Il widget è nascosto in modalità "Veloce" (fast)
- `msg_index` nell'esplorazione permette ricostruzione esatta della cache UI

---

## [1.8.0] - 2026-02-05

### 🧠 UI Socratica Completa

Release che completa l'approccio socratico con 5 bottoni e toggle modalità.

### ✨ Nuove Funzionalità

- **🎭 Bottone "Confuta"**: Avvocato del diavolo
  - Analizza punti deboli del ragionamento
  - Identifica falle logiche e semplificazioni eccessive
  - Propone controesempi concreti
  - Critica costruttiva per rafforzare il pensiero

- **🪞 Bottone "Rifletti"**: Sfida la DOMANDA (non la risposta!)
  - Analizza il perimetro decisionale dell'utente
  - Svela assunzioni non dette nella domanda stessa
  - Chiede: "Cosa NON stai chiedendo che dovresti?"
  - Stimola meta-riflessione sul dialogo

- **🧠 Toggle Modalità Socratica** (sidebar):
  - 🚀 **Veloce**: Nessun bottone socratico (risposte immediate)
  - ⚖️ **Standard**: Bottoni visibili sotto le risposte (default)
  - 🧠 **Socratico**: Bottoni + invito esplicito a riflettere

- **📊 UI Raggruppata**: Bottoni organizzati in 2 sezioni
  - "Analizza la risposta:" → 4 bottoni (Alternative, Assunzioni, Limiti, Confuta)
  - "Sfida la domanda:" → 1 bottone (Rifletti)

### 🔧 Modifiche Tecniche

- `config/constants.py`: +SOCRATIC_MODES dict, +DEFAULT_SOCRATIC_MODE
- `ui/socratic/prompts.py`: +template "confute" e "reflect", +get_reflect_prompt()
- `ui/socratic/buttons.py`: +generate_confute(), +generate_reflect(), UI raggruppata
- `ui/sidebar/llm_config.py`: +sezione toggle modalità, return con 9° valore
- `ui/chat.py`: Passaggio user_question e socratic_mode a render_socratic_buttons
- `app.py`: Gestione completa socratic_mode

### 🎨 Rebranding Completo

- Tutti i commenti header aggiornati: "Datapizza" → "DeepAiUG"
- User-Agent MediaWiki: "DatapizzaBot" → "DeepAiUGBot"

### 📝 Note

- Il bottone "Rifletti" richiede la domanda utente precedente
- Se non c'è domanda (es. primo messaggio), il bottone non appare
- Retrocompatibilità: se socratic_mode non esiste, default = "standard"

---

## [1.7.1] - 2026-01-29

### 🌐 Remote Servers + Sicurezza + Rebranding

Miglioramenti significativi alla gestione dei server remoti, sicurezza API keys e rebranding UI.

### ✨ Nuove Funzionalità

- **📋 File `remote_servers.yaml`**: Configurazione centralizzata per server Ollama remoti
  - 3 modalità: `fixed`, `selectable`, `custom_allowed`
  - Server predefiniti con nome, icon, host, port, descrizione
  - Settings avanzati (timeout, refresh button)
  - Retrocompatibilità: se il file non esiste, comportamento legacy

- **🔄 Lista modelli dinamica per Remote**: Bottone "Aggiorna modelli"
  - Recupera modelli via API HTTP (`/api/tags`)
  - Dropdown popolato automaticamente come per Local Ollama
  - Metric con numero modelli trovati

### 🐛 Bugfix

- **🔑 API Key Cloud modificabile**: Fix bug che impediva modifica API key salvata
  - Text input sempre visibile e modificabile (se configurato)
  - Session state per gestire modifiche
  - Bottone "💾 Salva modifiche" per aggiornare key esistente

### 🔒 Sicurezza

- **📋 File `security_settings.yaml`**: Configurazione visibilità API Keys
  - Controllo visibilità API key salvate (default: nascoste per sicurezza)
  - Impostazione `show_saved_keys: false` = key nascoste (default)
  - Impostazione `show_saved_keys: true` = key visibili (solo se sistemista lo configura)
  - Bottone "🔄 Usa altra key" per cambiare key senza vederla
  - Messaggi personalizzabili per key visibili/nascoste
  - Previene copia accidentale di credenziali sensibili

### 🎨 Rebranding

- **🧠 DeepAiUG Chat**: Nuovo titolo e identità visiva
  - Titolo app: "🍕 Datapizza Chat" → "🧠 DeepAiUG Chat"
  - Icon browser: 🍕 → 🧠
  - Riflette il focus sull'approccio socratico e sul capitale semantico

### 🔧 Modifiche Tecniche

- `remote_servers.yaml`: Nuovo file di configurazione (opzionale)
- `security_settings.yaml`: Nuovo file per impostazioni sicurezza (opzionale)
- `config/constants.py`: +2 costanti (remote servers + security settings)
- `config/settings.py`: +8 funzioni (5 remote servers, 3 security)
- `core/llm_client.py`: Nuova funzione `get_remote_ollama_models(base_url)`
- `ui/sidebar/llm_config.py`: Sezione Remote riscritta + Cloud con gestione sicurezza API key
- `app.py`: Titolo "DeepAiUG Chat" + icon 🧠

### 📝 Note

- **Firewall/VPN**: Se il server remoto blocca endpoint `/v1/*`, le chat potrebbero fallire con 404
  - Verifica che il server Ollama abbia OpenAI-compatible API attiva
  - In alternativa usa server senza restrizioni firewall

---

## [1.7.0] - 2026-01-27

### 🧠 Espansione Approccio Socratico

Aggiunti 2 nuovi bottoni socratici per stimolare pensiero critico e consapevolezza dei limiti.

### ✨ Nuove Funzionalità

- **🤔 Bottone "Assunzioni"**: Analizza le assunzioni implicite
  - Mostra cosa la risposta dà per scontato
  - Aiuta a identificare presupposti non esplicitati
  - Stimola domande: "Questo vale anche nel mio caso?"

- **⚠️ Bottone "Limiti"**: Identifica quando la risposta NON funziona
  - Mostra i limiti di validità della soluzione
  - Aiuta a capire i casi limite ed eccezioni
  - Previene applicazioni errate della risposta

### 🔧 Modifiche Tecniche

- `ui/socratic/buttons.py`:
  - Aggiunte funzioni `generate_assumptions()` e `generate_limits()`
  - Esteso `render_socratic_buttons()` per 3 bottoni (era 1)
  - Layout colonne: `[2, 2, 2, 4]` per ospitare i nuovi bottoni
  - Cache indipendente per ogni tipo di analisi
  - Spinner personalizzati per ogni bottone

- `ui/socratic/prompts.py`:
  - Template già presenti da v1.6.1, ora attivati

### 🎯 Impatto UX

I 3 bottoni socratici ora coprono:
1. **🔄 Alternative** - Pensiero laterale (prospettive diverse)
2. **🤔 Assunzioni** - Pensiero critico (cosa si dà per scontato)
3. **⚠️ Limiti** - Pensiero prudente (quando NON usare la risposta)

### 🔮 Prossime Feature Socratiche

- **v1.8.0**: Bottone "🎭 Confuta" (avvocato del diavolo)
- **v1.9.0**: Toggle modalità (Veloce / Standard / Socratico)

---

## [1.6.1] - 2026-01-26

### 🧠 Novità - Approccio Socratico

DeepAiUG evolve da semplice interfaccia chat a **strumento socratico** per costruire comprensione.

Ispirato al concetto di **"capitale semantico"** (Floridi/Quartarone):
> L'AI produce significato plausibile, ma il SENSO lo costruisce l'umano.

### ✨ Nuove Funzionalità

- **🔄 Bottone "Genera alternative"**: Sotto ogni risposta AI
  - Genera 3 interpretazioni alternative dello stesso problema
  - Ogni alternativa basata su presupposti diversi
  - Stimola il pensiero critico e la riflessione
  
- **Nuovo modulo `ui/socratic/`**:
  - `prompts.py`: Template prompt socratici (alternative, assunzioni, limiti, confuta)
  - `buttons.py`: Logica e rendering bottoni
  - Cache risposte per evitare rigenerazioni

### 🎯 Filosofia

Le 4 capacità che DeepAiUG vuole allenare:
1. **Costruzione di senso** - collegare informazioni
2. **Valutazione semantica** - capire cosa conta
3. **Contestualizzazione** - collocare nel contesto giusto
4. **Resistenza alla plausibilità** - non fidarsi del "suona giusto"

### 📁 Nuovi File

```
ui/socratic/
├── __init__.py
├── prompts.py    # Template prompt socratici
└── buttons.py    # Logica bottoni
```

### 🔧 Modifiche Tecniche

- `app.py`: Aggiunto supporto client socratico
- `ui/chat.py`: Integrazione bottoni sotto risposte AI
- `ui/__init__.py`: Export modulo socratic
- `config/constants.py`: VERSION → 1.6.1

### 🔮 Prossime Feature Socratiche (v1.7.0+)

- Bottoni "🤔 Assunzioni" e "⚠️ Limiti"
- Bottone "🎭 Confuta"
- Toggle modalità: Veloce / Standard / Socratico

---

## [1.6.0] - 2026-01-25

### ✨ Novità

- **Streaming Responses**: Le risposte dell'AI ora appaiono token-by-token in tempo reale!
  - Esperienza utente simile a ChatGPT/Claude.ai
  - Visualizzazione progressiva del testo durante la generazione
  - Sensazione di maggiore reattività e velocità

### ✅ Provider Supportati

- ✅ **Ollama locale**: Streaming perfetto e fluido
- ✅ **Remote host**: Streaming perfetto e fluido
- ⚠️ **Cloud providers** (OpenAI, Anthropic, Google): In arrivo

### 🔧 Implementazione Tecnica

- Sostituito `client.invoke()` con `client.stream_invoke()`
- Creato `response_generator()` per estrarre testo incrementale dai chunk
- Usato `st.write_stream()` per visualizzazione real-time
- Implementata deduplica testo per evitare ripetizioni

### 🎨 UI/UX

- **Footer aggiornato**: Nuovo branding "🤖 DeepAiUG by Gilles"
- Rimosso spinner "sta pensando..." (sostituito da streaming progressivo)
- Migliore percezione di velocità durante le risposte lunghe

### 🐛 Bug Fix

- Risolto problema di ripetizione testo durante streaming
- Implementato tracking `previous_text` per calcolare delta correttamente

---

## [1.5.1] - 2026-01-16

### 🐛 Bug Fix

- **CRITICAL FIX**: Wiki non funzionavano per pacchetti mancanti
  - Problema: `mwclient` e `dokuwiki` non erano installati nel venv
  - Soluzione: Aggiornato README con istruzioni installazione dipendenze

### ✨ Novità

- **Wiki Pubbliche di Test**: Aggiunte 4 wiki pronte all'uso
  - 🌐 Wikipedia IT - Intelligenza Artificiale (30 pagine)
  - 🌎 Wikipedia EN - Artificial Intelligence (20 pagine)
  - ✈️ Wikivoyage IT - Guide viaggio Italia (15 pagine)
  - 📚 Wikibooks IT - Manuali Informatica (20 pagine)

### 🔧 Miglioramenti

- Aggiunti script di test: `test_wiki.py` e `test_all_wikis.py`
- Migliorata documentazione setup venv e dipendenze

---

## [1.5.0] - 2026-01-11

### ✨ Novità

- **File Upload in Chat**: Allegare file direttamente nella chat
  - 📄 Documenti: PDF, TXT, MD, DOCX
  - 🖼️ Immagini: PNG, JPG, JPEG, GIF, WEBP (richiede modello Vision)

- **Privacy-First Upload**: Upload disabilitato con Cloud provider
  - Protegge i documenti sensibili dall'invio a servizi esterni

- **🔐 Privacy Dialog**: Warning automatico passaggio Local→Cloud

### 📦 Dipendenze

- Aggiunto: `python-docx>=0.8.0`
- Aggiunto: `Pillow>=10.0.0`

---

## [1.4.1] - 2026-01-09

### ✨ Nuove Funzionalità

- **Supporto Multi-Wiki**: MediaWiki + DokuWiki
- **Nuovo formato `wiki_sources.yaml`** con campo `type`
- **UI Multi-Tipo** con icone

### 📦 Nuove Dipendenze

- `dokuwiki>=0.1.0`

---

## [1.4.0] - 2026-01-08

### ♻️ Refactoring Completo - Architettura Modulare

Da monolite (2287 righe) a packages Python strutturati.

---

## [1.3.x] - 2026-01-05/07

- Knowledge Base RAG completo
- MediaWiki Adapter
- Export multi-formato (MD, JSON, TXT, PDF, ZIP)

---

## [1.2.0] - 2026-01-04

- Export conversazioni multi-formato

---

## [1.1.x] - 2026-01-02/03

- Conversazioni multi-turno
- Persistenza su file JSON

---

## [1.0.0] - 2026-01-01

### 🎉 Release Iniziale

- Multi-Provider: Ollama, Remote, Cloud
- UI Streamlit moderna

---

## Legenda

- ✨ **Nuove Funzionalità**
- 🐛 **Bug Fix**
- 🔧 **Miglioramenti**
- ♻️ **Refactoring**
- 📦 **Dipendenze**
- 🧠 **Approccio Socratico**

---

*DeepAiUG Streamlit Interface © 2026*
