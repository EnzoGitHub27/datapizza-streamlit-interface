# 🗺️ ROADMAP - DeepAiUG Streamlit Interface

Piano di sviluppo del progetto.

---

## 🧠 Visione: Strumento Socratico

A partire dalla v1.6.1, DeepAiUG abbraccia una nuova filosofia ispirata al **capitale semantico** (Floridi/Quartarone):

> **DeepAiUG non è un oracolo che dà risposte, ma uno strumento che aiuta a costruire SENSO.**

L'AI produce significato plausibile, ma il **senso** lo costruisce l'umano. Le feature "socratiche" stimolano:
1. **Costruzione di senso** - collegare informazioni
2. **Valutazione semantica** - capire cosa conta
3. **Contestualizzazione** - collocare nel contesto giusto
4. **Resistenza alla plausibilità** - non fidarsi del "suona giusto"

### Scelta di Design
L'approccio socratico è **OPZIONALE** (3 livelli: Veloce/Standard/Socratico).
Libertà di scelta = valore fondamentale. **Nessuno forzato.**

---

## 📊 Overview Versioni

```
v1.0.0 ✅ (2026-01-01)          Base interface + Multi-provider
   │
   ├─→ v1.1.0 ✅ (2026-01-02)   + Multi-turn conversations + Persistenza
   │
   ├─→ v1.2.0 ✅ (2026-01-04)   + Export (MD, JSON, TXT, PDF, ZIP)
   │
   ├─→ v1.3.0 ✅ (2026-01-05)   + Knowledge Base RAG + LocalFolder
   │
   ├─→ v1.3.1 ✅ (2026-01-06)   + Fix Ollama + Chunking configurabile
   │
   ├─→ v1.3.2 ✅ (2026-01-07)   + MediaWiki Adapter + YAML config
   │
   ├─→ v1.3.3 ✅ (2026-01-07)   + Ripristino Export completo
   │
   ├─→ v1.4.0 ✅ (2026-01-08)   + Architettura Modulare (27 moduli)
   │
   ├─→ v1.4.1 ✅ (2026-01-09)   + Multi-Wiki (DokuWiki) + UI migliorata
   │
   ├─→ v1.5.0 ✅ (2026-01-11)   + File Upload in Chat + Privacy Protection
   │
   ├─→ v1.5.1 ✅ (2026-01-16)   + Wiki Bugfix + Test Sources
   │
   ├─→ v1.6.0 ✅ (2026-01-25)   + Streaming responses (Ollama/Remote)
   │
   ├─→ v1.6.1 ✅ (2026-01-26)   + 🧠 Socratic Buttons (Genera alternative)
   │
   ├─→ v1.7.0 ✅ (2026-01-27)   + 🧠 Bottoni "Assunzioni" + "Limiti"
   │
   ├─→ v1.7.1 ✅ (2026-01-29)   + 🖥️ Remote YAML + 🔐 Security Settings
   │
   ├─→ v1.8.0 ✅ (2026-02-05)   + 🧠 UI Socratica Completa (5 bottoni + Toggle)
   │
   ├─→ v1.9.0 ✅ (2026-02-06)   + 📋 Socratic History + Persistence
   │
   ├─→ v1.9.1 ✅ (2026-02-11)   + 🎨 UI Polish + ☁️ Cloud Config + 🔒 Privacy Granulare
   │
   ├─→ v1.9.2 ✅ (2026-02-20)   + 🧠 Prompt Epistemologici Potenziati
   │
   ├─→ v1.10.0 ✅ (2026-02-23)  + 📊 Mappa Sessione (F2) — Attrito sul pensiero
   │
   ├─→ v1.11.0 ✅ (2026-02-24)  + 🎨 Branding + UX Polish + Bug Fix parser
   │
   ├─→ v1.11.1 ✅ (2026-02-27)  + 🎨 Matrix Theme
   │
   ├─→ v1.11.2 ✅ (2026-02-28)  + 🚀 Installer multipiattaforma
   │
   ├─→ v1.12.0 ✅ (2026-03-05)  + 🏗️ Architettura Sidebar
   │
   ├─→ v1.13.0 ✅ (2026-03-07)  + 🟣 F3 Vault Support (Obsidian/LogSeq/Notion)
   ├─→ v1.13.1 ✅ (2026-03-08)  + 🟣 Vault nel dropdown custom
   ├─→ v1.13.2 ✅ (2026-03-08)  + 🟣 Vault nel dropdown YAML
   ├─→ v1.13.3 ✅ (2026-03-08)  + 🟣 Banner vault coerente
   ├─→ v1.13.4 ✅ (2026-03-08)  + 🔧 ChromaDB batch fix + progress bar
   ├─→ v1.13.5 ✅ (2026-03-08)  + 🟣 Warning + progress bar caricamento vault
   ├─→ v1.13.6 ✅ (2026-03-09)  + 🔧 Fix progress callback + stima tempo
   ├─→ v1.13.7 ✅ (2026-03-09)  + 🧠 Conferma caricamento vault + icone vault
   ├─→ v1.13.8 ✅ (2026-03-09)  + 🔧 Fix nome modello bottoni socratici
   ├─→ v1.13.9 ✅ (2026-03-09)  + 🔧 Fix modello per esplorazione specifica
   ├─→ v1.14.0 ✅ (2026-03-16)  + 📚 Chat salvate come KB epistemica
   ├─→ v1.14.1 ✅ (2026-03-16)  + 🔧 KB Chat UX fix
   ├─→ v1.14.2 ✅ (2026-04-03)  + 🧠 vault_used flag + icona selettore
   ├─→ v1.14.3 ✅ (2026-04-04)  + 🎨 Scroll fix + typing indicator
   ├─→ v1.14.4 ✅ (2026-05-06)  + 🩹 Fix visibilità sezione Knowledge Base in sidebar
   ├─→ v1.15.0 ✅ (2026-05-06)  + 🌍 Embedding multilingua e5-small (qualità retrieval IT)
   ├─→ v1.15.1 ✅ (2026-05-06)  + 🩹 Fix installer "bloccato" durante pip install
   ├─→ v1.15.2 ✅ (2026-07-13)  + 🔒 Security Audit (SSRF, cloud-block, permessi, deps)
   ├─→ v1.15.3 ✅ (2026-08-04)  + 👁️ Vision local-only
   ├─→ v1.15.4 ✅ (2026-11-06)  + 🧩 Correzioni dall'audit pre-1.16.0
   ├─→ v1.16.0 ✅ (2026-11-06)  + 🛡️ Ambiente ibrido: rizzo-pii prima del cloud, letture di Annona (opzionale, spento per default)
   ├─→ v1.16.1 ✅ (2026-11-08)  + 🔧 Correzioni di sicurezza e dati (sette difetti trovati rileggendo il manuale contro il codice)
   ├─→ v1.16.2 ✅ (2026-11-10)  + 🧠 Ragionamento del modello: interruttore Spento/Basso/Medio/Alto (Ollama e Remote host)
   ├─→ v1.16.3 ✅ (2026-12-06)  + 👁️ L'indice della Knowledge Base che si vede, e che non si rifà senza motivo
   ├─→ v1.17.0 ✅ (2026-12-06)  + 🗂️ Più indici insieme: un indice per sorgente e il menu «Indice in uso»
   ├─→ v1.18.0 ✅ (2026-12-06)  + 🔄 «Aggiorna»: solo i file cambiati, e la ripresa di un'indicizzazione interrotta
   ├─→ v1.18.1 ✅ (2026-12-07)  + 🧹 L'indice rifatto o cancellato non lascia la sua cartella sul disco; «Libera spazio» per quelle rimaste
   ├─→ v1.19.0 ✅ (2026-12-08)  + 📂 Le cartelle escluse dal pannello; i nascosti fuori dall'indice; la KB Chat non lascia cartelle
   ├─→ v1.19.1 ✅ (2026-12-08)  + 🖼️ I PDF senza testo si vedono; la sorgente nuova, su una cartella che ha già un indice, lo aggiorna
   ├─→ v1.20.0 ✅ (2026-12-09)  + 🦙 Il menu dei modelli anche per un server che non è Ollama (llama-server, compatibile con OpenAI)
   ├─→ v1.21.0 ✅ (2026-12-09)  + 👁️ La riga durante il caricamento del modello; le immagini chieste al server invece che al nome
   ├─→ v1.22.0 ✅ (2026-12-10)  + 💾 I modelli in memoria sul server e lo sgancio; le immagini dall'elenco di Ollama
   │
   ├─→ Ambiente ibrido, il seguito 📋  + strada C di Annona, prova dal vivo documentata, eventuale sblocco di RAG e upload con rizzo-pii
   │
   ├─→ Knowledge Base, il seguito 📋   + più indici insieme, «Aggiorna» per le wiki, Windows da provare, OCR per i PDF scansionati
   │
   └─→ v2.0.0 🎯                + Semantic Layer + Knowledge Graph

✅ = Completata
🚧 = In sviluppo
📋 = Pianificata
🎯 = Obiettivo futuro
🧠 = Feature Socratica
```

---

## ✅ Completate

### v1.22.0 — I modelli in memoria sul server, e come scaricarli ✅
**Data:** 2026-12-10. Vale per «Local (Ollama)» e «Remote host».

- [x] **Il riquadro «In memoria sul server»** sotto il menu «Modello»: `/api/ps` per Ollama (GB sulla scheda, scadenza), `status.value` di `/v1/models` per un llama-server a più modelli; chiesto solo con un pulsante, con l'ora
- [x] **«Scarica dalla memoria»** accanto a ogni modello, senza conferma: `keep_alive` 0 (Ollama), `/models/unload` (llama-server)
- [x] **L'altra voce della stessa macchina** (stesso `host` in `remote_servers.yaml`): l'avviso se ha un modello in memoria, senza campi nuovi nel file
- [x] **Le immagini dall'elenco di Ollama** (`capabilities` in `/api/tags`), `/api/show` solo per chi non lo dà; la riga «🖼️ legge le immagini» sotto il modello; l'elenco di «Local» via HTTP, con `ollama list` come ripiego
- [x] Test: `test_loaded_models`

Documentazione: `CHANGELOG.md` (`[1.22.0]`, con i limiti), Capitoli 12.1, 12.5 e 13.1 di `MANUALE_DeepAiUG.md`

Resta per un altro giro: mostrare il testo del ragionamento del modello.

---

### v1.21.0 — La riga durante il caricamento, e le immagini chieste al server ✅
**Data:** 2026-12-09. Vale per «Local (Ollama)» e «Remote host».

- [x] **Una riga accanto ai pallini** quando la risposta non comincia entro dieci secondi: «Il server potrebbe stare caricando il modello…»; non per il cloud
- [x] **Se un modello accetta le immagini lo dice il server**: `architecture.input_modalities` di `/v1/models` (llama-server), `capabilities` di `/api/show` (Ollama); la risposta ricordata per server e modello; l'elenco dei nomi resta per quando il server non lo dice
- [x] Test: `test_vision_from_server`

Documentazione: `CHANGELOG.md` (`[1.21.0]`, con i limiti), Capitoli 12.2 e 13.1 di `MANUALE_DeepAiUG.md`

Resta per un altro giro: mostrare il testo del ragionamento del modello.

---

### v1.20.0 — Il menu dei modelli anche per un server che non è Ollama ✅
**Data:** 2026-12-09. Vale per «Remote host».

- [x] **«Aggiorna modelli» anche con un server compatibile con OpenAI**: l'elenco da `/api/tags` (Ollama) e, se lì non c'è, da `/v1/models` (llama-server di llama.cpp); nessun campo nuovo in `remote_servers.yaml`
- [x] **Se l'elenco non arriva, la sidebar dice perché**; la chiave del campo «API Key» parte anche con l'elenco
- [x] **Le voci dei server in `remote_servers.yaml`** (due macchine con Ollama e con llama-server, più un Jetson) e **il menu dei modelli che segue il server scelto**; in `examples/llama-server/` il preset e il servizio di un llama-server a più modelli
- [x] Test: `test_remote_models`

Documentazione: `CHANGELOG.md` (`[1.20.0]`, con i limiti), Capitoli 6.3 e 12.2 di `MANUALE_DeepAiUG.md`

---

### v1.19.1 — I PDF senza testo, e la sorgente nuova che aggiorna ✅
**Data:** 2026-12-08. Vale per cartelle e vault.

- [x] **I PDF senza testo si vedono**: una scansione (solo immagini) non entra nell'indice, e ora l'app lo dice nell'esito e sotto le statistiche dell'indice, con i nomi; distingue i PDF non letti (rovinati o protetti). Niente OCR
- [x] **Il pulsante della sorgente nuova aggiorna**: su una cartella che ha già un indice con gli stessi parametri e lo stesso modello fa un «Aggiorna»; altrimenti rifà, e la riga prima del pulsante dice perché
- [x] Test: `test_kb_pdf_and_refresh`

Documentazione: `CHANGELOG.md` (`[1.19.1]`, con i limiti), Capitoli 9 e 14 di `MANUALE_DeepAiUG.md`

---

### v1.19.0 — Le cartelle escluse, dal pannello ✅
**Data:** 2026-12-08. Vale per cartelle e vault.

- [x] **I nascosti non si indicizzano**: un file non entra se il suo nome, o quello di una cartella del suo percorso dentro la sorgente, comincia con il punto (`.claude/`, `.obsidian/`, `.nascosto.md`). Non si può spegnere
- [x] **«Cartelle escluse» nel pannello**: l'elenco registrato con l'indice si vede e si cambia, una cartella per riga, con «Salva»; lo stesso campo in «Indicizza una sorgente nuova», già riempito
- [x] **Cambiare le esclusioni non fa rifare l'indice**: basta «🔄 Aggiorna», che toglie i file usciti e aggiunge quelli entrati, senza ricalcolare gli altri
- [x] **La KB Chat non lascia più cartelle sul disco** quando cambia il modello degli embedding, e «🧹 Libera spazio» guarda anche le sue
- [x] Test: `test_kb_exclusions`, `test_kb_chat_folders`

Documentazione: `CHANGELOG.md` (`[1.19.0]`, con i limiti), Capitoli 9 e 14 di `MANUALE_DeepAiUG.md`

---

### v1.16.3 → v1.18.1 — L'indice della Knowledge Base ✅
**Data:** 2026-12-06, tre versioni nello stesso giorno, e la 1.18.1 il giorno dopo. Vale per cartelle e vault; le wiki restano su «Rifai».

- [x] **v1.16.3 — l'indice che si vede**: il contatore dei documenti è giusto dopo un riavvio, aprire una conversazione salvata non reindicizza più, la barra dell'indicizzazione avanza con il tempo che manca; il banner e le statistiche dicono sorgente, data e parametri dell'indice. Chunk predefiniti a 1200/200
- [x] **v1.17.0 — più indici insieme**: ogni vault, cartella o wiki ha il suo indice, e indicizzare una sorgente non tocca gli indici delle altre; il menu «Indice in uso», con «Rifai» e «Cancella»; rifare un indice non perde quello vecchio finché il nuovo non è completo. L'indice di prima si adotta così com'è
- [x] **v1.18.0 — solo i file cambiati, e la ripresa**: «🔄 Aggiorna» ricalcola solo i file nuovi o cambiati (1,4 secondi contro 66–70 per rifare tutto, su un vault di 80 note); un'indicizzazione interrotta si riprende da dove era arrivata («▶️ Riprendi»)
- [x] **v1.18.1 — l'indice vecchio si toglie dal disco** (2026-12-07): la cartella dell'indice rifatto o cancellato si cancella, e «🧹 Libera spazio» toglie quelle rimaste dalle versioni di prima (da 277 a 102 MB sulla copia dell'indice di prova). Resta un limite di ChromaDB 1.4.1: i file dell'indice tolto restano aperti finché l'app è accesa
- [x] Test: `test_kb_index_visible` (21), `test_kb_more_indexes` (31), `test_kb_incremental` (47), `test_kb_old_folders` (13)

Documentazione: `CHANGELOG.md` (`[1.16.3]`, `[1.17.0]`, `[1.18.0]`, `[1.18.1]`, con i limiti), Capitoli 9 e 14 di `MANUALE_DeepAiUG.md` (i limiti al 14.5)

---

### v1.16.2 — Il ragionamento del modello ✅
**Data:** 2026-11-10

- [x] L'interruttore «🧠 Ragionamento del modello» (Spento, Basso, Medio, Alto) nei parametri della sidebar, per Local (Ollama) e Remote host; una risposta vuota non lascia più la chat muta («🧠 Senza risposta»)

---

### v1.16.1 — Correzioni di sicurezza e dati ✅
**Data:** 2026-11-08. Niente funzioni nuove.

- [x] Sette difetti trovati rileggendo il manuale contro il codice: fra questi, la configurazione ibrida illeggibile che ora blocca ogni invio fuori casa, le esclusioni dei vault che valgono anche nell'indicizzazione, un modello degli embedding che non si carica e non svuota più le KB

---

### v1.16.0 — Ambiente ibrido ✅
**Data:** 2026-11-06. Versione minore: funzione nuova, opzionale, spenta per default, nessuna rottura.

- [x] **Destinazione reale** per tutti i blocchi (`core/egress.py`): un Remote host su IP pubblico si comporta come il cloud
- [x] **rizzo-pii** prima di ogni invio fuori casa (`core/pii_guard.py`, dentro `create_client()`): solo segnaposto verso il cloud, valori veri ripristinati in locale; rizzo-pii giù → niente parte
- [x] **Annona in sola lettura**: stato, registro e verifica della catena nella sidebar
- [x] **Gateway di Annona sperimentale**, con le chiamate laterali che passano da rizzo-pii o si bloccano
- [x] Badge «🛡️ N dati tolti», riquadro «cosa ha visto il modello» (solo nella sessione), errore del cloud visibile accanto alla domanda
- [x] Prova dal vivo con rizzo-pii vero e OpenAI: solo segnaposto al fornitore, all'andata e al ritorno
- [x] La riga che spiega i segnaposto al modello (dalla prova dal vivo)

Documentazione: `docs/SPEC_v1.16.0_hybrid.md`, Capitolo 21 di `MANUALE_DeepAiUG.md`

---

### v1.15.4 — Correzioni dall'audit pre-1.16.0 ✅
**Data:** 2026-11-06. Solo correzioni.

- [x] Il codice copiato dalla chat senza «[object Object]», «🗑️ Elimina» che toglie la chat anche dalla KB Chat, il modello in testata che è quello che ha risposto, l'indicizzazione che non va più in errore sulle GPU che torch non supporta; aggiunti `LICENSE` e `requirements-dev.txt`

---

### v1.15.3 — Vision local-only ✅
**Data:** 2026-08-04

- [x] Le immagini allegate in chat arrivano davvero ai modelli vision, solo su Local (Ollama) e Remote host; non si salvano in conversazioni, KB o vault (`docs/adr/ADR-0001-vision-mediablock-local-only.md`)

---

### v1.15.2 — Security Audit ✅

Audit di sicurezza completo su branch dedicato (`security-audit-1.15.1`): 12 finding (0 Critical, 4 High, 4 Medium, 4 Low), nessuna RCE. Fix con verifica funzionale per ciascuno, commit atomici.

- **SSRF**: nuovo `core/url_validator.py`, blocco endpoint metadati cloud (169.254.0.0/16) su tutti i punti di egress (fetch modelli, chat, adapter wiki); protezione credenziali DokuWiki; Tailscale/CGNAT riconosciuto come rete fidata
- **Privacy-first**: blocco cloud esteso a KB Chat (H2); banner di connessione onesti basati sulla destinazione reale dell'URL (H3)
- **Hardening**: HTML injection chat (M1), permessi 0600 API key (M2), migrazione pypdf (M4a), bump dipendenze + pinning (M4b)
- Rimandato a v2.0: allowlist host configurabile

Documentazione: `SECURITY_AUDIT_RESOLUTION.md`

---

### v1.15.1 — Fix installer "bloccato" durante pip install ✅
**Data:** 2026-05-06

Patch dedicata interamente alla UX dell'installer. Bug emerso al test su laptop secondario: dopo l'introduzione di `sentence-transformers` in v1.15.0 (porta `torch` come transitiva ~250 MB - 1 GB), tutti i 6 script `installa_*` e `aggiorna_*` apparivano completamente bloccati durante il download — perché redirigevano l'output di pip su file di log silenzioso.

- Output pip ora visibile a schermo (`tee -a $LOG` Linux/Mac, no redirect Windows)
- Banner esplicito: "ATTESA LUNGA possibile (5-15 min, fino a 30) — NON CHIUDERE LA FINESTRA"
- Flag `--prefer-binary` per privilegiare wheel pre-compilati
- Rimosso `--quiet` dagli script di update
- Gestione errori pip esplicita con codice di ritorno
- Aggiornato `INIZIA-QUI.txt` con nota sui tempi

### v1.15.0 — Embedding multilingua per RAG ✅
**Data:** 2026-05-06

Sostituito il modello di embedding default di ChromaDB (`all-MiniLM-L6-v2`, inglese) con `intfloat/multilingual-e5-small` (multilingua, ottimo su IT). Single intervento con il maggior impatto sulla qualità del retrieval su contenuti italiani.

- Nuovo modulo `rag/embeddings.py` con helper, EmbeddingFunction ChromaDB, fallback graceful
- Strategia prefix `passage:` / `query:` per modelli e5
- Migration check automatico: collection con metadata `embedding_model` diverso vengono ricreate
- Override del modello via env var `DEEPAIUG_EMBEDDING_MODEL`
- Aggiunto `sentence-transformers` come dipendenza esplicita
- ⚠️ Re-indicizzazione richiesta per utenti esistenti

Documentazione tecnica: `docs/SPEC_v1.15.0_multilingual_embeddings.md`

### v1.14.4 — Fix Visibilità Knowledge Base in Sidebar ✅
**Data:** 2026-05-06

Fix UX puramente di sidebar. La sezione di configurazione delle sorgenti (wiki + vault) era stata spostata in v1.12.0 dentro l'expander "⚙️ Configurazione" chiuso di default, diventando di fatto invisibile.

- Expander dedicato `📚 Knowledge Base (Wiki / Vault)` aperto di default in sidebar
- Caption con elenco sorgenti disponibili anche quando il toggle "Usa Knowledge Base" è off (discoverability)
- Toggle, gate privacy su Cloud provider e logica di retrieval invariati

### v1.14.3 — Scroll fix + Typing Indicator ✅
**Data:** 2026-04-04

UX fix per rendere l'esperienza streaming più familiare. Nessuna modifica alla logica applicativa.

- Typing indicator animato (tre pallini bounce teal) durante la generazione
- Scroll automatico a fondo pagina al termine dello streaming
- Cursore lampeggiante `▌` durante lo streaming
- Loop manuale con `st.empty()` al posto di `st.write_stream()`

> **Nota (aggiornata l'08/12/2026).** Qui c'era scritto che la v1.x entrava in manutenzione e che il prossimo sviluppo sarebbe stato la v2.0.0. Non è andata così: dopo la 1.14.x sono uscite le versioni dalla 1.15.0 alla 1.19.0 (embedding multilingua, audit di sicurezza, ambiente ibrido, l'indice della Knowledge Base). La v1.x è la linea su cui si lavora; la v2.0.0 (Semantic Layer + Knowledge Graph) resta un obiettivo, senza una data.

### v1.14.0 — Chat Salvate come Knowledge Base Epistemica ✅
**Data:** 2026-03-16

Le chat salvate non sono semplice storico: contengono decisioni architetturali, insight strategici, memoria aziendale implicita. Con v1.14.0 il sistema lo sa — e le rende disponibili come sorgente RAG con peso epistemico.

**Sprint 1 — Schema e UI salvataggio**
- `kb_metadata` nel JSON delle chat: `includi_in_kb`, `rilevanza` (1/2/3), `tipo` (list), `note`
- Sezione collassata "📚 Includi nella KB" nel dialog di salvataggio
- Icone nel selettore chat: 📚 / 📚⭐ / 📚⭐⭐ per rilevanza
- Retrocompatibilità completa: chat pre-v1.14.0 ricevono default sicuri

**Sprint 2 — Indicizzazione RAG**
- Nuovo `core/kb_chat_indexer.py`: `index_chat_to_kb()`, `remove_chat_from_kb()`, `get_kb_stats()`, `search_chat_kb()`
- Collection ChromaDB separata `deepaiug_chat_kb` (path: `knowledge_base/chat_kb_vectorstore/`)
- Boost score per rilevanza nel retrieval: ×1.0 / ×1.15 / ×1.30
- Filtro post-processing per tipo (CSV metadata + overfetch ×3)
- Toggle "📚 Usa KB Chat" + pulsante "🔄 Aggiorna KB Chat" con progress bar

**Sprint 3 — Pannello gestione KB**
- `ui/sidebar/kb_panel.py`: vista tabellare chat indicizzate con modifica inline e rimozione
- `update_conversation_kb_metadata()` in `core/persistence.py` per aggiornamento atomico
- `chat_kb_meta.json` per timestamp ultima indicizzazione e statistiche
- Filtro per tipo nel retrieval attivabile dalla sidebar

**Sprint 4 — Test e documentazione**
- 23/23 test in `tests/test_kb_chat_indexer.py` (7 classi: retrocompat, chunking, indexing, reindex, search/filter, stats, meta)
- `docs/manuale_utente_kb_chat.md` — guida utente in italiano, tono non tecnico
- Bump versione a 1.14.0 in `config/constants.py`, README, CHANGELOG, ROADMAP

### v1.13.x — F3 Vault Support ✅
**Data:** 2026-03-07 / 2026-03-08

**v1.13.0 — Riconoscimento automatico vault**
- Nuovo modulo `rag/vault.py`: detect_vault_type(), scan_vault_files(), parse_canvas_file(), get_files_to_update()
- Banner UI con icona e conteggio file per tipo vault rilevato
- Parser nativo file .canvas Obsidian (JSON → estrazione testo nodi)
- Aggiornamento incrementale basato su mtime file
- Filtri esclusione per tipo vault (.obsidian/, logseq/bak/, ecc.)
- VAULT_TYPES dict + 3 session key in config/constants.py

**v1.13.1 — Vault nel dropdown custom**
- Vault Obsidian, LogSeq, Notion Export visibili in _render_custom_source_selector()
- Nuova funzione _render_vault_config() — UI dedicata senza checkbox manuali

**v1.13.2 — Vault nel dropdown YAML**
- _render_source_selector() estesa: vault types sempre in coda alle sorgenti YAML

**v1.13.3 — Banner coerente**
- Banner "Vault rilevato" ripristinato con st.info in _render_vault_config()

**v1.13.4 — ChromaDB batch fix + progress bar**
- Fix critico: batch da 500 elementi risolve ValueError su corpus grandi
- Testato su 808 file Obsidian / 6693 chunk
- progress_callback architecture: backend puro, progress bar in UI
- CHROMA_BATCH_SIZE = 500 in rag/vector_store.py

**v1.13.5 — Warning + progress bar caricamento conversazioni vault**
- _show_load_warning(): avviso tipo vault + file count + stima tempo prima del caricamento
- Progress bar ChromaDB durante ri-indicizzazione al caricamento conversazione

**v1.13.6 — Fix progress callback + stima tempo**
- _progress_cb con firma universale (*args) compatibile con tutte le fasi
- Stima tempo corretta: ~0.4s per file con formattazione automatica secondi/minuti

**v1.13.7 — Conferma caricamento vault + icone vault**
- Conferma a 2 step (≥50 file): "✅ Procedi" / "❌ Annulla" con avviso e stima
- Icone vault specifiche nelle conversazioni: 🧠🟣 Obsidian, 🧠🟤 LogSeq, 🧠⬛ Notion
- core/persistence.py: kb_folder_path esposto in list_saved_conversations()
- _has_heavy_kb() — soglia 50 file per attivare la conferma

**v1.13.8 — Fix nome modello bottoni socratici**
- model_used passato esplicitamente a render_socratic_buttons()
- Cambiare modello non altera più il footer delle risposte già generate

**v1.13.9 — Fix modello per esplorazione socratica specifica**
- Cache modello dedicata per ogni esplorazione (socratic_model_{action}_{idx})
- _render_model_timestamp() con priorità: cache specifica → model_used → current_model
- Ogni bottone socratico mostra il modello che ha generato quella specifica esplorazione

### v1.12.0 — Architettura Sidebar ✅
**Data:** 2026-03-05
- Sidebar riorganizzata in 5 sezioni con ordine fisso
- ⚙️ Configurazione in st.expander chiuso di default
- Banner versione dinamico da costante VERSION

### v1.11.1 — Matrix Theme ✅
**Data:** 2026-02-27

**Nuovi file:**
- `.streamlit/config.toml`: Tema Streamlit nativo (primaryColor, bg, font monospace)
- `ui/style.py`: `inject_matrix_style()`, `_inject_css()`, `_inject_matrix_rain()`

**Modifiche:**
- [x] `app.py`: +import `inject_matrix_style`, chiamata subito dopo `st.set_page_config()`
- [x] `ui/__init__.py`: +import e +`__all__` entry per `inject_matrix_style`
- [x] `config/constants.py`: VERSION → 1.11.1, VERSION_DESCRIPTION → "Matrix Theme"
- [x] `config/branding.py`: +`MATRIX_RAIN_ENABLED`, +`MATRIX_RAIN_INTENSITY`, merge scalari in `load_branding()`
- [x] `branding.yaml`: +`matrix_rain` (on/off), +`matrix_rain_intensity` (opacità configurabile)
- [x] CSS completo: scanlines CRT, glitch H1, tipografia (Cinzel/Exo 2/Share Tech Mono)
- [x] Matrix rain canvas nel parent document (escape iframe), opacity configurabile
- [x] Scrollbar teal 3px, padding-top ridotto

### v1.11.0 — Branding + UX Polish ✅
**Data:** 2026-02-24

**Nuovi file:**
- `branding.yaml`: Personalizzazione titolo, icona e banner novità
- `config/branding.py`: `load_branding()` + 6 costanti (APP_TITLE, APP_ICON, APP_SUBTITLE, NEWS_BANNER_*)

**Modifiche:**
- [x] `config/__init__.py`: +12 export (6 branding + 4 session map)
- [x] `app.py`: Hardcoded → costanti branding, nudge spostato in sidebar
- [x] `ui/socratic/buttons.py`: +`_render_model_timestamp()` nei 5 expander
- [x] `ui/socratic/session_map.py`: Parser riscritto con regex + fallback robusto
- [x] `ui/sidebar/session_map_widget.py`: Mappa collassabile, popover tooltip, bottoni genera/rigenera
- [x] `ui/sidebar/conversations.py`: Reset stato F2 su caricamento conversazione
- [x] VERSION → 1.11.0

### v1.10.0 — Mappa Sessione (F2) ✅
**Data:** 2026-02-23
**Filosofia:** Attrito sul pensiero, non sulla risposta.
La Mappa Sessione rende visibile la cornice interpretativa invisibile
che si costruisce domanda dopo domanda (sovrascopo — Ligas).
Generata solo su richiesta esplicita dell'utente (delega consapevole — Quartarone).

**Nuovi file:**
- `ui/socratic/session_map.py`: SessionMapEntry, SessionMap, SessionMapAnalyzer
- `ui/sidebar/session_map_widget.py`: settings, nudge, display, tooltip

**Modifiche:**
- [x] `config/constants.py`: +SESSION_MAP_MODES, +3 costanti, VERSION → 1.10.0
- [x] `ui/socratic/__init__.py`: +6 export F2
- [x] `app.py`: +4 session_state keys, logica post-risposta, nudge sidebar, reset
- [x] 3 modalità: Progressiva / A soglia (default) / Disattivata
- [x] Nudge una sola volta per sessione
- [x] Tooltip "?" con crediti filosofici
- [x] Privacy-first: stesso client LLM, nessuna rete esterna aggiuntiva

### v1.9.2 — Prompt Epistemologici Potenziati ✅
**Data:** Febbraio 2026
**Filosofia:** Profondità epistemologica senza automazione.
I 5 prompt socratici riscritti con framework esplicito (Floridi/Eco/Quartarone).
Il test epistemologico resta all'umano: nessun validatore automatico AI-su-AI.

**Modifiche:**
- `ui/socratic/prompts.py`: 5 template potenziati
  - Alternative → 3 tipi distinti (Soluzione / Framing / Assunzione)
  - Assunzioni → tri-classificazione Fatti / Inferenze / Valutazioni + Test della Premessa
  - Limiti → Dominio / Contesto / Modello (Lettore Implicito da Eco)
  - Confuta → 2 livelli (Conclusioni + Struttura argomentativa)
  - Rifletti → 3 dimensioni (Presupposizioni / Destinatario Implicito / Domanda sotto la Domanda)

Nessun altro file modificato.

### v1.9.1 - 🎨 UI Polish + Cloud Config + Privacy Granulare (2026-02-11)
- [x] Chat bubble rendering unificato: singola `st.markdown()` con `markdown-it-py`
- [x] Colori dark/light professionali: dark default, light via `@media (prefers-color-scheme: light)`
- [x] Tipografia HTML completa dentro bolle (p, strong, a, code, pre, table, ul/ol)
- [x] `cloud_models.yaml`: config modelli cloud YAML-based (pattern `remote_servers.yaml`)
- [x] Sezione Cloud riscritta: YAML-first con selectbox modelli + fallback hardcoded
- [x] Parametri LLM in `st.expander` collassabile
- [x] `conversation_has_sensitive_content()` con euristica wiki/folder/attachments
- [x] Icone granulari conversazioni: 📚 Wiki, 📁 Cartella, 📎 Allegati, 🔒 su cloud
- [x] Warning cambio provider: avviso quando si passa a Cloud con dati sensibili in sessione
- [x] 3 livelli protezione privacy: Dialog → Warning → Hard block

### v1.9.0 - 📋 Socratic History + Persistence (2026-02-06)
- [x] `SocraticExploration` dataclass (7 campi: timestamp, button_type, original_question, ai_response_snippet, socratic_result, session_id, msg_index)
- [x] `SocraticHistory` classe con 8 metodi statici (add, get, stats, clear, serialize, load)
- [x] Widget sidebar: conteggi, breakdown per tipo, ultime 10 esplorazioni, cancellazione con conferma
- [x] Persistenza esplorazioni nel JSON conversazione (save/load/restore)
- [x] Auto-save dopo ogni esplorazione socratica (dirty flag pattern)
- [x] Sync cache UI: pulizia + ricostruzione cache expander al caricamento
- [x] Retrocompatibilità con conversazioni senza socratic_history
- [x] Privacy-first: dati in session_state + file locale JSON

### v1.8.0 - 🧠 UI Socratica Completa (2026-02-05)
- [x] Bottone "🎭 Confuta" - Avvocato del diavolo (punti deboli, falle logiche, controesempi)
- [x] Bottone "🪞 Rifletti" - Sfida la DOMANDA utente (perimetro decisionale, assunzioni non dette)
- [x] Toggle Modalità Socratica (sidebar): Veloce / Standard / Socratico
- [x] UI raggruppata in 2 sezioni: "Analizza la risposta" + "Sfida la domanda"
- [x] SOCRATIC_MODES dict in config/constants.py
- [x] Passaggio user_question a render_socratic_buttons per "Rifletti"
- [x] Rebranding completo: "Datapizza" → "DeepAiUG" in tutti i commenti

### v1.7.1 - 🖥️ Remote Servers + Security (2026-01-29)
- [x] `remote_servers.yaml` - Configurazione centralizzata server Ollama remoti
- [x] 3 modalità operative: fixed, selectable, custom_allowed
- [x] Lista modelli dinamica con bottone "🔄 Aggiorna modelli"
- [x] Funzioni loader in `config/settings.py` (pattern wiki_sources)
- [x] `security_settings.yaml` - Controllo visibilità API Keys Cloud
- [x] Default sicuro: keys nascoste, non copiabili
- [x] Bottone "🔄 Usa altra key" per cambio senza visualizzazione
- [x] Rebranding: "🍕 Datapizza" → "🧠 DeepAiUG"
- [x] Bugfix: Cloud API Key ora modificabile

### v1.7.0 - 🧠 Socratic Expansion (2026-01-27)
- [x] Bottone "🤔 Assunzioni" - Mostra assunzioni implicite della risposta
- [x] Bottone "⚠️ Limiti" - Mostra quando la risposta non funziona
- [x] Layout 3 bottoni indipendenti con cache separata
- [x] 3 expander con caption contestuali
- [x] Funzioni generate_assumptions() e generate_limits()

### v1.6.1 - 🧠 Socratic Buttons (2026-01-26)
- [x] Nuovo modulo `ui/socratic/`
- [x] Bottone "🔄 Genera alternative" sotto ogni risposta AI
- [x] Genera 3 interpretazioni alternative con presupposti diversi
- [x] Cache risposte socratiche in session_state
- [x] Integrazione con streaming esistente

### v1.6.0 - Streaming Responses (2026-01-25)
- [x] Streaming token-by-token per Ollama locale
- [x] Streaming token-by-token per Remote host
- [x] Implementazione con client.stream_invoke()
- [x] UI aggiornata con st.write_stream()
- [x] Footer rinominato: 🤖 DeepAiUG by Gilles

### v1.5.x - File Upload + Privacy (2026-01-11/16)
- [x] Upload file in chat (PDF, DOCX, TXT, MD)
- [x] Upload immagini per modelli Vision
- [x] Privacy-First: Upload bloccato su Cloud provider
- [x] Privacy Dialog per passaggio Local→Cloud
- [x] Wiki Bugfix + 4 wiki pubbliche di test

### v1.4.x - Architettura Modulare (2026-01-08/09)
- [x] Refactoring da monolite a packages (27 moduli)
- [x] DokuWikiAdapter + Multi-Wiki support
- [x] Entry point: `app.py`

### v1.3.x - Knowledge Base RAG (2026-01-05/07)
- [x] Sistema RAG completo con ChromaDB
- [x] LocalFolderAdapter + MediaWikiAdapter
- [x] Chunking intelligente configurabile
- [x] Privacy mode (blocco cloud con KB)

### v1.0.0 → v1.2.0 - Base (2026-01-01/04)
- [x] Multi-provider: Ollama, Remote, Cloud
- [x] Conversazioni multi-turno + Persistenza
- [x] Export: MD, JSON, TXT, PDF, ZIP

---

## 📋 Pianificate

### Ambiente ibrido, il seguito 📋
- [ ] Strada C di Annona (endpoint `place`), se Akaion la offre
- [ ] Prova dal vivo documentata
- [ ] Eventuale sblocco di RAG e upload verso il cloud con rizzo-pii, dopo averlo misurato sui documenti veri

### Knowledge Base, il seguito 📋
- [ ] **Interrogare più indici insieme**: oggi le risposte cercano in un indice solo, quello scelto nel menu «Indice in uso»
- [ ] **«Aggiorna» per le wiki**: oggi l'aggiornamento dei soli file cambiati vale per cartelle e vault; l'indice di una wiki si rifà per intero
- [ ] **Windows da provare**: l'indice della Knowledge Base (aggiornare, riprendere, liberare spazio) è provato su Linux
- [ ] **Il riconoscimento del testo (OCR) per i PDF scansionati**: oggi l'app li segnala («N PDF senza testo, non indicizzati») e non li legge

### v2.0.0 - Preparazione Semantic Layer
- [ ] Nella sezione «Docker & Deployment»: rizzo-pii e Annona come servizi del `docker-compose` (con la nota AGPL per l'immagine di rizzo-pii)
- [ ] Metadati JSON-LD sui documenti
- [ ] Export RDF base
- [ ] Template ontologie per settore
- [ ] Wizard "Definisci la tua semantica"

---

## 🎯 Obiettivi Futuri (v2.0.0)

### Semantic Layer Completo
- [ ] Knowledge Graph con NetworkX/Neo4j
- [ ] Validazione SHACL
- [ ] Query SPARQL
- [ ] RAG ibrido (vector + graph)

### Journaling Riflessivo
- [ ] Salvataggio riflessioni utente
- [ ] Tracking crescita capitale semantico
- [ ] Report settimanale apprendimento

### Docker & Deployment
- [ ] Dockerfile ottimizzato
- [ ] Docker Compose con Ollama
- [ ] Deployment one-click

### API REST
- [ ] Endpoint REST per integrazioni
- [ ] Authentication API
- [ ] Documentazione OpenAPI

---

## 🛠️ Architettura Attuale (v1.22.0)

```
datapizza-streamlit-interface/
├── app.py                    # Entry point
├── .streamlit/config.toml    # Tema Streamlit nativo (v1.11.1)
├── wiki_sources.yaml         # Config sorgenti
├── remote_servers.yaml       # Config server remoti
├── cloud_models.yaml         # Config modelli cloud (v1.9.1)
├── security_settings.yaml    # Impostazioni sicurezza + sezione hybrid: (v1.16.0)
├── branding.yaml             # Personalizzazione UI + Matrix rain (v1.11.0/v1.11.1)
├── requirements.txt          # Dipendenze (requirements-dev.txt: pytest)
│
├── config/                   # Configurazione
│   ├── constants.py          # VERSION, PATHS, WIKI_TYPES, VAULT_TYPES, SOCRATIC_MODES
│   ├── settings.py           # Loaders, API keys
│   ├── branding.py           # load_branding() (v1.11.0/v1.11.1)
│   └── hybrid_settings.py    # La sezione hybrid: di security_settings.yaml (v1.16.0)
│
├── core/                     # Logica core
│   ├── llm_client.py         # Factory LLM (+ immagini per i modelli vision, v1.15.3)
│   ├── conversation.py       # Messaggi
│   ├── persistence.py        # Salvataggio (+ socratic_history, kb_metadata)
│   ├── file_processors.py    # File upload extraction
│   ├── kb_chat_indexer.py    # KB Chat: le chat salvate in ChromaDB (v1.14.0)
│   ├── url_validator.py      # Dove risolve un URL: blocco SSRF (v1.15.2)
│   ├── egress.py             # La destinazione reale: in casa o fuori casa (v1.16.0)
│   ├── pii_client.py         # Client di rizzo-pii (v1.16.0)
│   ├── pii_guard.py          # Il guard: verso fuori casa solo segnaposto (v1.16.0)
│   ├── pii_memory.py         # I valori già tolti nella sessione (v1.16.0)
│   ├── annona_client.py      # Client di Annona (v1.16.0)
│   └── annona_bridge.py      # Annona nell'app: letture e gateway sperimentale (v1.16.0)
│
├── rag/                      # Sistema RAG
│   ├── models.py             # Document, Chunk
│   ├── chunker.py            # TextChunker
│   ├── embeddings.py         # Embedding multilingua e5-small (v1.15.0)
│   ├── vector_store.py       # ChromaDB: un indice per sorgente (v1.17.0)
│   ├── index_info.py         # I dati registrati con ogni indice, e i testi (v1.16.3)
│   ├── incremental.py        # «Aggiorna»: solo i file cambiati, e la ripresa (v1.18.0)
│   ├── chroma_folders.py     # Le cartelle degli indici tolti: la regola per cancellarle (v1.19.0)
│   ├── manager.py            # Orchestrazione
│   ├── vault.py              # Tipo di vault, elenco dei file, nascosti ed esclusioni (v1.13.0 → v1.19.0)
│   └── adapters/
│       ├── base.py           # WikiAdapter
│       ├── local_folder.py   # Cartelle e vault
│       ├── mediawiki.py      # MediaWiki
│       └── dokuwiki.py       # DokuWiki
│
├── knowledge_base/           # Dati KB (generato a runtime)
│   ├── vectorstore/          # ChromaDB: gli indici di vault, cartelle e wiki
│   ├── active_index.json     # L'indice in uso (v1.17.0)
│   ├── chat_kb_vectorstore/  # ChromaDB della KB Chat (v1.14.0)
│   └── chat_kb_meta.json     # Data dell'ultima indicizzazione della KB Chat
│
├── export/                   # Export
│   └── exporters.py          # MD, JSON, TXT, PDF, ZIP
│
├── installer/                # Installer, updater e check (Windows, macOS, Linux)
│
├── tests/                    # Test suite (pytest)
│   ├── conftest.py           # CPU, cartelle temporanee, protezione sui file aperti
│   └── test_*.py             # 40 file
│
├── docs/                     # Documentazione (spec, ADR, audit, guide della KB Chat)
│
└── ui/                       # Interfaccia
    ├── styles.py             # CSS delle bolle, indicatore di scrittura
    ├── style.py              # Matrix Theme CSS + rain (v1.11.1)
    ├── chat.py               # Integrato con socratic
    ├── conversation_reset.py # L'azzeramento della conversazione, in un posto solo (v1.16.1)
    ├── file_upload.py
    ├── privacy_warning.py
    ├── socratic/             # 🧠 5 bottoni + history + session map
    │   ├── __init__.py
    │   ├── prompts.py        # 5 template (alternative, assumptions, limits, confute, reflect)
    │   ├── buttons.py        # 5 bottoni + registrazione esplorazioni
    │   ├── history.py        # SocraticExploration + SocraticHistory
    │   ├── history_widget.py # Widget sidebar storico esplorazioni
    │   └── session_map.py    # SessionMap + SessionMapAnalyzer (F2)
    └── sidebar/
        ├── llm_config.py     # Provider, modello, parametri, ragionamento (v1.16.2)
        ├── loaded_models.py  # Il riquadro «In memoria sul server» e «Scarica dalla memoria» (v1.22.0)
        ├── knowledge_base.py # Il pannello della Knowledge Base: indici, «Aggiorna», «Cartelle escluse»
        ├── conversations.py  # + load socratic history
        ├── export_ui.py
        ├── session_map_widget.py  # Widget mappa sessione (F2)
        ├── kb_panel.py            # Pannello di gestione della KB Chat (v1.14.0)
        └── annona_panel.py        # Le letture di Annona (v1.16.0)
```

---

## 📦 Dipendenze per Feature

| Feature | Pacchetti |
|---------|-----------|
| Core | streamlit, datapizza-ai |
| RAG | chromadb, beautifulsoup4, pypdf |
| Embedding per il RAG (dalla 1.15.0) | sentence-transformers |
| MediaWiki | mwclient |
| DokuWiki | dokuwiki |
| Export PDF | reportlab |
| File Upload | python-docx, Pillow |
| Test (solo sviluppo, `requirements-dev.txt`) | pytest |
| Semantic (futuro) | rdflib, pyshacl, networkx |

---

## 🤝 Come Contribuire

1. Scegli una feature dalla roadmap
2. Apri una Issue per discuterne
3. Fork → Branch → PR
4. Segui le convenzioni del progetto

Vedi [CONTRIBUTING.md](CONTRIBUTING.md) per dettagli.

---

*Ultimo aggiornamento: 2026-12-08*
*DeepAiUG Streamlit Interface © 2026*
