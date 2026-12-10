# MANUALE DeepAiUG

**DeepAiUG Streamlit LLM Interface — Manuale di installazione, configurazione e utilizzo**

| | |
|---|---|
| **Prodotto** | DeepAiUG Chat 🧠 |
| **Versione documentata** | v1.22.0 |
| **Data manuale** | 2026-12-10 |
| **Repository** | https://github.com/EnzoGitHub27/datapizza-streamlit-interface |
| **Licenza** | MIT |
| **Autore progetto** | Vincenzo Iodice (EnzoGitHub27) — community DeepAiUG |

> Questo manuale è stato scritto e rivisto contro il codice della versione 1.16.0, l'8 novembre 2026, aggiornato lo stesso giorno per la 1.16.1 (le sette correzioni di sicurezza e dati: Cap. 9.3, 13, 14, 15, 16, 18, 20, 21 e Appendice B) il 10 novembre 2026 per la 1.16.2 (il ragionamento del modello: Cap. 12.2, 12.4, 13.2, Appendice A e B) il 6 dicembre 2026 per la 1.16.3 (l'indice della Knowledge Base che si vede: Cap. 9, 14, 18.2, Appendice A, B e C) lo stesso giorno per la 1.17.0 (più indici insieme e il menu degli indici già fatti: Cap. 8.1, 9.1, 9.3, 9.4, 14, 18.2 e Appendice C) e ancora lo stesso giorno per la 1.18.0 («Aggiorna», che ricalcola solo i file cambiati, e la ripresa di un'indicizzazione interrotta: Cap. 8.1, 9.1, 9.4, 14.1, 14.3, 14.4, il nuovo 14.5 «Limiti», Appendice A, B e C) e il 7 dicembre 2026 per la 1.18.1 (la cartella dell'indice tolto che si cancella, e «Libera spazio»: Cap. 8.1, 9.4, 14.1, 14.4, 14.5 e Appendice B) e l'8 dicembre 2026 per la 1.19.0 (le cartelle escluse dal pannello, i nascosti fuori dall'indice, la KB Chat che non lascia cartelle: Cap. 8.1, 9.1, 9.4, 14.1, 14.2, 14.4, 14.5 e Appendice B) e lo stesso giorno per la 1.19.1 (i PDF senza testo che si vedono, e il pulsante della sorgente nuova che aggiorna: Cap. 9.1, 14.2, 14.3, 14.4 e 14.5) e il 9 dicembre 2026 per la 1.20.0 (il menu dei modelli anche per un server che non è Ollama: Cap. 6.3, 12.2, 12.4, 13.1, Appendice A e B) e lo stesso giorno per la 1.21.0 (la riga durante il caricamento del modello e le immagini chieste al server: Cap. 11.2, 12.2, 13.1, Appendice A e B) e il 10 dicembre 2026 per la 1.22.0 (i modelli in memoria sul server e lo sgancio, le immagini lette dall'elenco di Ollama: Cap. 12.1, 12.2, 12.5 nuovo, 13.1, Appendice A e B). Documenta esclusivamente le funzionalità effettivamente presenti nella versione 1.22.0; le funzionalità pianificate per v2.0.0 (Semantic Layer, Knowledge Graph, Docker, API REST, journaling riflessivo) **non** sono trattate perché non ancora implementate.

---

## Indice

**Introduzione**
- [Capitolo 1 — Che cos'è DeepAiUG](#capitolo-1--che-cosè-deepaiug)

**PARTE I — Guida per il sistemista**
- [Capitolo 2 — Requisiti di sistema](#capitolo-2--requisiti-di-sistema)
- [Capitolo 3 — Installazione](#capitolo-3--installazione)
- [Capitolo 4 — Aggiornamento e diagnostica](#capitolo-4--aggiornamento-e-diagnostica)
- [Capitolo 5 — Avvio dell'applicazione](#capitolo-5--avvio-dellapplicazione)
- [Capitolo 6 — File di configurazione](#capitolo-6--file-di-configurazione)
- [Capitolo 7 — Gestione delle chiavi API](#capitolo-7--gestione-delle-chiavi-api)
- [Capitolo 8 — Architettura dati e directory](#capitolo-8--architettura-dati-e-directory)
- [Capitolo 9 — Il motore RAG in dettaglio](#capitolo-9--il-motore-rag-in-dettaglio)
- [Capitolo 10 — Sicurezza e raccomandazioni operative](#capitolo-10--sicurezza-e-raccomandazioni-operative)

**PARTE II — Manuale utente**
- [Capitolo 11 — Primi passi: l'interfaccia](#capitolo-11--primi-passi-linterfaccia)
- [Capitolo 12 — Connessione e scelta del modello](#capitolo-12--connessione-e-scelta-del-modello)
- [Capitolo 13 — La chat: messaggi e allegati](#capitolo-13--la-chat-messaggi-e-allegati)
- [Capitolo 14 — Knowledge Base documentale (cartelle, wiki, vault)](#capitolo-14--knowledge-base-documentale-cartelle-wiki-vault)
- [Capitolo 15 — KB Chat: le conversazioni come memoria](#capitolo-15--kb-chat-le-conversazioni-come-memoria)
- [Capitolo 16 — Le funzioni socratiche](#capitolo-16--le-funzioni-socratiche)
- [Capitolo 17 — La Mappa Sessione](#capitolo-17--la-mappa-sessione)
- [Capitolo 18 — Gestione delle conversazioni](#capitolo-18--gestione-delle-conversazioni)
- [Capitolo 19 — Esportazione](#capitolo-19--esportazione)
- [Capitolo 20 — Privacy: come DeepAiUG protegge i tuoi dati](#capitolo-20--privacy-come-deepaiug-protegge-i-tuoi-dati)
- [Capitolo 21 — L'ambiente ibrido: rizzo-pii e Annona (v1.16.0)](#capitolo-21--lambiente-ibrido-rizzo-pii-e-annona-v1160)

**Appendici**
- [Appendice A — Tabella dei limiti e valori predefiniti](#appendice-a--tabella-dei-limiti-e-valori-predefiniti)
- [Appendice B — Risoluzione dei problemi](#appendice-b--risoluzione-dei-problemi)
- [Appendice C — Glossario](#appendice-c--glossario)

---

# Capitolo 1 — Che cos'è DeepAiUG

DeepAiUG è un'interfaccia web (basata su Streamlit) per dialogare con modelli linguistici (LLM), progettata secondo due principi fondanti:

1. **Privacy-first.** Il funzionamento predefinito è completamente locale: il modello gira su Ollama sulla macchina dell'utente o su un server della rete locale. L'uso di provider cloud (OpenAI, Anthropic, Google) è possibile ma sorvegliato: con la Knowledge Base attiva l'invio al cloud è bloccato; con documenti caricati nella sessione è richiesta una conferma esplicita; in altri casi (per esempio una chat caricata che contiene dati locali) c'è solo un avviso — vedi Capitolo 20.
2. **Approccio socratico.** L'applicazione non si limita a rispondere: offre strumenti ("bottoni socratici", "Mappa Sessione") che restituiscono attrito cognitivo, aiutando l'utente a esaminare assunzioni, limiti e prospettive alternative invece di delegare il giudizio all'AI. Questi strumenti sono sempre disattivabili: l'attrito ha valore solo se scelto (si veda `PHILOSOPHY.md` nel repository).

**Funzionalità principali in sintesi:**

- Chat multi-turno con risposte in streaming, verso tre tipi di backend: **Ollama locale**, **server remoto** (API compatibile OpenAI, tipicamente Ollama in LAN), **provider cloud** (OpenAI, Anthropic, Google Gemini, endpoint custom). Anthropic e Google richiedono pacchetti aggiuntivi che gli installer non installano (vedi 2.3).
- **Upload di file** in chat (PDF, TXT, MD, DOCX, immagini) con estrazione del testo.
- **Knowledge Base documentale (RAG)**: indicizzazione di cartelle locali, wiki MediaWiki/DokuWiki, vault Obsidian/LogSeq/export Notion, con ricerca semantica multilingua (ChromaDB + embedding `intfloat/multilingual-e5-small`).
- **KB Chat epistemica**: le conversazioni salvate possono essere marcate per rilevanza e reindicizzate come memoria consultabile nelle risposte future.
- **Funzioni socratiche**: 5 bottoni di analisi critica sotto ogni risposta, storico delle esplorazioni, tre livelli di profondità.
- **Mappa Sessione**: analisi su richiesta della "cornice implicita" costruita dalle domande della sessione.
- **Persistenza e export**: salvataggio automatico delle conversazioni, esportazione in Markdown, JSON, TXT, PDF e ZIP batch.
- **Branding personalizzabile** (titolo, icona, banner, tema "Matrix" con pioggia di caratteri).
- **Vision locale**: immagini allegate ai modelli vision, solo verso destinazioni «in casa» (dalla 1.15.3).
- **Ambiente ibrido** (dalla 1.16.0, opzionale e spento per default): rizzo-pii toglie i dati personali prima del cloud, Annona mostra le sue decisioni o fa da gateway sperimentale; e per tutti i blocchi conta la **destinazione reale** del testo (Capitolo 21).

**Nota sui nomi:** la cartella/repository si chiama `datapizza-streamlit-interface` (usa il framework `datapizza-ai` per i client LLM), ma il prodotto si chiama **DeepAiUG** e l'installer lo colloca in `~/DeepAiUG`. La versione autorevole è quella dichiarata in `config/constants.py` (`VERSION = "1.16.2"`); dalla 1.16.0 anche `pyproject.toml` dice la stessa versione (`1.16.2`), ma resta solo metadato del pacchetto Poetry.

---

# PARTE I — GUIDA PER IL SISTEMISTA

# Capitolo 2 — Requisiti di sistema

## 2.1 Sistemi operativi supportati

| OS | Supporto | Note |
|---|---|---|
| Linux | ✅ Installer dedicato | Debian/Ubuntu/Mint (`apt`), Fedora/RHEL/CentOS (`dnf`), Arch/Manjaro (`pacman`) |
| macOS | ✅ Installer dedicato | Con o senza Homebrew; richiede Xcode Command Line Tools |
| Windows 11 | ✅ Installer `.bat` | Documentato in `installer/README_installer.md` |

## 2.2 Python

- **Requisito operativo verificato dagli script**: Python **≥ 3.10**.
- Quando Python manca: su **Windows** l'installer scarica Python 3.12.10; su **macOS** usa Homebrew (`python@3.12`) o scarica `python-3.12.10-macos11.pkg`; su **Linux** installa il `python3` della distribuzione (apt/dnf/pacman), qualunque versione sia. Su Windows un Python già presente nel PATH viene usato senza controllarne la versione.
- **Poetry non è un percorso supportato**: `pyproject.toml` (che richiede `python >= 3.12, < 3.14`) non elenca tutte le dipendenze (mancano tra gli altri chromadb, sentence-transformers, pypdf, mwclient, dokuwiki, reportlab, python-docx, Pillow) e ha pin diversi da `requirements.txt`. Usare `requirements.txt`, come fanno gli installer.

## 2.3 Dipendenze principali (`requirements.txt`)

Dalla v1.15.2 il `requirements.txt` **pinna tutte le dipendenze** (`==`) per build riproducibili (fix M4 dell'audit di sicurezza). Il requisito minimo di compatibilità resta `streamlit>=1.28.0`, ma la v1.15.2 pinna `streamlit==1.53.1`. Nella stessa versione il deprecato `PyPDF2` è stato sostituito dal fork manutenuto `pypdf`.

| Area | Pacchetti (pin v1.15.2) |
|---|---|
| Core | `streamlit==1.53.1`, `python-dotenv==1.2.2`, `pyyaml==6.0.3` |
| Framework LLM | `datapizza-ai==0.0.9` (con `datapizza-ai-core`, `datapizza-ai-embedders-openai`, `datapizza-ai-vectorstores-qdrant`, `datapizza-ai-clients-openai`) e `datapizza-ai-clients-openai-like==0.0.11`. Gli installer fanno prima `pip install datapizza-ai` **senza versione** (gli updater con `--upgrade`), poi `requirements.txt` riporta i pin |
| RAG | `chromadb==1.4.1`, `sentence-transformers==5.4.1`, `beautifulsoup4==4.15.0`, `pypdf==6.14.2` |
| Wiki | `mwclient==0.11.0`, `dokuwiki==1.3.3` |
| Export | `reportlab==4.4.9` |
| Upload file | `python-docx==1.2.0`, `Pillow==12.3.0` |

⚠️ **Anthropic e Google Gemini non funzionano con la sola installazione standard**: usano i client `datapizza-ai-clients-anthropic` e `datapizza-ai-clients-google`, che non sono in `requirements.txt` e non vengono installati dagli installer. Senza di essi, scegliendo quei provider la domanda resta in chat segnata «⚠️ **Non inviata** — ImportError: …». Per usarli: `pip install datapizza-ai-clients-anthropic datapizza-ai-clients-google` dentro il venv (`~/DeepAiUG/venv`). OpenAI e gli endpoint compatibili OpenAI funzionano senza pacchetti aggiuntivi.

⚠️ **Ordine di installazione critico**: `datapizza-ai` va installato **prima** di `requirements.txt`, perché `datapizza-ai-clients-openai-like` ne dipende. Gli installer ufficiali rispettano già quest'ordine.

⚠️ **Spazio disco**: `sentence-transformers` trascina `torch` come dipendenza (≈ 888 MB su Linux, ≈ 250 MB su Mac). Al primo utilizzo del RAG viene inoltre scaricato da HuggingFace il modello di embedding `intfloat/multilingual-e5-small` (≈ 118 MB, cache in `~/.cache/huggingface/hub/`); dalla 1.16.0, se è già sul disco, si carica senza nessuna richiesta di rete (Cap. 9.3).

## 2.4 Ollama e hardware

- **Ollama** è il motore LLM locale. Gli installer lo installano automaticamente (Linux: `curl -fsSL https://ollama.com/install.sh | sh`; macOS: Homebrew, script o zip in `/Applications/`).
- **GPU: non richiesta.** L'embedding RAG gira dentro il processo Streamlit: sulla GPU solo se la build di torch installata la supporta, altrimenti in CPU (dalla v1.15.4; prima, su schede come la MX250, l'indicizzazione falliva con «no kernel image»). `DEEPAIUG_EMBEDDINGS_DEVICE=cpu` o `cuda` forza la scelta; il device scelto compare una volta nel terminale («🧮 Embedding … su cpu: …»).
- Modello LLM suggerito dagli installer in base alla RAM:

| RAM | Modello suggerito | Alternative |
|---|---|---|
| < 8 GB | `phi3:mini` | `tinyllama` |
| 8–15 GB | `llama3.2:3b` | `phi3`, `phi3:mini` |
| 16–31 GB | `mistral:7b` | `llama3.2:3b`, `gemma2:9b` |
| ≥ 32 GB | `llama3.1:8b` | `mistral:7b`, `gemma2:9b` |

---

# Capitolo 3 — Installazione

Gli script si trovano nella cartella `installer/`. I file `install.sh` e `install.bat` nella root sono solo un rimando informativo.

**Percorsi e costanti comuni a tutti gli script:**

| Variabile | Valore |
|---|---|
| Cartella di installazione | `~/DeepAiUG` |
| Virtualenv | `~/DeepAiUG/venv` |
| Sorgente | ZIP del branch `main` da GitHub |
| Log installazione | `~/DeepAiUG_install_log.txt` |

## 3.1 Installazione su Linux — `installer/installa_deepaiug_linux.sh`

Lo script esegue 11 passi, con conferma iniziale (`s/n`):

1. Disclaimer e conferma dell'utente.
2. Rilevamento del package manager (apt/dnf/pacman), della RAM (`free`) e della GPU (`lspci`).
3. Verifica/installazione di Python ≥ 3.10 (su apt installa anche `python3-venv`).
4. Verifica/installazione di `curl` e `unzip`.
5. Verifica/installazione di Ollama.
6. Creazione di `~/DeepAiUG`, download dello ZIP in `/tmp`, estrazione e copia dei file.
7. Creazione del virtualenv, aggiornamento di pip, installazione di `datapizza-ai` e poi `pip install -r requirements.txt --prefer-binary` con output visibile a schermo (via `tee`, novità v1.15.1). In caso di errore pip lo script termina con errore.
8. Suggerimento del modello LLM in base alla RAM (INVIO = accetta il default).
9. Avvio di `ollama serve` in background e `ollama pull` del modello scelto (non bloccante se fallisce).
10. Creazione del launcher `~/DeepAiUG/avvia_deepaiug.sh` (avvia Ollama se spento, attiva il venv, lancia Streamlit) e della voce di menu `~/.local/share/applications/deepaiug.desktop` (nome "DeepAiUG", icona `deepaiug-logo.png`, terminale visibile).
11. Riepilogo finale con percorso del log.

## 3.2 Installazione su macOS — `installer/installa_deepaiug_mac.sh`

Stessa logica in 12 passi, con queste differenze:

- Rilevamento hardware con `sysctl hw.memsize`, `system_profiler`, `sw_vers`.
- Verifica/installazione delle **Xcode Command Line Tools** (`xcode-select --install`).
- **Homebrew opzionale**: se presente (o se l'utente acconsente a installarlo) viene usato per Python e Ollama; altrimenti download diretto (`.pkg` da python.org, zip di Ollama in `/Applications/`).
- Launcher: `~/DeepAiUG/DeepAiUG.command` e, in modalità best-effort, un bundle `~/DeepAiUG/DeepAiUG.app` con icona `.icns` generata dal logo (via `sips` + `iconutil`) e rimozione della quarantena.
- **Nota Gatekeeper**: alla prima esecuzione può servire tasto destro → "Apri".

## 3.3 Installazione su Windows 11 — `installer/INSTALLA_DeepAiUG.bat`

- Tasto destro su `INSTALLA_DeepAiUG.bat` → **«Esegui come amministratore»**: lo script verifica i permessi (`net session`) e si ferma se mancano.
- Installa in `%USERPROFILE%\DeepAiUG`, con log in `%USERPROFILE%\DeepAiUG_install_log.txt`.
- Se mancano, scarica **Python 3.12.10** (python.org) e **Ollama** (`OllamaSetup.exe`). Un Python già nel PATH si usa solo se è almeno la 3.10 (l'alias del Microsoft Store viene scartato); Ollama si cerca in `%LOCALAPPDATA%\Programs\Ollama`, dove lo mette `OllamaSetup.exe`, e nella cartella delle versioni vecchie `%LOCALAPPDATA%\Ollama`.
- Dalla 1.16.1 la cartella di installazione si crea **prima** dei download: nella 1.16.0, su un computer senza Python o senza Ollama, il download falliva perché la cartella non c'era ancora.
- Crea il launcher `%USERPROFILE%\DeepAiUG\DeepAiUG.bat` e l'**icona DeepAiUG sul Desktop** (`DeepAiUG.lnk`) per l'avvio.
- Aggiornamento: `installer/AGGIORNA_DeepAiUG.bat`; diagnostica: `installer/CHECK_DeepAiUG.bat` (vedi anche `installer/INIZIA-QUI.txt`).

## 3.4 Cosa fare dopo l'installazione

1. Avviare dal menu applicazioni (Linux), dal `.app`/`.command` (macOS) o dall'icona sul Desktop (Windows): il browser si apre in 20–30 secondi.
2. (Facoltativo) Personalizzare i file YAML di configurazione — vedi Capitolo 6.
3. (Facoltativo) Configurare le chiavi API cloud — vedi Capitolo 7.

---

# Capitolo 4 — Aggiornamento e diagnostica

## 4.1 Aggiornamento — `aggiorna_deepaiug_linux.sh` / `aggiorna_deepaiug_mac.sh` / `AGGIORNA_DeepAiUG.bat`

Gli script di aggiornamento (log in `~/DeepAiUG_update_log.txt`; gli script Linux e Mac sono uguali salvo i testi; quello Windows va lanciato come amministratore):

1. Verificano la presenza di `~/DeepAiUG` e del virtualenv.
2. Leggono la versione installata da `config/constants.py`.
3. **Eseguono un backup di `conversations/`** in `~/DeepAiUG_backup_conversations` (Windows: `%USERPROFILE%\DeepAiUG_backup_conversations`). È una cartella unica, senza data: a ogni aggiornamento i file con lo stesso nome vengono sovrascritti.
4. Scaricano ed estraggono il nuovo ZIP da GitHub.
5. **Aggiornano solo il codice**: `app.py`, `requirements.txt`, `pyproject.toml` e le cartelle `config/`, `core/`, `ui/`, `rag/`, `export/`, `installer/`, `.streamlit/`. Copiano soltanto: i file tolti a monte restano sul disco. **Non** copiano documentazione e test: `docs/` (compresa `docs/SPEC_v1.16.0_hybrid.md`), `tests/`, `examples/`, `README.md`, `MANUALE_DeepAiUG.md`, `CHANGELOG.md`, `NOTICE`, `LICENSE`, `requirements-dev.txt`. Per leggerli, usa il repository su GitHub.
6. **Preservano** (non toccano mai): `conversations/`, `secrets/`, `.env`, `branding.yaml`, `cloud_models.yaml`, `remote_servers.yaml`, `security_settings.yaml`, `wiki_sources.yaml`. ⚠️ `.streamlit/` invece **viene sovrascritta**: un tema personalizzato o una sezione `[server]` aggiunta a `.streamlit/config.toml` si perdono a ogni aggiornamento (meglio passare le opzioni server sulla riga di comando, Cap. 5.2).
7. Aggiornano `datapizza-ai` e le dipendenze (`pip install -r requirements.txt --upgrade --prefer-binary`, output visibile).
8. Mostrano un riepilogo con vecchia e nuova versione.

⚠️ **Aggiornando alla 1.16.0 da una versione precedente: la sezione `hybrid:` non c'è.** Poiché `security_settings.yaml` viene preservato, chi aggiorna tiene il proprio file, senza la sezione dell'ambiente ibrido. È giusto così: senza sezione l'ibrido resta **spento** e l'app si comporta come la 1.15.4 (salvo la regola della destinazione reale, Cap. 21.4). Per accenderlo:

1. apri `~/DeepAiUG/security_settings.yaml` con un editor di testo;
2. aggiungi in fondo il blocco `hybrid:` del Capitolo 21.3 (lo stesso del file `security_settings.yaml` nel repository su GitHub), rispettando i rientri di due spazi;
3. installa e avvia rizzo-pii (ed eventualmente Annona) come nel Capitolo 21.2, poi metti `enabled: true` dove serve;
4. riavvia DeepAiUG. Se il blocco è scritto male, l'app non lo ignora: blocca gli invii verso fuori casa con «🛡️ Configurazione ibrida non valida, messaggio non inviato: …» finché non lo correggi.

⚠️ **Dopo l'aggiornamento a v1.15.0 o successive** da una versione precedente: il modello di embedding è cambiato, quindi le collection ChromaDB esistenti vengono automaticamente svuotate al primo avvio (migration check). Gli utenti devono **ri-indicizzare** le proprie sorgenti (cartelle/wiki/vault) e premere "🔄 Aggiorna KB Chat". Il primo utilizzo scarica il nuovo modello (~118 MB).

## 4.2 Diagnostica — `check_deepaiug.sh`

Script unico per Linux e macOS (rileva l'OS con `uname -s`); su Windows si usa `installer/CHECK_DeepAiUG.bat`. Verifica: Python ≥ 3.10, presenza di Ollama (nel PATH o in `/Applications/Ollama.app`), esistenza di `~/DeepAiUG`, del venv e di `requirements.txt`; elenca i modelli con `ollama list` e mostra le ultime 20 righe del log di installazione. Al termine stampa il conteggio errori e l'esito.

---

# Capitolo 5 — Avvio dell'applicazione

## 5.1 Comando di avvio

```bash
cd ~/DeepAiUG
source venv/bin/activate
streamlit run app.py        # oppure: python -m streamlit run app.py
```

I launcher creati dall'installer fanno esattamente questo, avviando prima Ollama se non è in esecuzione.

## 5.2 Porta e parametri server

- **Porta: 8501** (default Streamlit — non è configurata esplicitamente nel progetto).
- `.streamlit/config.toml` contiene **solo il tema** ("Matrix": `primaryColor = "#00d4aa"`, sfondo `#020c06`, testo `#c8ffd4`, font monospace). **Non** contiene alcuna sezione `[server]`: valgono i default di Streamlit, incluso il limite upload widget di **200 MB**: è il limite reale per file. Il valore `MAX_FILE_SIZE_MB = 10` di `config/constants.py` compare solo nel testo d'aiuto del widget e **non viene controllato** dal codice.
- Per cambiare porta o binding si possono usare le normali opzioni Streamlit, ad es. `streamlit run app.py --server.port 8502 --server.address 127.0.0.1`.

⚠️ **L'applicazione non ha autenticazione né isolamento per-utente**: chiunque raggiunga la porta 8501 è "l'utente". Non esporre la porta su reti non fidate senza un reverse proxy con autenticazione (vedi Capitolo 10).

---

# Capitolo 6 — File di configurazione

Tutti i file YAML risiedono nella **root del progetto** (per tutti tranne `branding.yaml` è accettato anche `config/<nome>.yaml`); sono letti con `yaml.safe_load`. Se un file manca o è malformato si usano i default, con un avviso nel terminale (es. «⚠️ Errore lettura security settings: …»). **Eccezione:** la sezione `hybrid:` di `security_settings.yaml` non ricade mai in silenzio sui default: un errore blocca gli invii verso fuori casa (Cap. 21.3). Nessuno di questi file viene sovrascritto dagli script di aggiornamento.

## 6.1 `branding.yaml` — personalizzazione dell'aspetto

```yaml
app:
  title: "DeepAiUG Chat"     # titolo dell'app (default)
  icon: "🧠"                  # icona (default)
  subtitle: ""                # sottotitolo; vuoto = nascosto
news_banner:
  enabled: true               # banner novità in alto
  # text: "..."               # testo personalizzato (commentato = default di versione)
  # version: "..."            # se assente vale VERSION di config/constants.py
matrix_rain: true             # effetto "pioggia Matrix" sullo sfondo
matrix_rain_intensity: 0.055  # opacità; range consigliato 0.01–0.20
```

## 6.2 `cloud_models.yaml` — provider cloud e modelli

Definisce i provider e i modelli mostrati nella UI **senza toccare il codice**. Non contiene chiavi API.

```yaml
settings:
  allow_custom_models: true   # se true, l'utente può digitare un modello non in lista ("✏️ Altro...")
providers:
  openai:
    name: "OpenAI"
    icon: "🟢"
    base_url: "https://api.openai.com/v1"
    models:
      - {id: "gpt-4o", name: "GPT-4o"}
      - {id: "gpt-4o-mini", name: "GPT-4o Mini"}
      - {id: "o3-mini", name: "o3-mini"}
    default_model: "gpt-4o-mini"
  anthropic:
    name: "Anthropic (Claude)"
    icon: "🟣"
    base_url: "https://api.anthropic.com/v1"
    models: [...]             # claude-sonnet-4-5-20250929, claude-haiku-4-5-20251001
    default_model: "claude-sonnet-4-5-20250929"
  google:
    name: "Google Gemini"
    icon: "🔵"
    base_url: "https://generativelanguage.googleapis.com/v1beta/openai"
    models: [...]             # gemini-2.0-flash, gemini-2.5-pro-preview-06-05
    default_model: "gemini-2.0-flash"
  custom:
    name: "Custom"
    icon: "⚙️"
    base_url: ""              # da scrivere qui: la UI non ha un campo Base URL
    models: []
    default_model: ""
```

Regole da sapere:

- **Il client si sceglie dal `name`**: solo `"OpenAI"`, `"Anthropic (Claude)"` e `"Google Gemini"`, scritti esattamente così, usano i client nativi, e per loro il `base_url` del file **non conta**. Un provider rinominato o aggiunto (es. `mistral`) passa dal client compatibile OpenAI con il `base_url` scritto qui.
- **La chiave di un provider aggiunto** si legge da `<ID>_API_KEY` (id in maiuscolo: `mistral` → `MISTRAL_API_KEY`) o da `secrets/<id>_key.txt`.
- ⚠️ Per **Custom** la UI non ha un campo Base URL: vale il `base_url` scritto qui dal sistemista. **Nel file fornito è vuoto**, e un URL vuoto conta come destinazione non verificabile, cioè «fuori casa»: finché il sistemista non lo compila, Custom non è utilizzabile.

Se il file manca, la UI usa i provider hardcoded in `config/constants.py` (OpenAI → `gpt-4o-mini`, Anthropic → `claude-sonnet-4-20250514`, Google → `gemini-1.5-pro`, Custom).

## 6.3 `remote_servers.yaml` — i server di modelli della tua rete

È il file dietro il menu **«Server»** di «Remote host» (Cap. 12.2): ogni voce del file è una voce del menu. Chi usa l'app sceglie la voce, preme «🔄 Aggiorna modelli» e trova i modelli di quel server, senza scrivere indirizzi né porte. Senza il file l'app funziona lo stesso: al posto del menu c'è il campo **Host**.

**I due tipi di server.** L'app li riconosce da sola, quando si preme «🔄 Aggiorna modelli»: nel file non c'è un campo per dirlo.

| Tipo | Porta di solito | Nomi dei modelli | Provato |
|---|---|---|---|
| **Ollama** | 11434 | quelli di Ollama: `llama3.2:latest`, `gpt-oss:20b` | sì |
| **Server compatibile con OpenAI**: `llama-server` di llama.cpp | 8080 | quelli di Hugging Face, con «/» e «:»: `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M` | sì (dalla 1.20.0) |
| LM Studio, vLLM | 1234, 8000 | quelli che dà il server | no: usano lo stesso elenco (`/v1/models`), ma non li ho provati |

Sulla stessa macchina possono girare tutti e due, su porte diverse: nel file sono due voci.

**Il file della repo è un esempio vero:** contiene i cinque server della mia rete di casa. ⚠️ Gli indirizzi sono i miei: a casa tua non rispondono, e vanno cambiati con quelli delle tue macchine.

```yaml
mode: "custom_allowed"        # "fixed" | "selectable" | "custom_allowed"
default_server: "dgx_ollama"  # la voce già scelta quando apri «Remote host»
servers:
  precision_ollama:           # la chiave: un nome tuo, senza spazi
    name: "Ollama · P6000"   # il nome nel menu «Server»
    icon: "🚀"                # se manca: 🖥️
    host: "192.168.1.21"      # indirizzo o nome della macchina; se manca: localhost
    port: 11434               # se manca: 11434
    description: "Ollama — Dell Precision 5820, Ubuntu, NVIDIA Quadro P6000 24 GB"
  precision_unsloth:          # la stessa macchina, l'altro server
    name: "Unsloth · P6000"
    icon: "🦙"
    host: "192.168.1.21"
    port: 8080                # llama-server a più modelli, con i GGUF di Unsloth
    description: "..."
  dgx_ollama:                 # 192.168.1.227, porta 11434
  dgx_unsloth:                # 192.168.1.227, porta 8080
  dopey:                      # 192.168.1.151, porta 11434
settings:
  connection_timeout: 10      # secondi d'attesa per l'elenco dei modelli (dalla 1.20.0; prima senza effetto)
  show_refresh_button: true   # mostra «🔄 Aggiorna modelli» e il menu «Modello»
```

| Voce nel menu | Indirizzo | Porta | Che cosa c'è dietro |
|---|---|---|---|
| 🚀 Ollama · P6000 | `192.168.1.21` | 11434 | Ollama su una workstation con una scheda da 24 GB |
| 🦙 Unsloth · P6000 | `192.168.1.21` | 8080 | `llama-server` a più modelli, con i GGUF scaricati da Unsloth Studio |
| 🧠 Ollama · DGX | `192.168.1.227` | 11434 | Ollama su un MSI EdgeXpert (DGX Spark) |
| 🦙 Unsloth · DGX | `192.168.1.227` | 8080 | `llama-server` a più modelli sulla stessa macchina |
| 🤖 Ollama · Dopey | `192.168.1.151` | 11434 | Ollama su un Jetson, per i modelli piccoli |

**I campi di una voce.** `name` è quello che si legge nel menu: metti davanti ciò che distingue la voce (nell'esempio, il tipo di server), perché a menu chiuso la sidebar mostra solo l'inizio del nome («Ollama · P60…», «Unsloth · P6…»); `description` compare sotto il menu quando la voce è scelta, ed è il posto giusto per dire che cosa c'è dietro e su che macchina; `host` e `port` fanno l'indirizzo, che l'app chiama sempre come `http://<host>:<port>/v1`. `host` può essere un nome invece di un indirizzo (per esempio `edgexpert-2d4a.local`): deve risolversi dal computer dove gira l'app, altrimenti la destinazione conta come «fuori casa» e Knowledge Base e allegati sono bloccati (Cap. 21.4).

**Per aggiungere un server.** Copia una voce intera, dalla chiave a `description`; cambia la chiave, il nome, l'indirizzo e la porta; riavvia l'app. I rientri contano: due spazi per la chiave, quattro per i campi, mai il tasto Tab. Gli aggiornamenti dell'app non toccano questo file (Cap. 4.1): le voci nuove della repo, in una copia già installata, non arrivano da sole.

Significato di `mode`:
- `fixed` — l'utente usa solo il `default_server`, nessuna scelta;
- `selectable` — scelta dalla lista `servers`;
- `custom_allowed` — lista + possibilità di inserire un host manualmente con «✏️ Inserisci manualmente...» (default se il file è assente).

`default_server` è la voce già scelta all'apertura. Dalla 1.20.0 vale anche in `selectable` e `custom_allowed` (prima il menu partiva sempre dalla prima voce del file); se manca o è sbagliato, si parte dalla prima.

**Accendere un `llama-server` a più modelli.** Nel repository, in `examples/llama-server/`, ci sono i due file in uso sulla Precision (il preset e il servizio di systemd) con un `LEGGIMI.md`: a che cosa serve, i tre comandi per accenderlo, la porta aperta solo alla rete di casa. La cartella `examples/` non viene copiata dagli script di aggiornamento: si legge su GitHub.

## 6.4 `security_settings.yaml` — impostazioni di sicurezza

```yaml
cloud_api_keys:
  show_saved_keys: false      # default SICURO: chiavi salvate nascoste in UI
  hidden_message: "✅ Key salvata (nascosta per sicurezza)"
  visible_message: "✅ Key salvata (visibile)"
hybrid:                       # v1.16.0, tutto spento: vedi il Capitolo 21.3
  ...
# remote_servers:             # placeholder NON implementato
#   require_authentication: ...
#   log_connections: ...
```

`show_saved_keys` decide se la chiave salvata compare nella UI (in un campo password, mascherata ma rivelabile con l'occhio) o resta nascosta. La sezione `hybrid:` (dalla 1.16.0, spenta per default) è descritta nel Capitolo 21.3; chi aggiorna da una versione precedente non ce l'ha (Cap. 4.1). La sezione `remote_servers` è un segnaposto commentato senza effetto.

## 6.5 `wiki_sources.yaml` — sorgenti wiki e documentali

Definisce le sorgenti della Knowledge Base offerte all'utente. Struttura di primo livello:

```yaml
mode: "selectable"            # fixed | selectable | custom (Cap. 14.2); senza chiave: selectable; senza file: custom
default_source: "wikipedia_it"
sources:                      # (retrocompatibile con la vecchia chiave "wikis")
  <id>:
    name: "..."
    icon: "🌐"
    description: "..."
    type: mediawiki | dokuwiki | local
    url: ...                  # wiki; per type: local la chiave è folder_path
    api_path: "/w/api.php"    # MediaWiki
    namespaces: [0]
    max_pages: 30
    timeout: 30
    exclude_categories: [...] # o exclude_namespaces per DokuWiki
    requires_auth: false
    password: "${DOKUWIKI_PASS}"  # credenziali via variabili d'ambiente ${VAR}
global_settings:
  cache_dir: "wiki_cache"     # relativo alla cartella da cui si avvia l'app
  cache_ttl_hours: 24         # letto ma senza effetto
  request_delay: 0.5          # pausa tra richieste HTTP (rispetto dei server)
  batch_size: 50
  strip_wiki_markup: true
  include_metadata: true      # letto ma senza effetto
  user_agent: "DatapizzaBot/1.4.1 (...)"
```

Il file di esempio contiene 9 sorgenti: 2 MediaWiki interne/di test, 2 DokuWiki, 1 cartella locale, e 4 wiki pubbliche di prova (Wikipedia IT/EN, Wikivoyage IT, Wikibooks IT). Le credenziali (`username`, `password`, `api_key`, `token`) possono essere espresse come `${NOME_VARIABILE}` e vengono espanse dalle variabili d'ambiente; il valore deve essere **tutto** `${…}` (niente testo prima o dopo).

## 6.6 Variabili d'ambiente riconosciute

| Variabile | Effetto |
|---|---|
| `OPENAI_API_KEY` | Chiave OpenAI |
| `ANTHROPIC_API_KEY` | Chiave Anthropic |
| `GOOGLE_API_KEY` | Chiave Google Gemini |
| `CUSTOM_API_KEY` | Chiave per provider custom |
| `<ID>_API_KEY` | Chiave di un provider aggiunto in `cloud_models.yaml` (es. `MISTRAL_API_KEY`) |
| `DEEPAIUG_EMBEDDING_MODEL` | Override del modello di embedding RAG (es. `intfloat/multilingual-e5-base`) |
| `DEEPAIUG_EMBEDDINGS_DEVICE` | `cpu` o `cuda`: forza il device degli embedding (Cap. 2.4) |
| `${VAR}` nei YAML wiki | Credenziali wiki espanse a runtime |

È supportato un file **`.env`** nella root (caricato con `python-dotenv`), ma viene letto **solo quando la sidebar cerca una chiave cloud**: vale per le chiavi API. Le variabili `DEEPAIUG_*` e le `${VAR}` delle wiki vanno impostate nell'ambiente prima di avviare l'app (per esempio nel launcher), non in `.env`.

---

# Capitolo 7 — Gestione delle chiavi API

Le chiavi dei provider cloud **non** stanno in `cloud_models.yaml`. Sono lette in quest'ordine di precedenza:

1. **Variabile d'ambiente** (o `.env` nella root): `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `CUSTOM_API_KEY`.
2. **File secrets**: `secrets/<provider>_key.txt` (es. `secrets/openai_key.txt`, `secrets/anthropic_key.txt`).
3. **Interfaccia web**: l'utente inserisce la chiave nella sidebar; il bottone "💾 Salva" la scrive in `secrets/<provider>_key.txt` (la cartella viene creata al bisogno).

⚠️ Se la variabile d'ambiente è impostata, vince sempre: una chiave salvata dalla UI viene scritta nel file ma **non usata**, anche se la UI conferma il salvataggio. E la UI mostra «✅ Key salvata (…)» anche quando la chiave viene dall'ambiente.

**Precauzioni per l'amministratore:**

- `secrets/` è esclusa da git (`.gitignore`), ma i file sono salvati **in chiaro**. Dalla v1.15.2 le chiavi salvate dalla UI hanno permessi **0600** (solo il proprietario); controllare i permessi solo dei file creati a mano (`chmod 600 secrets/*.txt`) e preferire variabili d'ambiente o `.env` con permessi ristretti.
- La cartella `secrets/` viene creata con i permessi di default del sistema: restringila a mano (`chmod 700 secrets`) su macchine condivise.
- La visualizzazione delle chiavi salvate nella UI è disattivata di default (`show_saved_keys: false` in `security_settings.yaml`); lasciarla così salvo necessità.
- Non lasciare copie di backup dei file chiave in cartelle sincronizzate o mondo-leggibili.

---

# Capitolo 8 — Architettura dati e directory

Tutti i percorsi sono relativi alla cartella di installazione (`~/DeepAiUG` con l'installer).

| Percorso | Contenuto | Note |
|---|---|---|
| `conversations/` | Conversazioni salvate, un JSON per chat: `conv_YYYYMMDD_HHMMSS.json` | Backuppata dagli script di update |
| `knowledge_base/vectorstore/` | Vector store ChromaDB della KB documentale (wiki/cartelle/vault) — `chroma.sqlite3` + cartelle UUID | Dalla 1.17.0 una collection per sorgente: `kb_<tipo>_<nome>_<impronta>` (es. `kb_local_ferrolago-brain_a4c06fb67e6c`); `wiki_knowledge_base` è quella di prima della 1.17.0, adottata col suo nome (Cap. 9.1). Una collection che finisce in `.tmp` è un'indicizzazione in corso o rimasta a metà: dalla 1.18.0 quella di una cartella o di un vault non si toglie da sola, si riprende o si butta via dal pannello (Cap. 14.4). Ogni cartella UUID è l'indice di una collection: dalla 1.18.1 quella di un indice tolto si cancella, e quelle rimaste dalle versioni di prima si tolgono con «🧹 Libera spazio» (Cap. 14.4) |
| `knowledge_base/active_index.json` | L'indice in uso (dalla 1.17.0): il nome della sua collection | Se manca o indica un indice che non c'è più, vale il più recente. Si può cancellare |
| `knowledge_base/chat_kb_vectorstore/` | Vector store ChromaDB della KB Chat | Collection: `deepaiug_chat_kb`. Dalla 1.19.0, quando la collection si rifà perché è cambiato il modello degli embedding, la cartella UUID di quella vecchia si cancella (Cap. 9.4) |
| `knowledge_base/chat_kb_meta.json` | Metadati indicizzazione KB Chat (`last_indexed`, `chats_indexed`, `total_chunks`) | |
| `wiki_cache/` | File `sync_<hash dell'URL>.json` / `sync_doku_<hash>.json`: **solo statistiche** dell'ultimo sync wiki (pagine totali/caricate, URL, timestamp) — non contengono le pagine | |
| `secrets/` | Chiavi API in file di testo | In chiaro — vedi Cap. 7 |
| `.env` | Variabili d'ambiente opzionali | |
| `~/.cache/huggingface/hub/` | Cache del modello di embedding scaricato | Fuori dal progetto |
| `~/DeepAiUG_install_log.txt`, `~/DeepAiUG_update_log.txt` | Log di installazione e aggiornamento | Fuori dal progetto |
| `~/DeepAiUG_backup_conversations/` | Backup delle conversazioni fatto dall'updater | Fuori dal progetto, sovrascritto a ogni aggiornamento |
| Launcher | `avvia_deepaiug.sh` + `~/.local/share/applications/deepaiug.desktop` (Linux), `DeepAiUG.command`/`DeepAiUG.app` (Mac), `DeepAiUG.bat` + `DeepAiUG.lnk` sul Desktop (Windows) | Creati dall'installer |

**Contenuto di un file conversazione**: `conversation_id`, `created_at`, `last_updated`, `model` e `provider` (dell'ultima risposta; `models_used` se hanno risposto più modelli), i messaggi completi, `stats` (`total_messages`, `tokens_estimate`), le impostazioni della Knowledge Base usata (`knowledge_base`), lo storico delle esplorazioni socratiche, i metadati KB (`kb_metadata`: `includi_in_kb`, `rilevanza`, `tipo`, `note`) e il flag `vault_used` (true se la chat è stata condotta con un vault attivo). Dalla 1.16.0, se è stato usato rizzo-pii, anche `pii_guard` e, nei messaggi, `pii_removed`: **solo il numero** dei dati tolti, mai i valori.

**L'ambiente ibrido non crea file**: la tabella segnaposto → valore vive solo in memoria (Cap. 21.5); il registro di Annona è del servizio Annona, che DeepAiUG legge via HTTP. Su disco restano solo la sezione `hybrid:` di `security_settings.yaml` e i conteggi nel JSON.

---

# Capitolo 9 — Il motore RAG in dettaglio

Riferimento tecnico per il sistemista; l'uso dal punto di vista dell'utente è nei Capitoli 14–15.

## 9.1 Pipeline

`Adapter (sorgente) → Chunker → Embedding → ChromaDB → Retrieval top-k → contesto iniettato nel prompt`

L'orchestrazione è in `rag/manager.py` (`KnowledgeBaseManager`). **Dalla 1.17.0 ogni sorgente ha il suo indice**, cioè la sua collection in ChromaDB, e gli indici convivono: indicizzare una sorgente non tocca gli indici delle altre. La ricerca usa **l'indice in uso, e solo quello** (si sceglie dal menu, Cap. 14.4): interrogare più indici insieme non c'è. **Dalla 1.18.0 l'indice di una cartella o di un vault si aggiorna ricalcolando solo i file cambiati** («🔄 Aggiorna», più sotto e Cap. 14.4); «♻️ Rifai» e la prima indicizzazione lo costruiscono da capo. Le wiki si rifanno sempre per intero. Fino alla 1.16.3 la collection era una sola (`wiki_knowledge_base`) e una sorgente nuova sostituiva la precedente.

L'indice **resta su disco** fra un avvio e l'altro: non va rifatto a ogni avvio. Dalla 1.16.3, a ogni indicizzazione riuscita si registra con l'indice di che cosa è fatto: sorgente (il percorso della cartella o l'indirizzo della wiki), tipo, numero dei documenti e dei chunk, dimensione e sovrapposizione dei chunk, data e ora, chunk oltre il limite dell'embedder, secondi impiegati (`rag/index_info.py`). Questi dati stanno nei **metadati della collection** di ChromaDB (chiavi `index_…`), non in un file a parte: se la collection si svuota o si ricrea spariscono con lei, e non possono restare vecchi. Il banner e le statistiche li leggono da lì (Cap. 14.1 e 14.4), senza rileggere i chunk. Per un indice costruito prima della 1.16.3 il numero dei documenti si ricava una volta dai chunk (i `source` distinti) e si registra; sorgente, data e parametri restano «non registrato» finché non lo rifai.

**Il nome della collection** (`rag/index_info.py`: `source_key`, `collection_name`) è stabile e viene dal tipo e da una chiave della sorgente: `kb_<tipo>_<nome leggibile>_<impronta della chiave>`. Per cartelle e vault la chiave è il **percorso assoluto risolto**: la stessa cartella scritta con la barra finale, in modo relativo o con `~` è la stessa sorgente. Per MediaWiki è l'indirizzo più il percorso dell'API, per DokuWiki l'indirizzo più i namespace. **Mai le credenziali**: dall'indirizzo si tolgono nome utente, password e quello che segue `?`. Spostando o rinominando la cartella di un vault, la sorgente diventa un'altra: il vecchio indice resta nel menu (si può interrogare e cancellare, non rifare), e quello nuovo va indicizzato.

**Il registro degli indici sono le collection stesse** con i loro metadati: non c'è un file a parte che li elenchi, quindi l'elenco non può restare vecchio. Leggerlo costa poco (i metadati e il numero dei chunk di ogni collection, mai i chunk). Ai dati della 1.16.3 la 1.17.0 aggiunge: la chiave, il nome da mostrare, il tipo di vault, l'id della sorgente in `wiki_sources.yaml` (se viene da lì), le estensioni, le esclusioni, la ricorsione. Mai password o token. **Dalla 1.19.0 le esclusioni registrate si vedono e si cambiano dal pannello** («📂 Cartelle escluse», Cap. 14.4): l'elenco registrato con l'indice è quello che vale, così com'è, e quelle di serie del tipo di vault servono solo a riempire il campo la prima volta. **L'indice in uso** è una preferenza e sta in `knowledge_base/active_index.json`: resta fra un avvio e l'altro; se manca o indica un indice che non c'è più, vale il più recente.

**Gli indici di prima della 1.17.0 si adottano: non c'è niente da rifare.** Al primo avvio la collection `wiki_knowledge_base` resta col suo nome e diventa l'indice della sua sorgente (se è stata fatta con la 1.16.3: le si aggiungono, una volta, la chiave e il tipo di vault) oppure compare come «indice precedente (sorgente non registrata)» (se è più vecchia): si interroga e si cancella come le altre. Prende il nome nuovo la prima volta che la rifai.

**Rifare un indice non perde quello vecchio.** L'indice nuovo si costruisce in una collection provvisoria (lo stesso nome più `.tmp`), che prende il posto della vecchia solo quando è completa. Se l'indicizzazione si interrompe o dà errore, l'indice di prima resta com'era e si continua a interrogare. **Dalla 1.18.0 la provvisoria di una cartella o di un vault rimasta a metà non si butta più**: si riprende (più sotto). Quelle delle wiki si tolgono all'avvio successivo, come nella 1.17.0. Per il tempo del calcolo servono sul disco due indici di quella sorgente.

**I dati per file, in ogni chunk di cartelle e vault** (dalla 1.17.0): `rel_path` (il percorso relativo alla sorgente), `file_size`, `file_mtime_ns` (la data di modifica, in nanosecondi) e `file_hash` (un'impronta del contenuto, BLAKE2b a 128 bit). `source` resta il percorso assoluto, per le citazioni. Servono all'aggiornamento dei soli file cambiati: **un indice fatto con la 1.17.0 si aggiorna così com'è, senza rifarlo**. Dalla 1.18.0 c'è in più `file_chunks`, il numero dei chunk del file: serve a riconoscere un file scritto a metà. L'impronta costa pochissimo: ho misurato sul mio portatile, il 06/12/2026, 0,1 secondi per i 2.929 file (38 MB) di un vault grande.

**Solo i file cambiati (dalla 1.18.0; `rag/incremental.py`, `KnowledgeBaseManager.update_index`).** «Aggiorna» legge dall'indice l'elenco dei file (i dati di tutti i chunk, a pagine da 5.000: mai i testi né i vettori) e lo confronta con la cartella, senza aprire i file rimasti uguali:

| Il file | Come si riconosce | Che cosa si fa |
|---|---|---|
| uguale | stessa dimensione e stessa data di modifica | niente |
| nuovo | nell'indice non c'è | si taglia in chunk e si aggiunge |
| cambiato | dimensione o data diverse, e impronta diversa | si tolgono tutti i suoi chunk, per `rel_path`, e si rimettono |
| toccato senza cambiare | data diversa, stessa impronta | si aggiorna la data nei suoi chunk: nessun embedding |
| sparito | nell'indice c'è, nella cartella no (o è diventato vuoto, o è finito in una cartella esclusa); dalla 1.19.0 anche: è ancora al suo posto ma ora sta in una cartella esclusa o è nascosto | si tolgono i suoi chunk |
| rimasto a metà | ha meno chunk di quanti ne dichiara `file_chunks` (una scrittura interrotta) | si scrivono i chunk che mancano; se nel frattempo è cambiato si rifà |

Un file rinominato o spostato dentro la cartella è un file sparito più uno nuovo; se il contenuto è identico (stessa impronta) i vettori si riusano e non si ricalcola niente. Alla fine documenti, chunk, chunk oltre il limite e data dell'indice si ricalcolano; i secondi a chunk, che servono alla stima, si misurano solo sui chunk ricalcolati, e solo se sono almeno 20. Quanto costa leggere l'elenco dei file: ho misurato sul mio portatile, il 06/12/2026, **3,3 secondi per un indice finto da 50.000 chunk di 2.929 file**; per questo non c'è un elenco dei file tenuto a parte, che andrebbe mantenuto allineato ai chunk.

**Gli ID dei chunk.** Dalla 1.18.0, per cartelle e vault, l'ID viene dal percorso relativo alla sorgente e dal numero del chunk; fino alla 1.17.0 veniva dal percorso assoluto, dal numero e dai primi 50 caratteri del testo. In un indice fatto con la 1.17.0 e poi aggiornato i due tipi convivono: i file non toccati tengono gli ID vecchi, quelli riscritti hanno i nuovi. Non nascono doppioni né orfani perché i chunk di un file si tolgono sempre per `rel_path`, mai per ID.

**I file nascosti e le cartelle escluse (dalla 1.19.0).** L'elenco dei file da indicizzare si fa in un posto solo (`rag/vault.py`, `list_files`), che usano il conteggio del pannello, la stima del tempo, l'indicizzazione e «Aggiorna». Un file non entra se il suo nome, o il nome di una cartella del suo percorso **dentro la sorgente**, comincia con il punto (`.claude/`, `.obsidian/`, `progetti/.bozze/`, `.nascosto.md`): è una regola fissa, non una voce dell'elenco delle esclusioni, e non si può spegnere. Conta il percorso relativo: una sorgente che sta a sua volta dentro una cartella nascosta (`~/.config/appunti`) si indicizza lo stesso. Poi si tolgono le cartelle dell'elenco «Cartelle escluse». **Cambiare le esclusioni non fa rifare l'indice**: al prossimo «Aggiorna» i file usciti sono «tolti», quelli entrati sono «nuovi», e gli altri restano come sono, senza ricalcolo.

**I PDF senza testo e quelli non letti (dalla 1.19.1).** Un PDF entra nell'indice solo se `pypdf` ne estrae del testo. `LocalFolderAdapter` (`rag/adapters/local_folder.py`, `_read_pdf`) distingue due casi in cui non entra: **senza testo**, cioè il PDF si apre e ha pagine ma il testo estratto è vuoto o di soli spazi (una scansione: ogni pagina è un'immagine), e **non letto**, cioè `pypdf` dà errore (un file rovinato, uno protetto) o non trova pagine. L'app non fa il riconoscimento del testo (OCR). Il confronto fra cartella e indice (`rag/incremental.py`, `make_plan`) raccoglie i due elenchi, e il numero e i nomi si registrano con i dati dell'indice (`pdf_no_text`, `pdf_unreadable` e i due elenchi dei nomi: il numero è quello vero, dei nomi si tengono i primi 100). Un PDF senza testo non è mai nell'indice, quindi ogni «Aggiorna» lo riapre: l'elenco è sempre quello di adesso, e se i PDF spariscono o vengono rifatti con il testo il dato sparisce. Ho misurato sul mio portatile (08/12/2026) quanto costa: con 50 scansioni da una pagina (A4 a 200 dpi, 273 KB l'una) un «Aggiorna» senza niente di cambiato prende 0,12 secondi contro 0,05 senza le scansioni, cioè poco più di un millesimo di secondo a scansione. Vale solo per i PDF: un file di testo vuoto resta fuori senza avviso, come prima.

**Quando l'aggiornamento a pezzi non vale.** Se la dimensione dei chunk, la sovrapposizione, il modello degli embedding, le estensioni o la ricorsione non sono più quelli registrati con l'indice, «Aggiorna» non parte: dice che cosa è cambiato e propone «Rifai». (Fino alla 1.18.1 valeva anche per le cartelle escluse; dalla 1.19.0 no.) Lo stesso per un indice **senza i dati per file** (adottato dalla 1.16.3 o più vecchio): va rifatto una volta. Per «Aggiorna» valgono i parametri registrati con l'indice, non i cursori del pannello.

**La cartella che non si vede.** Se la cartella non c'è (disco non collegato, vault spostato) «Aggiorna» non toglie niente. Se più della metà dei file dell'indice risulta sparita, prima chiede conferma.

**La ripresa (dalla 1.18.0).** Cartelle e vault si scrivono a gruppi di file (circa 320 chunk per gruppo, con i chunk ordinati per lunghezza dentro il gruppo, a blocchi da 32), e dopo ogni blocco la collection provvisoria registra a che punto è (`index_building`, `index_files_done`, `index_files_total`). Se l'app viene chiusa, se c'è un errore, o se si preme un altro pulsante mentre lavora, la provvisoria resta e il pannello propone «▶️ Riprendi» e «🗑️ Butta via» (Cap. 14.4). «Riprendi» fa lo stesso confronto di «Aggiorna», ma sulla provvisoria: scrive i chunk che mancano, rifà i file cambiati nel frattempo, toglie quelli spariti, e solo alla fine mette la provvisoria al posto dell'indice. Usa i parametri di quando era cominciata; se quelli o il modello degli embedding non valgono più, non riprende e lo dice. Un «Aggiorna» interrotto, invece, ha scritto nell'indice vivo: l'indice resta interrogabile, è segnato «in aggiornamento», e si finisce premendo di nuovo «Aggiorna».

## 9.2 Chunking

- Unità: **caratteri** (non token). Default: **chunk 1200, overlap 200** (regolabili da UI: 400–1600 a passi di 100 / 0–400 a passi di 50). Fino alla 1.16.2: 1000/200, cursori 200–3000 e 0–500.
- **Perché 1200 e perché il cursore si ferma a 1600.** L'embedder `multilingual-e5-small` legge al massimo **512 token** per chunk, circa 1.500–1.800 caratteri in italiano: quello che viene dopo non entra nel vettore, quindi nemmeno nella ricerca (il testo intero del chunk resta nell'indice e arriva al modello quando il chunk viene trovato). Ho misurato con il tokenizer del modello su due vault, sul mio portatile, il 06/12/2026 (un vault di 80 note e 3.000 chunk a caso di uno da 2.900 note): a 800, 1000 e 1200 caratteri nessun chunk supera il limite; a 1500 il 4–5%; a 2000 il 33–39%; a 3000 il 51–79%. Dopo ogni indicizzazione l'Interface conta i chunk oltre il limite (lo legge dal modello) e lo dice nelle statistiche (Cap. 14.4).
- Un valore salvato fuori dall'intervallo nuovo (una conversazione o un indice fatti con 2000) non dà errore: il cursore si ferma al limite, e le statistiche sotto il menu dicono con che cosa è fatto l'indice (Cap. 14.4).
- Split gerarchico sui separatori in ordine di priorità: intestazioni Markdown (`\n## `, `\n### `), sezioni (`\n\n\n`), paragrafi (`\n\n`), righe, frasi (`. `, `! `, `? `, `; `), virgole, spazi. I chunk non vengono mai tagliati prima di 1/3 della dimensione target.
- ⚠️ Gli slider permettono un overlap uguale alla dimensione del chunk (chunk 400, overlap 400): in quel caso i chunk diventano moltissimi e quasi identici. Tieni l'overlap ben sotto la dimensione del chunk.
- La **KB Chat** ha un suo chunker fisso (1000/200, separatori: turni della conversazione, paragrafi, righe, frasi, spazi), non regolabile dalla UI.

## 9.3 Embedding

- Modello di default: **`intfloat/multilingual-e5-small`** (384 dimensioni, multilingua, ~118 MB, CPU-friendly), via `sentence-transformers`, vettori normalizzati, con prefissi e5 (`passage:` per i documenti, `query:` per le query). Le collection usano la distanza di default di ChromaDB (L2): con vettori normalizzati l'ordine dei risultati è lo stesso del coseno.
- Override con `DEEPAIUG_EMBEDDING_MODEL`; alternative note: `intfloat/multilingual-e5-base` (768 dim), `intfloat/multilingual-e5-large` (1024 dim), `paraphrase-multilingual-MiniLM-L12-v2` (384 dim).
- **Se il modello non si carica** (dalla 1.16.1: `sentence-transformers` mancante, rete, cache rotta, memoria…) **le KB non si usano e non si toccano**: niente passaggio automatico a un altro embedding. Nell'area principale, con la KB o la KB Chat accese, compare «🧮 Il modello degli embedding `…` non si carica (…). Knowledge Base e KB Chat non si usano e non si toccano: la chat prosegue senza. Si riprova da sola fra un minuto, oppure riavvia l'app.»; l'indicizzazione e «🔄 Aggiorna KB Chat» rispondono con lo stesso messaggio e non fanno niente. Eliminare una conversazione toglie comunque i suoi pezzi dalla KB Chat (non serve il modello). Fino alla 1.16.0 si passava all'embedding di default di ChromaDB (`all-MiniLM-L6-v2`), con il tag `chromadb_default`.
- **Se cambi il modello degli embedding**: ogni collection (KB documentale e KB Chat) memorizza il tag del modello con cui è fatta. **Dalla 1.17.0 gli indici della KB documentale non vengono più azzerati**: un indice fatto con un altro modello (o senza tag, caso pre-1.15.0) resta sul disco, nel menu ha «· da rifare», un avviso dice con quale modello è stato fatto, e finché non lo rifai non si interroga (i suoi vettori sono di un altro modello). Vale per ogni indice. Fino alla 1.16.3 la collection veniva svuotata all'avvio, senza dirlo. La **KB Chat** si comporta come prima: se il tag non coincide viene svuotata e si ricostruisce con «🔄 Aggiorna KB Chat». Dalla 1.16.1 il tag è sempre quello del modello **configurato** (`DEEPAIUG_EMBEDDING_MODEL`), non cambia più per un errore di caricamento.
- **Rete** (dalla 1.16.0): il modello si scarica da `huggingface.co` solo al primo uso, con una riga nel terminale («🌐 … primo uso, lo scarico da huggingface.co»); se è già nella cache sul disco si carica senza nessuna richiesta di rete. Con la cache incompleta lo riscarica, e lo dice.
- Gli embedding **non usano Ollama**: girano nel processo Streamlit, di solito in CPU (CPU al 100% durante l'indicizzazione è normale); la GPU solo se torch la supporta (vedi §2.4).

## 9.4 Vector store e retrieval

- **ChromaDB persistente** su disco (vedi Cap. 8); fallback in memoria con ricerca keyword se ChromaDB non è installato.
- Indicizzazione a blocchi da **32** chunk (dalla 1.16.3; prima 500): gli embedding di un blocco si calcolano e si scrivono in ChromaDB, e la barra avanza. I chunk si ordinano dal più lungo al più corto, così in un blocco stanno chunk di lunghezza simile e il blocco piccolo non costa di più: ho misurato su un vault di 80 note (392 chunk a 1200/200), tre giri a macchina fredda sul mio portatile (i7, CPU), il 06/12/2026: 37,2 · 37,7 · 37,3 s con i blocchi da 32, contro 37,3 · 37,5 · 37,1 s con il blocco unico. Circa 0,1 secondi a chunk a 1200 caratteri, 0,13–0,15 a 2000; a macchina calda di più.
- Se la scrittura si interrompe a metà, l'indicizzazione restituisce errore e **l'indice di prima resta com'era** (dalla 1.17.0; Cap. 9.1). Dalla 1.18.0, per cartelle e vault, quello che era già scritto non si butta: si riprende. Per le wiki la provvisoria si butta, come prima.
- **Due schede del browser** (dalla 1.18.0): una scheda non propone «Riprendi» né «Butta via» per un'indicizzazione che un'altra scheda sta facendo, e due schede non scrivono insieme nello stesso indice. Vale dentro la stessa app: due copie dell'app avviate sulla stessa cartella non si coordinano.
- **Due schede del browser** (dalla 1.17.0): se una rifà o cancella l'indice che l'altra ha in uso, l'altra rilegge l'elenco e lo dice («ℹ️ L'indice in uso è stato rifatto da un'altra scheda: ora uso quello nuovo.»), invece di un errore di ChromaDB.
- **Lo spazio su disco dopo una cancellazione** (dalla 1.18.1). ChromaDB toglie l'indice dal database ma lascia sul disco la cartella UUID dei suoi dati: ora la cancella l'app, subito dopo aver tolto l'indice (`SimpleVectorStore._remove_folders`); in «Rifai» solo quando l'indice nuovo è al suo posto. Si cancella soltanto una cartella che sta direttamente in `knowledge_base/vectorstore/`, ha per nome un UUID, non è un collegamento e non è il segmento di nessuna collection presente in `chroma.sqlite3` (tabella `segments`, letta in sola lettura); se il database non si legge non si cancella niente, e se la cancellazione non riesce l'app va avanti e lo scrive nel terminale. Le cartelle lasciate dalle versioni fino alla 1.18.0 non si toccano da sole: le toglie «🧹 Libera spazio» (Cap. 14.4). Restano due cose: `chroma.sqlite3` non rimpicciolisce, e ChromaDB 1.4.1 tiene aperti i 4 file dell'indice tolto finché l'app non si chiude (non ha un modo per chiudere un indice solo), quindi su Linux e macOS lo spazio dell'indice appena tolto torna davvero alla chiusura dell'app, e su Windows la sua cartella può restare fino a un «Libera spazio» dopo il riavvio (Cap. 14.5). **Dalla 1.19.0 la stessa regola vale per la KB Chat** (`knowledge_base/chat_kb_vectorstore/`): la sua collection si rifà quando cambia il modello degli embedding, e fino alla 1.18.1 ogni volta restava sul disco la cartella di quella vecchia. Il codice che decide che cosa si può cancellare è uno solo per tutti e due i vector store (`rag/chroma_folders.py`).
- Retrieval: **top-k = 5** di default (regolabile 1–15 da UI, dalla 1.16.3; prima 1–10; slider visibile solo con la KB documentale attiva e indicizzata). **Non esistono soglie di similarità né reranker**: vengono restituiti sempre i k risultati più vicini.
- KB Chat: stesso top-k, retrieval con **boost per rilevanza** (distanza divisa per 1.0/1.15/1.30 per rilevanza bassa/media/alta). Senza filtro si prendono i k risultati più vicini e il boost li **riordina** soltanto; con il **filtro per tipo** si prendono 3×k risultati e si filtrano dopo, quindi possono uscirne meno di k (anche nessuno).

## 9.5 Client LLM e scoperta modelli

- Client costruiti con la libreria `datapizza` (`ClientFactory`): provider nativi per OpenAI/Anthropic/Google, `OpenAILikeClient` per Ollama locale, host remoti ed endpoint custom.
- Modelli locali: rilevati con `ollama list` (subprocess, timeout 5 s). Modelli remoti: endpoint HTTP `/api/tags` del server Ollama (timeout 10 s). In caso di errore la lista risulta semplicemente vuota.

## 9.6 Sincronizzazione wiki

- Adapter MediaWiki (`mwclient`) e DokuWiki; pausa di **0,5 s** tra le richieste (`request_delay`), timeout 30 s, batch da 50, strip del markup wiki.
- **User-agent**: solo l'adapter MediaWiki ne imposta uno (`DeepAiUGBot/<versione>`); per le sorgenti di `wiki_sources.yaml` vale quello di `global_settings.user_agent`, che nel file fornito è ancora `DatapizzaBot/1.4.1 (...)`. L'adapter DokuWiki non ne imposta.
- A fine sync viene scritto un file di statistiche in `wiki_cache/` (`sync_<id>.json` per MediaWiki, `sync_doku_<id>.json` per DokuWiki): non è una cache dei contenuti.

---

# Capitolo 10 — Sicurezza e raccomandazioni operative

Sintesi dell'audit statico `SECURITY_AUDIT.md` (v1.15.1, 2026-07-07): **nessun RCE** (assenti `pickle`/`eval`/`exec`/`os.system`; YAML sempre con `safe_load`; unico subprocess `ollama list` senza shell; upload mai scritti su disco; export senza zip-slip; nessuna chiave hardcoded). Rilevati 0 Critical, 4 High, 4 Medium, 4 Low. **La v1.15.2 corregge i finding H1–H3 e M1–M4** (blocco endpoint metadati cloud, blocco cloud esteso a KB Chat, banner basati sulla destinazione reale, renderer della chat senza HTML grezzo, chiavi API a permessi 0600, migrazione a `pypdf`, dipendenze pinnate); **H4** (lettura di cartelle indicate dall'utente) è un rischio accettato, vedi il punto 5 (`SECURITY_AUDIT_RESOLUTION.md`).

## 10.1 Modello di minaccia

L'app è pensata per **uso mono-utente locale**. Non ha login: "utente" è chiunque raggiunga la porta Streamlit. In LAN condivisa o esposta a Internet i rischi aumentano sensibilmente.

## 10.2 Raccomandazioni pratiche

1. **Non esporre la porta 8501** fuori dall'host o dalla LAN fidata; per accessi multipli usare un reverse proxy con autenticazione (es. nginx + basic auth/SSO) e binding su `127.0.0.1`.
2. **Chiavi API**: `chmod 600 secrets/*.txt`; preferire `.env`/variabili d'ambiente; `show_saved_keys: false`.
3. **Blocco privacy** (findings H2/H3, corretti in v1.15.2): il blocco verso il cloud copre ora sia la Knowledge Base documentale sia il toggle "Usa KB Chat"; i banner di connessione riflettono la destinazione reale dell'URL (classificatore, Cap. 20.0) e avvisano se un host "Remote"/"Local" risolve a un indirizzo esterno. **Dalla 1.16.0** con KB o KB Chat attiva ogni destinazione «fuori casa» è bloccata, compresi un Remote host su IP pubblico e un URL non risolvibile (Cap. 21.4); senza KB l'host esterno resta usabile, con il banner giallo. Al contrario, un cloud «Custom» su localhost o LAN conta come «in casa». Istruire comunque gli utenti a non puntare host "remote" verso endpoint Internet.
4. **SSRF (H1, mitigato in v1.15.2)**: gli URL (server remoti, wiki, base_url) sono classificati e gli endpoint metadati cloud (`169.254.0.0/16`) sono bloccati; gli altri indirizzi interni restano raggiungibili per design (Ollama locale/LAN). Su host esposti a terzi limitare comunque la rete in uscita.
5. **Percorsi cartelle RAG (H4)**: l'utente può indicizzare qualunque cartella leggibile dal processo; in contesti multi-utente eseguire l'app con un utente di sistema dedicato con permessi minimi.
6. **Dipendenze (M4, corretto in v1.15.2)**: `PyPDF2` (deprecato) è stato sostituito da `pypdf` e le dipendenze sono pinnate (`==`) in `requirements.txt`; mantenere scansioni periodiche (`pip-audit`).
7. Dopo gli aggiornamenti, verificare l'installazione con `installer/check_deepaiug.sh`.

---

# PARTE II — MANUALE UTENTE

# Capitolo 11 — Primi passi: l'interfaccia

## 11.1 Cosa vedi all'avvio

All'apertura del browser (di norma `http://localhost:8501`) trovi:

- **Tema "Matrix"**: sfondo verde scurissimo, testo verde-teal, titoli con effetto glitch e, se abilitata, la "pioggia" di caratteri in sottofondo (personalizzabile o disattivabile dal sistemista via `branding.yaml`).
- **Titolo dinamico** che indica il backend attivo: `🧠 DeepAiUG Chat → Ollama 1.19.0` (locale), `→ Remote` o `→ {provider}` (cloud). Dalla 1.16.0, se il testo va «fuori casa» il titolo aggiunge « ☁️»: `→ OpenAI ☁️`, `→ Remote esterno ☁️` per un Remote host su Internet, `→ Ollama ☁️` per un Base URL locale che punta fuori.
- **Banner novità** («✨ **Novità 1.19.0**: …») con le note della versione; con la Knowledge Base attiva al suo posto c'è il banner della KB (Cap. 14.1).
- **Indicatore di connessione** — dalla v1.15.2 per Local/Remote riflette la **destinazione reale** dell'URL (Cap. 20.0), non l'etichetta della modalità:
  - `🔒 Rete fidata - i dati restano nella tua rete ({host})` (verde: loopback, LAN, Tailscale)
  - `⚠️ Host esterno - i dati escono dalla tua rete verso {host}` (giallo: IP pubblico)
  - `🔒 Connessione bloccata - endpoint metadati cloud` (rosso: 169.254.x, connessione rifiutata)
  - `ℹ️ URL non valido o non risolvibile - verifica l'indirizzo` (informativo)
  - `☁️ Cloud - Dati esterni (KB e Upload disabilitati)` (giallo, per i provider cloud fuori casa)
  - `🔒 Rete fidata - endpoint «Custom» nella tua rete ({host})` (verde, per un provider «Custom» su loopback o LAN)
- **Quattro contatori**: `📝 Messaggi` (totale), `👤 Domande` (tuoi messaggi), `🪙 Token` (stima del solo testo dei messaggi, ~4 caratteri per token: esclusi allegati, contesto KB e system prompt), `🆔 ID` (ultimi 8 caratteri dell'identificativo della conversazione, es. `8_143022`).
- L'**area conversazione** (vuota: "👋 Inizia una conversazione!") e in fondo la sezione **✍️ Messaggio** con allegati e campo di invio.
- A sinistra la **sidebar**, in quest'ordine: expander ⚙️ Configurazione (chiuso), expander 📚 Knowledge Base (Wiki / Vault) (aperto), 💬 Conversazione, 📚 Includi nella Knowledge Base, 🔄 Aggiorna KB Chat, 📚 Gestione Knowledge Base, 🧭 Annona (solo con l'ambiente ibrido), 📚 Usa KB Chat, 📊 Mappa sessione, 🧠 Modalità Socratica con 📋 Esplorazioni socratiche, 📤 Export e 🗂️ Batch Export.

Il bordo superiore della pagina è **verde** quando il testo resta «in casa» e **rosso** quando va «fuori casa» (cloud, ma anche un Remote host su Internet): un colpo d'occhio sulla privacy. Un provider «Custom» su loopback o LAN ha il bordo verde.

## 11.2 Il flusso di base

1. Scegli (o lascia) il backend nella sidebar → ⚙️ Configurazione (default: Ollama locale).
2. Scrivi nel campo "Scrivi il tuo messaggio..." e premi **🚀 Invia**.
3. La risposta appare **in streaming**: prima tre pallini animati ("sta scrivendo"), poi il testo che cresce con un cursore `▌`, con scorrimento automatico della pagina. Dalla 1.21.0, con **Local (Ollama)** e **Remote host**, se dopo una decina di secondi la risposta non è ancora cominciata, accanto ai pallini compare la riga «Il server potrebbe stare caricando il modello: la prima risposta può chiedere anche un minuto.» Sparisce con i pallini, al primo testo (Cap. 12.2).
4. Sotto ogni risposta trovi i **bottoni socratici** (Capitolo 16), salvo modalità "Veloce"; senza modello selezionato sono disattivati.
5. Con **Auto-save** attivo (default) la conversazione si salva da sola a ogni messaggio.

Ogni messaggio appare in una "bolla": la tua con avatar 👤 e sfondo blu, quella dell'AI con avatar 🤖, il nome del modello e l'orario. Le risposte supportano Markdown completo (tabelle, blocchi di codice).

---

# Capitolo 12 — Connessione e scelta del modello

Sidebar → expander **⚙️ Configurazione** → selettore **"Tipo connessione"** con tre opzioni.

## 12.1 Local (Ollama) — `### 🖥️ Locale`

Modalità predefinita, massima privacy: tutto resta sul tuo computer.

- **Base URL**: default `http://localhost:11434/v1`.
- **🔄 Aggiorna**: rileva i modelli installati in Ollama (accanto compare il conteggio). **Dalla 1.22.0 l'elenco si chiede via HTTP al Base URL** (`/api/tags`), come per un Remote host: nello stesso ordine di `ollama list`, e con quello che Ollama dice di ogni modello (per esempio se legge le immagini: Cap. 13.1). Se la richiesta non riesce l'app ripiega su `ollama list`, come prima. L'elenco si chiede anche da solo, **una volta**, all'apertura della pagina; poi solo con il pulsante. ℹ️ Fino alla 1.21.0 all'apertura il menu non compariva: restava il campo di testo con `llama3.2` finché non premevi «🔄 Aggiorna».
- **Modello**: selezione dall'elenco; se non viene trovato nulla puoi digitare il nome (default proposto `llama3.2`). All'apertura, finché non scegli tu, il menu parte dal **primo modello che risponde alle domande**: Ollama dice per ogni modello che cosa sa fare, e l'app salta i modelli di embedding che stanno in cima all'elenco (restano nel menu, al loro posto). Lo stesso vale per un Ollama in Remote host. Una scelta tua non viene mai cambiata. Se Ollama non lo dice (una versione vecchia, o l'elenco preso da `ollama list`) il menu parte dal primo dell'elenco.
- **🖼️ legge le immagini** e il riquadro **💾 In memoria sul server**, sotto il menu: Cap. 12.5.

## 12.2 Remote host — `### 🌐 Remote`

Per usare un server di modelli nella tua rete locale (es. una macchina con GPU): Ollama oppure, dalla 1.20.0, un server compatibile con OpenAI come `llama-server` di llama.cpp.

- A seconda della configurazione del sistemista: server fisso (un riquadro con nome e descrizione, nessuna scelta), elenco di server (**"Server"**), oppure elenco più inserimento manuale (**"✏️ Inserisci manualmente..."** → campo **Host**, es. `http://192.168.1.100:11434/v1`). Senza `remote_servers.yaml` compare direttamente il campo **Host**. Il menu **Server** parte dalla voce indicata come `default_server` nel file, e sotto il menu compare la descrizione della voce scelta: dice che cosa c'è dietro (Ollama, oppure un `llama-server`) e su che macchina. Le voci si scrivono in `remote_servers.yaml` (Cap. 6.3).
- **API Key (opzionale)** se il server la richiede.
- **🔄 Aggiorna modelli** interroga il server e popola l'elenco **Modello**. Se l'elenco è vuoto, o il bottone è disattivato dal sistemista, **Modello** è un campo di testo, che parte vuoto con il suggerimento «scrivi qui il nome» (dalla 1.20.0; prima proponeva `llama3.2`). Senza un modello la domanda non parte: resta nella casella, e la pagina dice «❌ Scegli un modello: premi «🔄 Aggiorna modelli» o scrivi il nome.»
- **Il menu dei modelli segue il server scelto (dalla 1.20.0).** Ogni server ha il suo elenco. Scegliendo un server che in questa sessione non hai ancora interrogato, il menu **Modello** non c'è e una riga lo ricorda: «👆 Premi «🔄 Aggiorna modelli» per vedere i modelli di questo server.» L'app non chiede l'elenco da sola: se il server è spento, la pagina resterebbe ferma ad aspettarlo. Tornando a un server già interrogato ritrovi il suo elenco e il modello che avevi scelto lì, senza premere di nuovo; lo stesso vale per un nome scritto a mano e per la riga gialla di un elenco non arrivato. Il modello scelto per un server non resta mai quello di un altro. Tutto questo vale finché la pagina è aperta: ricaricandola si riparte da capo. Fino alla 1.19.1 l'elenco restava quello del server di prima finché non si premeva il bottone.
- **Che server è, lo capisce l'app (dalla 1.20.0).** Il bottone chiede l'elenco a `/api/tags`, che è l'elenco di Ollama; se il server non è Ollama lo chiede a `/v1/models`, che è l'elenco di un server compatibile con OpenAI. Con Ollama è una richiesta sola, come prima. Con `llama-server` di llama.cpp l'indirizzo è di solito `http://<host>:8080/v1`, e i nomi nel menu sono quelli di Hugging Face, con «/» e «:» (es. `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M`): si scelgono dal menu, senza scriverli. Se in **API Key (opzionale)** c'è una chiave, parte anche con la richiesta dell'elenco.
- **Se l'elenco non arriva**, sotto il bottone una riga dice perché, e **Modello** resta un campo da scrivere a mano: «Elenco dei modelli non disponibile: 192.168.1.21:8080 non risponde (server spento o indirizzo sbagliato). Scrivi il nome del modello a mano.»; «… non ha risposto entro 10 secondi»; «… ha rifiutato la chiave (401)»; «… chiede una chiave (401): scrivila in «API Key»»; «… ha risposto 404 a /api/tags e 404 a /v1/models: non è Ollama né un server compatibile con OpenAI, o l'indirizzo è sbagliato». La riga resta finché non cambi server o non premi di nuovo.
- ⏳ **Il primo caricamento, e la riga che lo dice (dalla 1.21.0).** Un `llama-server` che serve più modelli carica il modello alla prima domanda e lo scarica dopo un po' che è fermo; lo stesso fa Ollama, in casa o su un'altra macchina. La prima risposta arriva dopo il caricamento. Intanto la chat mostra i tre pallini e, se dopo una decina di secondi la risposta non è cominciata, accanto ai pallini compare la riga «Il server potrebbe stare caricando il modello: la prima risposta può chiedere anche un minuto.» Sparisce al primo testo. Con una risposta che comincia prima dei dieci secondi non si vede niente di nuovo, e con il cloud la riga non c'è: lì un'attesa lunga non è un caricamento. La riga non sa che cosa sta facendo il server: compare anche quando l'attesa ha un altro motivo, per esempio un modello che ragiona a lungo o un server occupato da un'altra richiesta. Sulla mia workstation (Quadro P6000 da 24 GB, 09/12/2026, una prova per modello) la prima risposta è arrivata dopo 8–25 secondi, e sull'altra macchina, con Ollama e un modello da 26 miliardi di parametri, dopo 47; con un disco lento o un modello grande può passare più di un minuto. La domanda non va persa: il tempo massimo d'attesa non è cambiato. Con il gateway di Annona (Cap. 21) la risposta non arriva in streaming e i pallini non ci sono: lì la riga non compare.
- 💾 **Che cosa c'è in memoria sul server (dalla 1.22.0).** «🔄 Aggiorna modelli» chiede al server anche quali modelli ha in memoria, e sotto il menu **Modello** un riquadro lo mostra, con un pulsante per scaricarli: Cap. 12.5.
- ⚠️ Dalla 1.16.0 un Remote host che risolve a un **IP pubblico** si comporta come il cloud (Cap. 21.4).
- 🧠 Con un modello che **ragiona prima di rispondere** (Qwen 3.6, Gemma 4, gpt-oss…) la risposta può tardare decine di secondi: dalla 1.16.2 l'interruttore «🧠 Ragionamento del modello» nei Parametri (Cap. 12.4) lo spegne. Vale per il Remote host come per Ollama locale.

## 12.3 Cloud provider — `### ☁️ Cloud`

Per usare OpenAI, Anthropic (Claude), Google Gemini o un endpoint custom.

> ⚠️ Anthropic e Google funzionano solo se il sistemista ha installato i loro client nel venv (Capitolo 2.3); altrimenti la domanda resta in chat segnata «⚠️ **Non inviata** — ImportError: …».

- **Provider**: elenco configurato dal sistemista, con icona («🟢 OpenAI», «🟣 Anthropic (Claude)», «🔵 Google Gemini», «⚙️ Custom»), o i quattro predefiniti se `cloud_models.yaml` manca. «Custom» non ha un campo Base URL: funziona solo se il sistemista l'ha scritto nel file (Cap. 6.2).
- **API Key**: se non ne hai una salvata, scrivila nel campo «API Key» e premi **💾 Salva** (compare dopo che hai scritto; verrà ricordata). Se ne esiste una salvata vedrai "✅ Key salvata (nascosta per sicurezza)" e il bottone **🔄 Usa altra key**, che apre il campo «Nuova API Key» con **💾 Salva** / **❌ Annulla**. Se il sistemista rende visibili le chiavi, vedrai «✅ Key salvata (visibile)», il campo «API Key» e **💾 Salva modifiche**. Conta come «salvata» anche una chiave presa dall'ambiente (Cap. 7).
- **Modello**: dall'elenco del provider; se abilitato, l'opzione **✏️ Altro...** apre il campo «Nome modello» per un modello non in lista.

⚠️ Fuori casa **l'upload di file e la Knowledge Base sono disabilitati** per proteggere i tuoi dati (Capitolo 20). Se la Knowledge Base o la KB Chat sono attive, il passaggio viene proprio **bloccato**: «🔒 **Cloud provider bloccato**: Knowledge Base o KB Chat attiva. I tuoi dati locali rimangono privati!», con l'indicazione «Disattiva Knowledge Base e KB Chat, oppure usa una destinazione in casa (Ollama locale, LAN, Tailscale)», e la connessione torna su "Local (Ollama)".

## 12.4 Parametri del modello — expander `⚙️ Parametri`

| Parametro | Range | Default | Significato |
|---|---|---|---|
| System Prompt | testo libero | "Sei un assistente utile. Rispondi in modo chiaro e preciso." | Istruzioni permanenti date al modello. Con rizzo-pii attivo, verso fuori casa gli si aggiunge (senza che compaia nel campo) una riga che chiede al modello di usare i segnaposto così come sono (Cap. 21.7) |
| Temperature | 0.0 – 2.0 (step 0.1) | 0.7 | Creatività: bassa = risposte prevedibili, alta = più varie |
| Max messaggi | 10 – 100 (step 10) | 50 | Quanti messaggi recenti restano nel contesto. Vale solo **senza** contesto KB: quando la Knowledge Base o la KB Chat trovano risultati, la domanda viene inviata con il solo contesto dei documenti, senza la cronologia |
| 🧠 Ragionamento del modello | Spento, Basso, Medio, Alto | Spento | Se il modello ragiona prima di rispondere (dalla 1.16.2). Solo per Local (Ollama) e Remote host |

Non ci sono altri parametri (per esempio niente «max token»). I bottoni socratici e la Mappa Sessione non usano il tuo System Prompt ma un prompt fisso.

### 🧠 Ragionamento del modello (dalla 1.16.2)

Alcuni modelli **ragionano prima di rispondere**: scrivono fra sé i passaggi e poi danno la risposta. Sbagliano meno sui calcoli, ma sono più lenti. L'interruttore lo decide; il testo d'aiuto (?) dice:

> «Spento: risposte veloci, adatto a domande sui documenti. Acceso: il modello ragiona prima di rispondere, è più lento ma sbaglia meno sui calcoli. Molti modelli (Qwen, Gemma) distinguono solo acceso e spento; i livelli contano per i modelli che li supportano, come gpt-oss.»

- **Spento** (predefinito), **Basso**, **Medio**, **Alto**. L'app aggiunge alla richiesta `reasoning_effort` = `none`, `low`, `medium`, `high`, in **tutte** le chiamate al modello: la chat, i bottoni socratici, il nudge e la Mappa Sessione, anche con rizzo-pii acceso.
- Vale solo per **Local (Ollama)** e **Remote host**. Con **Cloud provider** (anche «Custom») l'interruttore non si mostra e al fornitore non si manda niente in più; al suo posto la riga «🧠 Ragionamento del modello: vale solo per Local (Ollama) e Remote host. Ai fornitori cloud non si manda niente in più.»
- La scelta resta finché la sessione è aperta, anche se passi al cloud e torni. Ricaricando la pagina torna Spento.
- Su un modello che non ragiona (per esempio `llama3.2`) «Spento» non cambia niente e non dà errori.
- Se con il ragionamento acceso il modello non arriva a una risposta, la domanda resta in chat con «🧠 **Senza risposta**» (Cap. 13.2).

I modelli provati sull'Ollama della DGX (10 novembre 2026):

| Modello | Spento / acceso | Basso, Medio, Alto |
|---|---|---|
| `gpt-oss:120b` | sì | **sì**: più alto il livello, più lungo il ragionamento |
| `qwen3.6:35b-a3b` | sì | no: Basso, Medio e Alto valgono tutti «acceso» |
| Gemma 4 | sì | no: Basso, Medio e Alto valgono tutti «acceso» |
| `llama3.2` (non ragiona) | nessun effetto, nessun errore | — |

Un esempio: con `qwen3.6:35b-a3b` sulla DGX, la domanda «Un treno parte alle 9:40 e arriva alle 13:15. Quanto dura il viaggio?» ha avuto la stessa risposta giusta in circa 1 secondo con il ragionamento spento e in circa 6 con Alto. Su un calcolo più difficile Qwen acceso può ragionare fino al limite dei token senza rispondere.

**Con un `llama-server` (dalla 1.20.0).** L'interruttore arriva anche a un server compatibile con OpenAI: `reasoning_effort` è lo stesso campo. Provato il 9 dicembre 2026 con il `llama-server` di llama.cpp sulla mia workstation (Quadro P6000 da 24 GB): Qwen4 35B lo rispetta (spento non ragiona, acceso ragiona poco su una domanda facile); **Gemma 4 12B distingue solo acceso e spento**: su un conto in tre passaggi ha risposto in 4 secondi con «Spento», e con «Basso» come con «Alto» ha ragionato per circa 2.000 token, cioè da 25 a 38 secondi di pallini prima della risposta (una prova per livello). Il testo del ragionamento l'app non lo mostra: il server lo manda in un campo a parte (`reasoning_content`), e in chat arriva solo la risposta.

## 12.5 I modelli in memoria sul server, e come scaricarli (dalla 1.22.0)

Un server di modelli tiene in memoria il modello dopo la domanda: Ollama per qualche minuto, un `llama-server` finché non resta fermo abbastanza. Finché è lì occupa la scheda grafica, e la domanda dopo parte subito. Dalla 1.22.0, con **Local (Ollama)** e **Remote host**, sotto il menu **Modello** c'è il riquadro **💾 In memoria sul server**. Per i fornitori cloud il riquadro non c'è, e non parte nessuna richiesta.

**Lo stato si chiede con un pulsante, non da solo.** Parte con «🔄 Aggiorna modelli» (in Local: «🔄 Aggiorna») e con «🔄 Aggiorna stato», nel riquadro. L'app non lo chiede a ogni ridisegno della pagina, né a tempo: per questo in fondo al riquadro c'è l'ora, «Stato delle 13:27:03: non è in diretta.» Dopo una domanda il riquadro resta com'era finché non premi il pulsante. Prima del primo clic dice: «Premi «🔄 Aggiorna stato» per vedere che cosa c'è in memoria.»

Che cosa mostra:

| Il riquadro dice | Vuol dire |
|---|---|
| 🟢 `llama3.2:latest` · 6,0 GB sulla scheda · si scarica da solo alle 13:32 (fra 4 min) · **il modello scelto** | Ollama: il modello è in memoria, quanto occupa sulla scheda, quando Ollama lo scaricherà da solo. 🟢 è il modello scelto nel menu, ⚪ un altro |
| 🟢 `unsloth/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF:BF16` · **il modello scelto** | `llama-server` a più modelli: è in memoria. Quanta memoria occupa il `llama-server` non lo dice, e l'app non lo inventa |
| … · si sta caricando | `llama-server`: il modello è in caricamento |
| Nessun modello in memoria. | Il server ha risposto, e non ha modelli sulla scheda. Per un `llama-server`, un modello «a riposo» (`sleeping`) non occupa la scheda e non conta |
| Il server non lo dice. | Un server compatibile con OpenAI che nell'elenco non scrive lo stato dei modelli: non si sa, che è diverso da «nessuno» |
| ⚠️ Stato non disponibile: … | Il server è spento, non ha risposto in 5 secondi, ha rifiutato la chiave, o l'indirizzo è bloccato per sicurezza. Una riga, senza errori rossi |

Come lo legge: a Ollama chiede `/api/ps`; a un `llama-server` legge lo stato dall'elenco `/v1/models` (`loaded` e `loading` sono «in memoria»). Di quella risposta l'app tiene solo il nome e lo stato del modello: gli argomenti e il preset con cui il server lo avvia (dove ci sono i percorsi dei file sulla macchina) non vengono mostrati, né scritti nei log, né tenuti nella sessione. La chiave del campo «API Key (opzionale)» e il blocco di sicurezza sugli indirizzi valgono come per l'elenco.

**Scarica dalla memoria.** Accanto a ogni modello in memoria c'è il pulsante «Scarica dalla memoria». Non chiede conferma: il modello non viene cancellato, si ricarica da solo alla domanda dopo (con l'attesa del caricamento). Sotto, una riga avvisa: «Se qualcun altro lo sta usando, la sua risposta si interrompe.» Dopo lo sgancio l'app rilegge lo stato e dice com'è andata: «✅ `llama3.2:latest` scaricato dalla memoria.», oppure il perché in una riga («⚠️ `…` non scaricato: 192.168.1.21:8080 non risponde (server spento o indirizzo sbagliato).», «… chiede una chiave (401)…», «… non conosce il comando per scaricare un modello (404).»). L'app sa solo scaricare dalla memoria: non carica un modello in anticipo e non cancella nessun file. A Ollama manda la richiesta che Ollama prevede per questo (`keep_alive` a zero), al `llama-server` `/models/unload`.

**L'altra voce della stessa macchina.** Su una macchina possono girare due server che si dividono la stessa scheda (per esempio Ollama sulla porta 11434 e un `llama-server` sulla 8080: Cap. 6.3). Se in `remote_servers.yaml` c'è un'altra voce con lo stesso `host` e un'altra porta, quando chiedi lo stato l'app lo chiede anche a lei, e il riquadro lo dice: «⚠️ Sulla stessa macchina, «Ollama · P6000» ha in memoria `llama3.2:latest` (6,0 GB)», con lo stesso pulsante per scaricarlo da lì. Se non ha niente: «Sulla stessa macchina, «Ollama · P6000» non ha modelli in memoria.» Se è spenta: «Sulla stessa macchina, «Ollama · P6000» non risponde.» È un avviso: la domanda non viene bloccata, decidi tu. Nel file non serve nessun campo nuovo. Con **Local** e con un indirizzo scritto a mano questa parte non c'è. All'altra voce la chiave del campo «API Key (opzionale)» non viene mandata: è quella del server scelto.

**🖼️ legge le immagini.** Sotto il menu **Modello**, quando il server l'ha già detto, una riga piccola dice se il modello scelto legge le immagini, prima di allegarne una. Se non le legge, o se ancora non si sa, non c'è niente. Non c'è nemmeno per un modello di embedding che dichiara di leggere le immagini ma non risponde alle domande. Le voci del menu non cambiano (Cap. 13.1).

**Limiti.** Lo stato non è in diretta: è quello dell'ora scritta nel riquadro. Il `llama-server` non dice i GB. Lo sgancio interrompe la risposta di chi sta usando quel modello in quel momento, e il server non dice se qualcuno lo sta usando. Chi è nella tua rete di casa poteva già scaricare un modello chiedendolo al server: l'app non aggiunge un permesso, mette un pulsante. Su un server con una chiave, la voce sorella senza chiave risulta «non risponde».

---

# Capitolo 13 — La chat: messaggi e allegati

## 13.1 Allegare file — `📎 Allega file (opzionale)`

Sopra il campo messaggio puoi trascinare o selezionare **più file**:

| Tipo | Formati | Cosa succede |
|---|---|---|
| Documenti | PDF, TXT, MD, DOCX | Il testo viene estratto e aggiunto al tuo messaggio (solo a quello: vedi sotto) |
| Immagini | PNG, JPG, JPEG, GIF, WEBP | Richiedono un modello che accetta le immagini, "Vision" (vedi sotto) |

**Limiti**: il widget indica «Max 10MB per file», ma è solo un'indicazione: il limite effettivo è quello di Streamlit, **200 MB**. File grandi rallentano l'estrazione e allungano molto il messaggio; il testo estratto da un documento viene troncato a **50.000 caratteri** (con nota esplicita nel messaggio). Dai PDF viene estratto il testo pagina per pagina (`[Pagina N]`); dai DOCX paragrafi e tabelle; i PDF di sole immagini vengono segnalati come privi di testo estraibile.

Ogni file allegato appare in un'**anteprima** sotto l'intestazione «**📎 N file allegati:**», un expander per file «{icona} {nome} ({dimensione})»: thumbnail per le immagini, primi 500 caratteri per i documenti, con icona per tipo (📕 PDF, 📘 DOCX, 📄 TXT, 📝 MD, 🖼️ immagine). Sotto compare «📎 N file pronti per l'invio».

ℹ️ **Il testo di un documento arriva al modello solo nel messaggio in cui lo alleghi.** Nella cronologia si salva solo quello che hai scritto tu (più i nomi dei file): nei turni successivi il modello non vede più il documento, se non nella risposta che ha già dato.

**Modelli Vision: lo dice il server (dalla 1.21.0).** Se il modello scelto accetta le immagini l'app lo chiede al server, e non lo decide più dal nome:

- **un server compatibile con OpenAI** (`llama-server` di llama.cpp) lo scrive nell'elenco dei modelli, quello che arriva con «🔄 Aggiorna modelli»: per ogni modello dice che cosa accetta in ingresso, e se fra le voci c'è `image` le immagini partono. Non c'è nessuna richiesta in più;
- **Ollama**, in **Local** e in **Remote host**: dalla 1.22.0 l'app lo legge dall'elenco dei modelli (`/api/tags`, campo `capabilities` di ogni modello: serve `vision`), che gli Ollama di oggi già danno. Nessuna richiesta in più, e la risposta c'è prima di allegare un'immagine. Per un Ollama più vecchio, che nell'elenco non lo scrive, resta la richiesta della 1.21.0: una per il solo modello scelto, la prima volta che alleghi un'immagine (`/api/show`).

Dalla 1.22.0, quando la risposta c'è già, sotto il menu **Modello** compare la riga **🖼️ legge le immagini**: lo sai prima di allegarne una. Se il modello non le legge, o se ancora non si sa, la riga non c'è.

La risposta si ricorda per server e per modello finché la pagina è aperta: l'app non la richiede a ogni ridisegno. «🔄 Aggiorna modelli» (in Local: «🔄 Aggiorna») la butta e la richiede. Cambiando server o modello vale la risposta di quel server per quel modello.

Le risposte possibili sono tre:

| Il server dice | Che cosa succede |
|---|---|
| sì | le immagini partono, anche se il nome del modello non dice niente (`gemma4:26b-a4b`, `unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M`) |
| no | le immagini vengono ignorate, anche se il nome è fra quelli riconosciuti: «⚠️ **Immagini rilevate** ma il modello `{modello}` non supporta Vision: lo dice il server.» |
| non lo dice (un server vecchio, spento, una risposta che non si legge, o un `llama-server` a cui non hai ancora chiesto l'elenco) | decide il nome, come fino alla 1.20.0: le immagini partono solo se il nome contiene uno di quelli riconosciuti (LLaVA e varianti, Granite3-Vision, Moondream, BakLLaVA, CogVLM, Fuyu, MiniCPM-V). Altrimenti: «⚠️ **Immagini rilevate**, ma non risulta che il modello `{modello}` supporti Vision: il server non lo dice, e il nome non è fra quelli riconosciuti…» |

Quando le immagini vengono ignorate non compaiono nell'anteprima, e la domanda parte con il solo testo. Il server dice se il modello **accetta** le immagini, non se le legge bene: quello si vede dalle risposte. Per i fornitori cloud non cambia niente: non gli si chiede niente, e l'upload resta disabilitato.

> ✅ **Novità v1.15.3 (Vision local-only)**: con un modello Vision le immagini allegate vengono **inviate davvero al modello** insieme al testo (nelle versioni precedenti venivano preparate ma non inviate). Funziona solo verso destinazioni «in casa»: **Local (Ollama)** e **Remote host** in LAN o Tailscale — mai verso il cloud, dove l'upload resta disabilitato. Dalla 1.16.0 anche un Remote host che punta a un indirizzo Internet conta come «fuori casa»: allegati e immagini sono disabilitati come per il cloud (Cap. 21.4). Le immagini sono **effimere**: non vengono salvate in conversazioni, KB o vault; nella cronologia restano solo i nomi dei file allegati.

**Fuori casa** (cloud o host su Internet) l'upload è disabilitato: «📎 **Upload file disabilitato per privacy** — Il modello è fuori dalla tua rete (Cloud provider o host su internet)…».

## 13.2 Inviare e ricevere

- Scrivi nel campo (placeholder "Scrivi il tuo messaggio...", oppure "Chiedi qualcosa sui tuoi documenti..." se la KB è attiva) e premi **🚀 Invia**.
- Prima dell'invio l'app verifica: modello selezionato («❌ Seleziona un modello!»), chiave API per il cloud («❌ Inserisci API key!»), blocco KB fuori casa («🔒 Cloud provider bloccato con Knowledge Base o KB Chat attiva!», oppure «🔒 host esterno ({host}) bloccato…»), URL bloccato («🔒 Connessione bloccata per sicurezza: …»), configurazione ibrida («🛡️ Configurazione ibrida non valida, messaggio non inviato: …», solo verso fuori casa; dalla 1.16.1 blocca anche bottoni socratici, nudge e mappa, Cap. 21.3). Il messaggio d'errore compare in rosso sopra la casella.
- **Dalla 1.16.0 il testo resta nella casella** dopo un blocco (questi, e quelli di rizzo-pii, Cap. 21.4), anche se poi tocchi la sidebar, finché non invii di nuovo o non la svuoti tu. Dopo un invio partito la casella si svuota; durante lo streaming la domanda resta nella casella finché la risposta non è finita. ⚠️ Il messaggio rosso invece sparisce alla prima interazione successiva (limite noto, Appendice B).
- **Se l'invio fallisce** dopo la partenza (chiave sbagliata, rete, errore del fornitore, pacchetto mancante), la domanda resta in chat con «⚠️ **Non inviata** — {tipo}: {errore}» o, se il fornitore aveva cominciato a rispondere, «⛔ **Rifiutata** dal fornitore — …». Vale per ogni destinazione; la domanda si salva così segnata e non viene rimandata al modello nei turni successivi.
- **Se il modello risponde senza testo** (dalla 1.16.2; succede per esempio con Qwen e il ragionamento acceso, che ragiona fino al limite dei token), la domanda resta in chat con «🧠 **Senza risposta** — il modello ha ragionato senza arrivare a una risposta: riprova con il ragionamento spento o una domanda più semplice», segnata come le altre e non rimandata al modello. Prima restava una risposta vuota.
- Le risposte con **blocchi di codice** si possono copiare con l'icona in alto a destra del blocco.

> ✅ **Novità v1.15.4**: i blocchi di codice restano interi anche dopo la fine dello streaming e nelle conversazioni ricaricate. Prima, un blocco con righe vuote (quasi tutto il codice Python) veniva spezzato e, copiandolo, negli appunti comparivano scritte «[object Object]».

- Se la Knowledge Base è attiva vedrai gli spinner "🔍 Ricerca documenti rilevanti..." e/o "📚 Ricerca nella KB Chat...", con il conteggio dei documenti trovati («📎 Trovati N documenti KB», «📚 Trovati N risultati dalla KB Chat»); le **fonti** usate compaiono sotto la risposta nell'expander **"📎 Fonti (N)"**.
- Il bottone **🔄 Nuova** azzera e apre una conversazione nuova (messaggi, contatori, storico socratico, mappa sessione, metadati KB della chat, e dalla 1.16.0 la memoria dei dati tolti e il riquadro «👁️ Cosa ha visto il modello»). Non spegne la Knowledge Base. Dalla 1.16.1 «🔄 Reset e usa Cloud» del dialogo privacy fa lo stesso identico azzeramento (Cap. 20.2).
- ⚠️ **Limite noto:** il riquadro degli allegati **non si svuota** da solo, né dopo l'invio né con «🔄 Nuova». Prima del messaggio successivo togli a mano i file dal riquadro (la ✕ accanto a ciascuno) o ricarica la pagina, altrimenti potrebbero essere allegati di nuovo.

---

# Capitolo 14 — Knowledge Base documentale (cartelle, wiki, vault)

La Knowledge Base (KB) permette all'AI di rispondere **sui tuoi documenti**: l'app cerca i passaggi più pertinenti alla tua domanda e li fornisce al modello come contesto, chiedendogli di citare le fonti.

Sidebar → expander **📚 Knowledge Base (Wiki / Vault)** (aperto di default). Con la KB spenta una riga elenca le sorgenti disponibili.

## 14.1 Attivazione

Spunta **"🔍 Usa Knowledge Base"**. Comparirà:
- `🔒 Privacy reale - dati e chat restano nella tua rete` se la destinazione è «in casa» (Ollama locale, Remote host in LAN o Tailscale);
- `🔒 Cloud provider: KB bloccata per privacy!` se sei su un provider cloud;
- dalla 1.16.0, `🔒 host esterno ({host}): KB bloccata per privacy!` se il Remote host risolve a un indirizzo Internet, `🔒 destinazione non verificabile ({host}): KB bloccata per privacy!` se l'indirizzo non si risolve, `🔒 Connessione bloccata - endpoint metadati cloud` per un indirizzo link-local.

In tutti i casi «fuori casa» la sidebar riporta la connessione su «Local (Ollama)» (Cap. 20.1 e 21.4).

Nell'area principale:
- KB attiva e indicizzata, con quello che c'è nell'**indice in uso**: `📚 Knowledge Base ATTIVA · Ferrolago_Brain · 80 documenti | 392 chunks · indice del 06/12 18:28 · chunk 1200/200` (il nome della cartella o della wiki, documenti e chunk, la data dell'indice, dimensione e sovrapposizione dei chunk). **Lo dice anche dopo un riavvio**: l'indice resta su disco e non va rifatto. Cambiando indice dal menu (14.4) il banner cambia con lui. Per un indice costruito prima della 1.16.3: `sorgente non registrata · N documenti | N chunks · data dell'indice: non registrato · chunk: non registrato`;
- dalla 1.17.0, se l'indice in uso è fatto con un altro modello degli embedding: `📚 Knowledge Base attivata, ma l'indice in uso è da rifare · …. Rifallo dalla barra laterale, o scegline un altro.`;
- KB attiva ma senza indici: `📚 Knowledge Base attivata ma non indicizzata. Indicizza una sorgente nella sidebar.`;
- a chat vuota: `👋 Knowledge Base attiva! Fai una domanda sui tuoi documenti.`

**Il pannello, dalla 1.17.0**, dall'alto in basso:

1. «🔍 Usa Knowledge Base» e la riga della privacy, come prima;
2. dalla 1.18.0, solo se c'è un'indicizzazione rimasta a metà: l'avviso «⏸️ Indicizzazione di «…» interrotta: 13 file su 80…» con **▶️ Riprendi** e **🗑️ Butta via** (14.4);
3. il menu **«Indice in uso»** con gli indici già fatti, e sotto le statistiche dell'indice scelto e i pulsanti **🔄 Aggiorna** (dalla 1.18.0, per cartelle e vault), **♻️ Rifai** e **🗑️ Cancella** (14.4); dalla 1.19.0, per cartelle e vault, il riquadro chiuso **📂 Cartelle escluse** (14.4); dalla 1.18.1, solo se sul disco ci sono cartelle di indici vecchi, la riga «🗂️ Sul disco: …» con **🧹 Libera spazio** (14.4);
4. il riquadro richiudibile **«➕ Indicizza una sorgente nuova»**, con il tipo di sorgente, il percorso o l'indirizzo, i parametri dei chunk e il pulsante (14.2 e 14.3). È **chiuso se c'è almeno un indice, aperto se non ce n'è nessuno**;
5. «⚙️ Parametri RAG» (14.4).

Senza indici il menu non c'è: al suo posto «💡 Nessun indice ancora: indicizza una sorgente qui sotto per iniziare.», e il riquadro è aperto.

## 14.2 Sorgenti disponibili — `📁 Sorgente Documenti`

Dalla 1.17.0 quello che segue sta dentro il riquadro **«➕ Indicizza una sorgente nuova»** (14.1). Serve solo per fare un indice nuovo o rifarne uno: per interrogare un indice già fatto basta sceglierlo dal menu «Indice in uso».

Il menu delle sorgenti dipende da `mode` in `wiki_sources.yaml` (Cap. 6.5):

- **`selectable`** (file fornito): menu **"Seleziona sorgente"** con le sorgenti del file, ciascuna con l'icona scritta nel YAML (es. «📁 Documenti Locali», le wiki con 🌐 🖥️ 🌍 📘 📗…), più in coda **🟣 Vault Obsidian**, **🟤 Vault LogSeq** e **⬛ Export Notion**. Per le sorgenti del YAML si preme solo **🔄 Sincronizza**.
- **`custom`**, o file senza sorgenti: menu **"Tipo sorgente"** con i tipi liberi — 📁 Cartella Locale, 🌐 MediaWiki, 📘 DokuWiki e i tre vault — e i campi per inserire URL o percorso. Per le wiki c'è l'expander **⚙️ Opzioni avanzate**: Namespace, «Max pagine» (0 = tutte), «Richiede autenticazione» (username/password).
- **`fixed`**: solo la sorgente predefinita, senza scelta (e senza vault).

| Sorgente | Formati letti | Note |
|---|---|---|
| Cartella Locale | `.md`, `.txt`, `.html`/`.htm`, `.pdf` | checkbox per formato e "📂 Includi sottocartelle" |
| MediaWiki | pagine wiki | richiede il pacchetto `mwclient` |
| DokuWiki | pagine wiki | richiede il pacchetto `dokuwiki` |
| Vault Obsidian | `.md`, `.canvas` | |
| Vault LogSeq | `.md` | i file `.org` vengono contati ma **non** letti |
| Export Notion | `.md` | riconosciuto dai file `_index*.csv` |

**Le cartelle da ignorare dei vault** (`.obsidian`, `templates`, `.trash`, `.archive` per Obsidian; `logseq/bak`, `logseq/version-files` per LogSeq) dalla 1.16.1 valgono anche per l'**indicizzazione**, non solo per il conteggio, e da qualunque strada si indicizzi il vault (menu dei vault, «Percorso cartella»). Il nome si confronta con le cartelle **dentro** il vault: `templates` toglie `vault/templates/` e `vault/progetti/templates/`, non un vault che sta a sua volta in una cartella chiamata `templates`, né `miei_templates/`.

**Il campo «Cartelle escluse» (dalla 1.19.0).** Per cartelle e vault, in «➕ Indicizza una sorgente nuova», appena il percorso scritto esiste compare il campo **Cartelle escluse**, una cartella per riga. È già riempito: con le esclusioni di serie del tipo di vault riconosciuto (quelle qui sopra; per una cartella semplice è vuoto), e sotto dice «Sono quelle di serie per questo tipo di sorgente: puoi toglierne o aggiungerne.»; oppure, **se quella cartella ha già un indice**, con le esclusioni registrate con il suo indice («Sono quelle registrate con l'indice di «…».»), così indicizzarla di nuovo da qui non le riporta a quelle di serie. Il numero dei file trovati («80 file trovati», «N file compatibili trovati») segue il campo.

Che cosa si può scrivere: il nome di una cartella (`_demo`, `Excalidraw`) o un pezzo di percorso a partire dalla sorgente (`logseq/bak`). Un nome solo toglie tutte le cartelle che si chiamano così, a qualunque livello. Si rifiutano, dicendo la riga («❌ Cartelle escluse da correggere: riga 5, «/home/…»: è un percorso assoluto; …»): i percorsi assoluti, `..` e `.`, le righe vuote in mezzo, i doppioni e i caratteri jolly (`*`, `?`), che non ci sono. Finché il campo è da correggere il pulsante dell'indicizzazione risponde «❌ Prima correggi le cartelle escluse.».

**I nascosti restano fuori sempre (dalla 1.19.0).** Le cartelle e i file il cui nome comincia con il punto (`.obsidian`, `.trash`, `.claude`, `.git`, `.nascosto.md`) non si indicizzano, a qualunque livello dentro la sorgente, senza scriverli nel campo e senza un modo per rimetterli (Cap. 14.5).

**I PDF (dalla 1.19.1).** Con «Cartella Locale» i PDF entrano se la casella `.pdf` è spuntata; nei vault (Obsidian, LogSeq, Notion) i PDF non si leggono. Un PDF entra solo se contiene testo: **una scansione, cioè un PDF fatto di sole immagini, non entra**, perché l'app non legge il testo dentro le immagini. Dalla 1.19.1 lo dice (14.3 e 14.4): per farla entrare va passata prima da un programma di riconoscimento del testo (OCR), che salva un PDF con il testo dentro.

⚠️ **Se avevi già indicizzato un vault con la 1.16.0 o prima**, l'indice contiene ancora i file di quelle cartelle: **re-indicizzalo** (🔄 Indicizza Vault …) per toglierli. Ogni indicizzazione ricostruisce da zero l'indice di quella sorgente (14.3).

Nel campo **"Percorso cartella"** della Cartella Locale il tipo viene **riconosciuto automaticamente** («🟣 **Vault Obsidian rilevato**», con «N file compatibili trovati»). Nel pannello di un vault scelto dal menu compare «N file trovati (.md, .canvas)»: lì il tipo non viene verificato, si usa quello scelto.

> ℹ️ Il codice prevede anche una voce **"➕ Configura manualmente..."** nel menu `selectable`, ma con le condizioni attuali non compare mai: per inserire sorgenti ad hoc il sistemista imposta `mode: "custom"` (vedi sopra).

## 14.3 Indicizzazione

1. Configura la sorgente (percorso o URL).
2. (Facoltativo) Regola i **⚙️ Parametri Chunking**: dimensione chunk 400–1600 caratteri (default 1200, passi di 100), overlap 0–400 (default 200, passi di 50). Tieni l'overlap sotto la dimensione del chunk. Il perché di questi valori è nel Cap. 9.2: oltre i 1.500–1.800 caratteri l'embedder smette di leggere, e la coda del chunk non entra nella ricerca.
   Sotto i parametri una riga dice che cosa succederà. Se è una sorgente nuova: «ℹ️ Questa sorgente non ha ancora un indice: gli altri indici restano come sono.». Se la sorgente scritta ha già un indice non se ne fa un doppione, e dalla 1.19.1, per cartelle e vault, la riga dice quale delle due cose farà il pulsante: «ℹ️ «Ferrolago_Brain» ha già un indice del 08/12: verrà aggiornato, solo i file cambiati (nuovi, cambiati e tolti). Gli altri restano come sono, senza ricalcolo.» se dimensione dei chunk, sovrapposizione, estensioni, sottocartelle e modello degli embedding sono quelli dell'indice che c'è; altrimenti «ℹ️ «Ferrolago_Brain» ha già un indice del 08/12: verrà rifatto, perché è cambiato: la dimensione dei chunk (era 1200, ora 800). Stima: circa 588 chunk, ~1 min. Quello di adesso resta finché il nuovo non è completo.». Per una wiki la riga è quella di prima: «…ha già un indice del 06/12: verrà rifatto. Quello di adesso resta finché il nuovo non è completo.» (con i cursori diversi: «verrà rifatto con chunk 1200/200 (ora è 2000/200)»). La riga «l'indice di «X» verrà sostituito» della 1.16.3 non c'è più. Se non devi cambiare documenti né valori, **non serve indicizzare di nuovo**.
3. Premi il bottone di indicizzazione: **🔄 Indicizza Documenti** (cartella), **🔄 Indicizza Vault Obsidian** / **🔄 Indicizza Vault LogSeq** / **🔄 Indicizza Export Notion**, **🔄 Sincronizza Wiki** / **🔄 Sincronizza DokuWiki** (modalità custom) o **🔄 Sincronizza** (sorgenti del YAML).
4. Subito dopo il clic compare il **banner di stima**. Per una cartella o un vault, dalla 1.16.3, la stima si fa dai chunk: «📁 **80 documenti**, **392 chunk** da indicizzare ⏱️ Tempo stimato: **~44s**», con «💡 CPU al 100% durante l'embedding — è normale, non chiudere l'app». Il tempo è chunk × secondi a chunk: i secondi a chunk sono quelli dell'ultima indicizzazione fatta su quella macchina, se c'è, altrimenti 0,15 s per un chunk pieno con `multilingual-e5-small`. Per una wiki la stima resta dalle pagine (senza limite di pagine: «⚠️ **Numero pagine non limitato** — durata variabile»).
5. La **barra di avanzamento** avanza a ogni blocco di 32 chunk, con i chunk fatti e il tempo che manca: «🧮 Embedding: 128/392 chunk · mancano ~31s». Alla fine la pagina si aggiorna e in cima al pannello compare «✅ Indicizzazione completata: 80 documenti | 392 chunks in 53s» (o «❌ Errore indicizzazione»; se il modello degli embedding non si carica, il messaggio «🧮 … non si carica …» seguito da «Indicizzazione non fatta.», e l'indice di prima resta com'è: Cap. 9.3). L'indice appena fatto diventa l'**indice in uso** e il menu lo mostra. Dalla 1.19.1, se nella cartella c'erano PDF che non sono entrati, sotto l'esito c'è un avviso: «⚠️ 1 PDF senza testo, non indicizzato: verbale_4471_scansione.pdf. L'app non legge il testo dentro le immagini: per farli entrare vanno passati prima da un programma di riconoscimento del testo (OCR). 1 PDF non letto (rovinato o protetto): verbale_4472_rovinato.pdf.». Dice i primi dieci nomi, poi «e altri N»; al giro dopo l'avviso non c'è più, ma il numero resta sotto le statistiche dell'indice (14.4).

**Se la cartella ha già un indice, il pulsante lo aggiorna (dalla 1.19.1, cartelle e vault).** Fino alla 1.19.0 il pulsante del riquadro rifaceva sempre l'indice per intero. Ora, se i parametri sono quelli dell'indice che c'è (la riga sotto i parametri dice «verrà aggiornato»), fa quello che fa «🔄 Aggiorna» (14.4): confronta la cartella con l'indice, ricalcola solo i file nuovi o cambiati, toglie quelli che non ci sono più, e mostra lo stesso riepilogo («✅ Indice di «Ferrolago_Brain» aggiornato: 0 nuovi, 1 cambiato, 0 tolti, 79 invariati · 4 chunk ricalcolati in 1 s», oppure «✅ Niente da aggiornare: 80 file invariati»). Valgono le stesse protezioni: se più della metà dei file risulta sparita chiede prima, sotto l'indice. Se nel campo «Cartelle escluse» hai scritto un elenco diverso da quello registrato, viene salvato e ci pensa l'aggiornamento: i file usciti sono «tolti», quelli entrati «nuovi». Alla fine quell'indice è l'indice in uso. Se invece una di quelle cose è diversa (la riga dice «verrà rifatto, perché è cambiato: …») l'indice si rifà per intero, come prima. Non cambia niente per le wiki, per un indice costruito prima della 1.17.0 (si rifà: «verrà rifatto, perché è stato costruito prima della versione 1.17.0…») e quando della sorgente c'è un'indicizzazione rimasta a metà (il pulsante riparte da capo; per continuare c'è «▶️ Riprendi»). «♻️ Rifai» rifà sempre.

Indicizzare dal riquadro una sorgente che non ha un indice, o con parametri diversi da quelli del suo indice, costruisce da zero **l'indice di quella sorgente, e solo quello**: dalla 1.17.0 gli indici delle altre sorgenti restano come sono (fino alla 1.16.3 una sorgente nuova sostituiva la precedente). L'indice nuovo si costruisce da parte e prende il posto del vecchio solo quando è completo: se interrompi, o qualcosa va storto, resta quello di prima. **L'indice resta su disco**: dopo un riavvio la Knowledge Base è già pronta, basta spuntare «🔍 Usa Knowledge Base» (è scelto l'ultimo indice usato). Quando i documenti cambiano basta «🔄 Aggiorna» (dalla 1.18.0, cartelle e vault); si indicizza di nuovo da capo solo per cambiare i parametri. **Se l'indicizzazione si interrompe** (dalla 1.18.0, cartelle e vault) quello che era già scritto resta: al giro dopo il pannello propone «▶️ Riprendi» (14.4). Se invece premi di nuovo il pulsante del riquadro, riparte da capo: una riga sotto i parametri lo ricorda. ⚠️ **Mentre indicizza non premere altri pulsanti**: Streamlit fermerebbe il lavoro. Se succede non si perde niente: il pannello aspetta qualche secondo («⏳ Fermo l'indicizzazione di «…»: finisce il blocco in corso…») e poi propone «▶️ Riprendi». Per le wiki già configurate viene mostrata la data dell'ultimo sync e il numero di pagine. Il riquadro verde «🟣 Vault Obsidian attivo» della 1.16.3 non c'è più: le stesse cose le dicono il menu e le statistiche.

Quanto dura: quasi tutto il tempo è nel calcolo degli embedding, che gira sulla CPU. Ho misurato sul mio portatile (i7, senza GPU utilizzabile), il 06/12/2026, un vault di 80 note: 37 secondi a 1200/200 (392 chunk) a macchina fredda, 53 secondi dentro l'app a macchina calda; leggere e tagliare le note costa meno di un decimo di secondo. Per un vault di 2.900 note (circa 49.600 chunk a 1200/200) la stima è fra un'ora e venti e due ore: è una stima, non una misura. Dalla 1.17.0 l'indicizzazione calcola anche l'impronta di ogni file e scrive in una collection provvisoria: ho misurato, il 06/12/2026, 1,4 secondi per tutto quello che non è il modello (leggere, impronta, tagliare, scrivere in ChromaDB, scambio) su 56 del totale, a macchina calda. Con la 1.18.0 (scrittura a gruppi di file) ho rimisurato a macchina fredda, il 06/12/2026, tre giri con 150 secondi di pausa prima di ogni misura: 43,4 · 43,7 · 44,0 secondi per l'indicizzazione vera, contro 42,1 · 42,0 · 42,4 per il solo modello nello stesso giro. Il codice costa 1,3–1,8 secondi; i 37 secondi di prima erano con la macchina più fredda alla partenza (41–48 °C contro 51–54 °C).

## 14.4 L'indice in uso: il menu, le statistiche, aggiornare, rifare e cancellare

**Il menu «Indice in uso»** (dalla 1.17.0) elenca gli indici già fatti, dal più recente, uno per riga: l'icona del tipo (🟣 Obsidian, 🟤 LogSeq, ⬛ Notion, 📁 cartella, 🌐 MediaWiki, 📘 DokuWiki, 📦 indice precedente senza sorgente registrata), il nome, i documenti, i chunk e la data. Per esempio:

```
🟣 Ferrolago_Brain · 80 doc · 392 chunk · 06/12
📁 Rifugio_Monteluce · 4 doc · 4 chunk · 06/12
```

Ne scegli uno e fai subito le domande: **non serve riscrivere il percorso, né la password di una wiki, né aspettare**. Le risposte cercano solo nell'indice scelto, e il banner in alto dice qual è. All'avvio è scelto l'ultimo indice usato. Nella barra laterale, che è stretta, la riga del menu chiuso può essere tagliata («🟣 Ferrolago_Br…»): i numeri sono subito sotto.

**Sotto il menu, le statistiche dell'indice scelto**: «📄 Documenti» e «📦 Chunks»; «📁 Sorgente: **Ferrolago_Brain**» (il percorso intero, o l'indirizzo della wiki, è nell'aiuto: il «?» accanto) e «🕐 Indice del 06/12 18:28 · chunk 1200/200»; se ce ne sono, «✂️ 75 chunk su 229 superano il limite dell'embedder: la loro coda non entra nella ricerca» (Cap. 9.2: con chunk da 1200 caratteri non succede); poi il tipo di storage («💾 Storage: ChromaDB (persistente)» oppure «⚠️ Storage: Memoria (temporaneo)») e il modello di embedding con cui è fatto («🌍 Embedding: `multilingual-e5-small`»). Se l'indice è fatto con un altro modello: «⚠️ L'indice di «…» è da rifare: è stato costruito con …, ora il modello è …. Finché non lo rifai non si può interrogare; i suoi dati restano sul disco.» Dalla 1.18.0, dopo un aggiornamento: «🔄 Ultimo aggiornamento: 1 nuovo, 1 cambiato, 1 tolto, 78 invariati · 4 chunk ricalcolati in 1 s», che resta anche dopo un riavvio; e, se un aggiornamento è stato interrotto, «⚠️ L'ultimo aggiornamento è rimasto a metà: l'indice si può interrogare; premi «🔄 Aggiorna» per finirlo.»

**I PDF che non sono entrati (dalla 1.19.1).** Se nella cartella dell'indice ci sono PDF senza testo o non letti, sotto le statistiche c'è una riga che si apre: «⚠️ 2 PDF senza testo, non indicizzati · 1 PDF non letto». Dentro ci sono i nomi (i percorsi dentro la sorgente; fino a 100, poi «…e altri N») e che cosa fare: i PDF senza testo sono fatti di sole immagini, come una scansione, e vanno passati prima da un programma di riconoscimento del testo (OCR); quelli non letti sono rovinati o protetti. Numero e nomi sono registrati con l'indice e si aggiornano a ogni «🔄 Aggiorna», che lo ridice anche nel suo esito; quando una scansione viene sostituita con il PDF con il testo riconosciuto, «Aggiorna» la conta fra i file nuovi e la riga sparisce. In un indice fatto prima della 1.19.1 la riga non c'è: compare al primo «Aggiorna». Con la casella `.pdf` non spuntata i PDF non si guardano, e non c'è nessun avviso.

**«🔄 Aggiorna», il pulsante principale (dalla 1.18.0, per cartelle e vault).** Confronta la cartella con l'indice e ricalcola solo i file nuovi o cambiati; toglie quelli che non ci sono più (il dettaglio è nel Cap. 9.1). **Non chiede conferma**, perché non butta via niente: parte subito, dice che cosa ha trovato («🔎 Trovati: 1 nuovo, 1 cambiato, 1 tolto, 78 invariati ⏱️ 4 chunk da ricalcolare, ~1s»), mostra la barra con il tempo che manca e, alla fine, in cima al pannello: «✅ Indice di «Ferrolago_Brain» aggiornato: 1 nuovo, 1 cambiato, 1 tolto, 78 invariati · 4 chunk ricalcolati in 1 s». Se non è cambiato niente: «✅ Niente da aggiornare: 80 file invariati». Usa i parametri registrati con l'indice (chunk, estensioni, esclusioni), **non i cursori**: per cambiarli c'è «Rifai». Ho misurato sul mio portatile (06/12/2026), su una copia di un vault di 80 note: 1,4 secondi con una nota cambiata, una aggiunta e una tolta; 0,6 secondi senza cambiamenti; rifare tutto, dentro l'app, 66–70 secondi.

Quando non parte, lo dice:

- **l'indice va rifatto una volta** («ℹ️ L'indice di «…» va rifatto una volta: è stato costruito prima della versione 1.17.0 e non ha i dati dei file…»): è un indice adottato dalla 1.16.3 o più vecchio. Sotto compare già la conferma di «Rifai», con la stima;
- **i parametri non sono più quelli** («⚠️ L'indice di «…» non si può aggiornare a pezzi, perché rispetto a quando è stato fatto è cambiato: …. Va rifatto.»): anche qui propone «Rifai»;
- **la cartella non si vede** («⚠️ La cartella `…` non si vede (spostata, rinominata, o su un disco non collegato). Non ho tolto niente…»): l'indice resta com'era;
- **più della metà dei file risulta sparita** («⚠️ 61 file su 80 dell'indice di «…» non si trovano più in `…`. … Li tolgo dall'indice?»): **✅ Toglili e aggiorna** / **❌ Annulla**.

Per le **wiki** «Aggiorna» non c'è: l'indice si rifà per intero con «Rifai». Niente si aggiorna da solo, né all'avvio né aprendo una conversazione.

**«▶️ Riprendi» e «🗑️ Butta via» (dalla 1.18.0, per cartelle e vault)** compaiono in cima al pannello solo se un'indicizzazione è rimasta a metà: «⏸️ Indicizzazione di «Ferrolago_Due» interrotta: 13 file su 80. Quello che era già scritto è salvato (256 chunk).» «Riprendi» riparte dai chunk che mancano («📁 80 documenti, 136 chunk che mancano ⏱️ Tempo stimato: ~23s») e alla fine dice «✅ Indicizzazione ripresa e completata: 80 documenti | 392 chunks; la ripresa ha preso 19 s». Nel frattempo l'indice di prima, se c'era, resta in uso. «Butta via» toglie il lavoro a metà e solo quello. Se un'altra scheda del browser ci sta lavorando, al posto dei pulsanti c'è «⏳ Indicizzazione di «…» in corso in un'altra scheda…». Ho misurato (06/12/2026): app fermata quando la barra diceva 224 chunk su 392, alla ripresa ne mancavano 136, finiti in 19 secondi.

**Altri due pulsanti, per l'indice scelto**, tutti e due con conferma:

- **♻️ Rifai** (🔄 fino alla 1.17.0) — prima dice che cosa farà: «🔄 Rifaccio l'indice di «Ferrolago_Brain» con chunk 1200/200 (ora è 2000/200): circa 392 chunk, ~55s. L'indice di adesso resta in uso finché il nuovo non è completo; se interrompi, resta quello di adesso.», poi **✅ Rifai** / **❌ Annulla**. I chunk sono quelli dei cursori (nel riquadro «Indicizza una sorgente nuova»: se non li hai toccati, 1200/200). Per **cartelle e vault** usa il percorso, le estensioni e le esclusioni registrati con l'indice; se la cartella non c'è più (spostata, rinominata, disco non collegato) lo dice, e l'indice resta interrogabile. Per una **wiki di `wiki_sources.yaml`** usa la configurazione del file. Per una **wiki configurata a mano** dice di ripassare da «➕ Indicizza una sorgente nuova»: le credenziali non si conservano con l'indice, ed è giusto così. Per l'«indice precedente (sorgente non registrata)» dice di indicizzare la sua cartella dal riquadro, e poi quello vecchio si può cancellare.
- **🗑️ Cancella** — «🗑️ Cancellare l'indice di «…» (N documenti | M chunks)? I documenti della sorgente non si toccano e gli altri indici restano. Per riaverlo va rifatto.», poi **✅ Cancella** / **❌ Annulla**. Cancella quell'indice e solo quello; se era in uso, passa al più recente fra quelli rimasti. Dalla 1.18.1 la cartella dei suoi dati si cancella dal disco (Cap. 9.4).

**«📂 Cartelle escluse» (dalla 1.19.0, per cartelle e vault).** Sotto «Rifai» e «Cancella» c'è un riquadro chiuso, **📂 Cartelle escluse**: dentro, l'elenco registrato con l'indice scelto, una cartella per riga, così com'è (anche le voci scritte a mano nei dati dell'indice con le versioni di prima), e il pulsante **💾 Salva**. Le regole del campo sono quelle del Cap. 14.2. Dopo «Salva» una riga dice che cosa succederà, contando i file sul disco e senza calcolare nessun embedding: «✅ Cartelle escluse di «Ferrolago_Brain» salvate. Al prossimo «🔄 Aggiorna» 13 file usciranno dall'indice e 0 entreranno. Non è partito niente: premi «🔄 Aggiorna» quando vuoi.». **Non parte niente da solo**: l'indice resta com'è finché non premi «Aggiorna», e la riga resta lì fino ad allora. Il riepilogo di «Aggiorna» dice quanti dei file tolti lo sono per questo: «0 nuovi, 0 cambiati, 13 tolti (13 perché ora esclusi o nascosti), 67 invariati · nessun chunk ricalcolato». Togliendo una cartella dall'elenco, al prossimo «Aggiorna» i suoi file rientrano come nuovi. L'indice non si rifà: i chunk degli altri file restano quelli di prima. Se il campo è da correggere, «Salva» risponde «Non ho salvato niente: prima correggi le righe segnate qui sopra.».

**Il primo «Aggiorna» di un indice fatto prima della 1.19.0.** Se nell'indice c'erano file di cartelle nascoste (`.claude/`, `.strumenti/`, file che cominciano con il punto), il primo «Aggiorna» li toglie e lo dice nel riepilogo, per esempio «0 nuovi, 0 cambiati, 3 tolti (3 perché ora esclusi o nascosti), 5 invariati · nessun chunk ricalcolato». Non propone «Rifai» e non ricalcola niente. Finché non premi «Aggiorna» restano nell'indice e nelle risposte. Nel pannello non c'è un avviso per questo: lo dice il riepilogo dell'aggiornamento.

**«🧹 Libera spazio» (dalla 1.18.1).** Fino alla 1.18.0 ogni indice rifatto o cancellato lasciava sul disco la sua cartella. Se ce ne sono, sotto «Rifai» e «Cancella» compare una riga, per esempio «🗂️ Sul disco: 41 cartelle di indici vecchi, 175 MB che nessun indice usa più.», con il pulsante **🧹 Libera spazio**. Premuto, chiede: «🧹 Cancellare dal disco 41 cartelle di indici vecchi, 175 MB? Sono resti di indici rifatti o cancellati: gli indici che ci sono e i documenti delle sorgenti non si toccano. Non si torna indietro.», poi **✅ Libera spazio** / **❌ Annulla**. Alla fine il riepilogo: «🧹 Spazio liberato: tolte 41 cartelle di indici vecchi, 175 MB.». Non parte mai da sola, nemmeno all'avvio. Se c'è un'indicizzazione in corso (anche in un'altra scheda) o una rimasta a metà, la riga dice «Per liberare lo spazio aspetta: …» e il pulsante non c'è: prima «Riprendi» o «Butta via». Se non c'è niente da togliere la riga non compare. Ho provato su una copia del mio indice di prova (07/12/2026): da 277 a 102 MB, da 41 cartelle a 1, con le stesse risposte di prima. **Dalla 1.19.0 la riga conta anche le cartelle lasciate dalla KB Chat** in `knowledge_base/chat_kb_vectorstore/` (una a ogni cambio del modello degli embedding, fino alla 1.18.1): una riga sola con il totale, una conferma sola, e il pulsante le toglie tutte.

ℹ️ Nella barra laterale ci sono altri due pulsanti che si chiamano «🔄 Aggiorna»: quello dell'elenco dei modelli e quello del pannello di Annona. Quello dell'indice è dentro il pannello «📚 Knowledge Base», sotto le statistiche, largo quanto la barra.

ℹ️ Fino alla 1.16.2 il numero di documenti era tenuto solo in memoria: dopo un riavvio dell'app, con l'indice ancora su disco, compariva «0 documenti» accanto ai chunk giusti, e sembrava che l'indice fosse perso. Dalla 1.16.3 il numero è registrato con l'indice. Per un indice costruito prima, sorgente, data e parametri si leggono come «non registrato»: l'indice funziona lo stesso, e li avrà quando lo rifai.

In **⚙️ Parametri RAG** lo slider **"Documenti per query"** (1–15, default 5; fino alla 1.16.2 arrivava a 10) decide quanti passaggi vengono recuperati per ogni domanda, dalla KB documentale e dalla KB Chat. Con chunk più corti ne servono di più per dare al modello la stessa quantità di testo: 12 chunk da 1200 caratteri sono circa come 8 da 2000. Durante l'invio compaiono «🔍 Ricerca documenti rilevanti...» e «📎 Trovati N documenti KB».

## 14.5 Limiti

Quello che la 1.22.0 non fa, o fa a certe condizioni:

- **Le wiki restano su «Rifai».** «Aggiorna» e «Riprendi» valgono per cartelle e vault. Per MediaWiki e DokuWiki l'indice si rifà per intero, e un'indicizzazione interrotta non si riprende: riparte da capo, come nella 1.17.0. Il motivo: per sapere se una pagina è cambiata bisogna comunque chiederla alla wiki, che è la parte lenta, e non ho avuto una wiki vera su cui provarlo
- **Un indice adottato dalla 1.16.3 o più vecchio va rifatto una volta.** Nei suoi chunk mancano i dati dei file (dimensione, data, impronta): «Aggiorna» lo dice e propone «Rifai». Dopo, si aggiorna
- **Un vault spostato o rinominato è una sorgente nuova.** L'indice è legato al percorso della cartella: quello vecchio resta nel menu (si interroga e si cancella, ma «Aggiorna» dice che la cartella non si vede), e la cartella nel posto nuovo va indicizzata da capo
- **Per cambiare i parametri serve «Rifai», tranne che per le cartelle escluse.** «Aggiorna» usa dimensione dei chunk, sovrapposizione ed estensioni registrati con l'indice; se sono diversi propone «Rifai». Dalla 1.19.0 le cartelle escluse si cambiano dal riquadro «📂 Cartelle escluse» e basta «Aggiorna» (Cap. 14.4); una cartella che nel frattempo è diventata un vault Obsidian (compare `.obsidian/`) non è più un motivo per rifare, e le esclusioni di serie del vault non si aggiungono da sole a un indice che c'è già
- **I file e le cartelle nascosti non si possono rimettere.** Tutto quello che, dentro la sorgente, ha un nome che comincia con il punto resta fuori dall'indice, e non c'è una casella per cambiarlo. Se ti serve il contenuto di una cartella nascosta, indicizzala come sorgente a sé scrivendo il suo percorso: conta solo quello che sta sotto la sorgente
- **Niente caratteri jolly nelle cartelle escluse.** Si scrivono nomi di cartelle o pezzi di percorso per intero; `bozze*` viene rifiutato. Si escludono cartelle, non file singoli
- **Un nome solo vale a ogni livello**: `templates` toglie tutte le cartelle chiamate `templates`. Per toglierne una sola scrivi il percorso dalla sorgente (`progetti/templates`), che vale comunque dovunque compaia quella sequenza di cartelle
- **Dopo «Salva» l'indice non cambia finché non premi «Aggiorna»**: nel frattempo le risposte usano ancora i file che usciranno
- **L'app non legge il testo dentro le immagini.** Un PDF scansionato (solo immagini) non entra nell'indice: dalla 1.19.1 l'app lo dice («N PDF senza testo, non indicizzati», con i nomi), ma non fa il riconoscimento del testo (OCR). Va fatto prima, con un altro programma. L'avviso riguarda solo i PDF: un file di testo vuoto resta fuori senza avviso
- **Un PDF senza testo viene riaperto a ogni «Aggiorna»**, perché nell'indice non c'è e non c'è modo di sapere che è lo stesso di prima. Costa poco: 0,07 secondi in più per 50 scansioni da una pagina (misura dell'08/12/2026, sul mio portatile). Con migliaia di scansioni, o con PDF di molte pagine, il tempo cresce in proporzione: non l'ho misurato
- **Dei PDF non indicizzati si registrano al massimo 100 nomi** per tipo; il numero è sempre quello vero
- **Il pulsante del riquadro «sorgente nuova» aggiorna solo se i parametri sono quelli dell'indice che c'è** (dalla 1.19.1): dimensione dei chunk, sovrapposizione, estensioni, sottocartelle, modello degli embedding. Se uno è diverso rifà tutto, e lo dice prima. Per le wiki rifà sempre
- **Un file cambiato si ricalcola tutto**, anche per una riga sola: non si confrontano i singoli chunk
- **Un file modificato che tiene la stessa dimensione e la stessa data non viene visto.** Il confronto guarda prima dimensione e data, e apre il file solo se una delle due è diversa. Succede di rado (uno strumento che rimette la data di prima): in quel caso basta salvare di nuovo il file, o «Rifai»
- **Ogni «Aggiorna» rilegge l'elenco dei file dall'indice**, cioè i dati di tutti i chunk: ho misurato sul mio portatile (06/12/2026) 3,3 secondi per un indice finto da 50.000 chunk di 2.929 file. È il tempo minimo di un «Aggiorna» su un vault grande, anche quando non è cambiato niente
- **«Aggiorna» scrive nell'indice vivo**, non in una copia. Mentre lavora, i file cambiati del gruppo in corso mancano per qualche secondo dalle risposte. Se viene interrotto l'indice resta interrogabile ma incompleto finché non premi di nuovo «Aggiorna» (il pannello lo dice). «Rifai», invece, tiene l'indice vecchio fino alla fine
- **Un clic su un altro pulsante mentre indicizza o aggiorna ferma il lavoro** (è il modo di funzionare di Streamlit). Il lavoro fatto non si perde: il pannello aspetta qualche secondo che finisca il blocco in corso, poi propone «▶️ Riprendi»; per un «Aggiorna» basta premerlo di nuovo. Ma un'indicizzazione lunga va lasciata lavorare senza toccare altro
- **Un'interruzione costa al massimo il blocco in corso** (32 chunk). La ripresa vale solo con gli stessi parametri e lo stesso modello degli embedding, e con la cartella collegata; altrimenti lo dice, e resta «Butta via»
- **Un'indicizzazione rimasta a metà occupa spazio** sul disco finché non la riprendi o la butti via: non si toglie più da sola all'avvio
- **Due copie dell'app aperte sulla stessa cartella `knowledge_base/`** (due processi, non due schede) non si coordinano: non usarle per indicizzare insieme la stessa sorgente
- **Niente parte da solo:** né all'avvio né aprendo una conversazione. Se le note sono cambiate, l'indice resta quello di prima finché non premi «Aggiorna»
- **Lo spazio dei chunk tolti non torna**: i chunk tolti da un «Aggiorna» o da una cancellazione lasciano il loro spazio in `chroma.sqlite3`, che non rimpicciolisce. Dalla 1.18.1 torna invece quello della cartella dell'indice tolto (Cap. 9.4)
- **I file dell'indice tolto restano aperti finché l'app è accesa** (dalla 1.18.1 è scritto; succedeva anche prima). ChromaDB 1.4.1 tiene in memoria ogni indice che ha aperto, con 4 file, e non ha un modo per chiuderne uno solo: ogni «Rifai», «Cancella» o «Butta via» lascia 4 file aperti fino al riavvio. Con il limite di serie di Linux (1024 file aperti) servono circa 230 «Rifai» senza mai riavviare per esaurirli. Su Linux e macOS la cartella sparisce subito ma lo spazio dell'indice appena tolto torna davvero alla chiusura dell'app
- **Su Windows un file aperto non si cancella**: la cartella dell'indice appena tolto può restare, e si toglie con «🧹 Libera spazio» dopo aver riavviato l'app. Su Windows non l'ho provato
- **Sul vault grande non l'ho ancora misurato.** I numeri veri di questa versione sono su un vault di 80 note; quelli per 2.929 note sono stime
- Dalla 1.17.0: una wiki configurata a mano non si rifà con «Rifai» (si ripassa dal riquadro, riscrivendo le credenziali), e rifare un indice occupa per un po' lo spazio di due.

---

# Capitolo 15 — KB Chat: le conversazioni come memoria

Oltre ai documenti, DeepAiUG può usare **le tue conversazioni passate** come base di conoscenza ("KB epistemica", introdotta in v1.14.0): decisioni prese, intuizioni, memoria aziendale.

## 15.1 Includere una chat nella KB — expander `📚 Includi nella Knowledge Base`

Nella sidebar, per la conversazione corrente:

- Checkbox **"Includi questa chat nella Knowledge Base"**;
- **Rilevanza**: `Bassa` / `Media` / `Alta` — le chat più rilevanti salgono nell'ordine dei risultati (boost 1.0 / 1.15 / 1.30, Cap. 9.4);
- **Tipo** (multiselezione): `decisione`, `insight`, `memoria_aziendale`, `riferimento`, `sperimentale`;
- **Note** libere.

Rilevanza, Tipo e Note restano disattivati finché non spunti la checkbox. Se la chat non è ancora salvata su disco, nella sidebar compare: «⚠️ Hai flaggato questa chat per la KB ma non è ancora salvata su disco. Invia un messaggio (o attendi l'auto-save) prima di aggiornare.»

## 15.2 Indicizzare — `🔄 Aggiorna KB Chat`

L'indicizzazione **non è automatica**: dopo aver flaggato le chat premi **"🔄 Aggiorna KB Chat"**. Al termine: «✅ Indicizzate N chat, M chunk totali» e, se ce n'erano, « · 🧹 tolte N chat non più incluse»: dalla 1.15.4 il bottone toglie anche le chat eliminate o non più flaggate. Sotto, la riga «📊 N chat · M chunk indicizzati». Se il modello degli embedding non si carica, il bottone mostra in rosso «🧮 Il modello degli embedding … non si carica …» e non tocca la KB Chat (Cap. 9.3).

## 15.3 Gestire la KB — expander `📚 Gestione Knowledge Base`

- In testa: «📚 N chat indicizzate · M chunk totali · Ultima indicizzazione: …».
- Elenco delle chat incluse, ciascuna come «data · modello», con stelle di rilevanza (⭐/⭐⭐/⭐⭐⭐), tipi, numero di chunk e note.
- **✏️ Modifica** (rilevanza/tipo/note; **💾 Salva** re-indicizza la chat, **❌ Annulla**) e **🗑️ Rimuovi** («Rimuovere questa chat dalla KB? La chat non verrà eliminata.» → **✅ Conferma** / **❌ No**).
- Sezione **"Flagga chat esistenti"** per aggiungere in blocco vecchie conversazioni: checkbox multiple, «Rilevanza per le selezionate» e **"➕ Aggiungi alla KB (N)"**. Il bottone segna soltanto le chat: per indicizzarle premi poi «🔄 Aggiorna KB Chat».

Eliminando una conversazione (Cap. 18.2) la si toglie anche dalla KB Chat.

## 15.4 Usare la KB Chat nelle risposte — `📚 Usa KB Chat`

Spunta la checkbox **"📚 Usa KB Chat"** per includere le chat indicizzate nel recupero. Con **"Filtra per tipo"** scegli i tipi (vuoto = tutti). Durante l'invio vedrai «📚 Ricerca nella KB Chat...» e «📚 Trovati N risultati dalla KB Chat»; le fonti appaiono come `💬 {identificativo della conversazione}` (le conversazioni non hanno un titolo).

> 🔒 **Privacy**: dalla v1.15.2 «Usa KB Chat» **è coperto dal blocco** come la KB documentale. Nella sidebar: «🔒 **Cloud provider bloccato**: Knowledge Base o KB Chat attiva. I tuoi dati locali rimangono privati!» (dalla 1.16.0 anche «🔒 **host esterno ({host}) bloccato**: …» per un Remote host su IP pubblico), e la connessione torna su Local. All'invio: «🔒 Cloud provider bloccato con Knowledge Base o KB Chat attiva!».

---

# Capitolo 16 — Le funzioni socratiche

Le funzioni socratiche sono il tratto distintivo di DeepAiUG: strumenti per **esaminare criticamente** le risposte dell'AI (e le tue domande) invece di accettarle passivamente. Non assegnano punteggi né giudizi automatici: restituiscono materiale su cui riflettere.

## 16.1 Le tre modalità — sidebar `### 🧠 Modalità Socratica`

Selettore **"Profondità analisi"**:

| Modalità | Comportamento |
|---|---|
| 🚀 Veloce | Nessun bottone socratico — risposte immediate |
| ⚖️ Standard *(default)* | Bottoni socratici visibili sotto le risposte |
| 🧠 Socratico | Bottoni + invito esplicito a riflettere dopo ogni risposta |

## 16.2 I 5 bottoni sotto ogni risposta

**Gruppo "Analizza la risposta:"**

| Bottone | Cosa produce |
|---|---|
| 🔄 **Alternative** | Tre tipi di alternative: di *soluzione* (altri approcci allo stesso obiettivo), di *framing* (riformulazioni del problema), di *assunzione* (cosa cambia se cambiano le premesse) — con l'indicazione di quando ciascuna sarebbe preferibile |
| 🤔 **Assunzioni** | Classifica il contenuto in *Fatti* (verificabili), *Inferenze* (probabilistiche) e *Valutazioni* (giudizi); per le inferenze chiave applica il "Test della Premessa": se fosse errata, quali conclusioni reggerebbero? |
| ⚠️ **Limiti** | Quando la risposta NON funziona: *limiti di dominio* (campo instabile o controverso), *di contesto* (informazioni mancanti su di te), *del modello* (a chi la risposta non è adatta) |
| 🎭 **Confuta** | Avvocato del diavolo su due livelli: obiezioni alle *conclusioni* e attacco alla *struttura* (se le premesse fossero false, cosa collassa?) — volutamente senza ammorbidire |

**Gruppo "Sfida la domanda:"**

| Bottone | Cosa produce |
|---|---|
| 🪞 **Rifletti** | L'unico che analizza la **tua domanda**, non la risposta: presupposizioni implicite, destinatario implicito, e la "domanda sotto la domanda". Non risponde: ti aiuta a capire se stai facendo la domanda giusta. Compare solo se prima della risposta c'è una tua domanda |

Dettagli utili:
- Ogni bottone mostra uno spinner durante la generazione e poi diventa ✅: «✅ Alternative», «✅ Assunzioni», «✅ Limiti», «✅ Confutato», «✅ Riflettuto». Il risultato si apre in un pannello dedicato («🔄 **Alternative generate** - Esplora prospettive diverse», «🤔 **Assunzioni implicite** - Cosa si dà per scontato?», «⚠️ **Limiti di validità** - Quando NON funziona», «🎭 **Confutazione** - Avvocato del diavolo», «🪞 **Riflessione sulla domanda** - Sfida il tuo perimetro») con una domanda-guida finale (es. "💡 Quale prospettiva ti sembra più utile?").
- I risultati sono **memorizzati** nella sessione: ripremere il bottone non rigenera. In calce compare «🤖 {modello}  •  🕐 HH:MM» (l'ora è quella in cui la pagina viene mostrata, non quella della generazione). Caricando una conversazione i pannelli non ricompaiono: i risultati restano nello storico (16.3).
- In modalità 🧠 Socratico, sotto ogni risposta compare l'invito: «🧠 **Modalità Socratica attiva** - Prima di accettare questa risposta, chiediti: *Quali alternative non ho considerato? Cosa sto dando per scontato?*».
- I bottoni usano il modello corrente: se sei fuori casa, anche queste richieste vanno al fornitore (con rizzo-pii acceso, solo con i segnaposto: Cap. 21.4).

## 16.3 Storico delle esplorazioni — sidebar `📋 Esplorazioni socratiche`

Ogni uso di un bottone viene registrato (tipo, orario, domanda, i primi 200 caratteri della risposta analizzata, risultato) e salvato con la conversazione. Nella sidebar trovi: il **totale** («Totale: N esplorazioni»), il conteggio per tipo (🔄 🤔 ⚠️ 🎭 🪞), l'expander «📜 Ultime N esplorazioni» (fino a 10, voci «{emoji} HH:MM - {domanda}») consultabili una per una, e la cancellazione protetta (checkbox "Conferma cancellazione" + "🗑️ Cancella storico"). Senza esplorazioni: «Nessuna esplorazione ancora.». In modalità 🚀 Veloce la sezione è nascosta.

Premendo «🗑️ Cancella storico» lo storico si svuota, la casella «Conferma cancellazione» si toglie e la conversazione si salva subito senza storico (anche con Auto-save spento, come dopo un'esplorazione). Nella 1.16.0 compariva un errore di Streamlit e la cancellazione non si salvava; corretto nella 1.16.1.

---

# Capitolo 17 — La Mappa Sessione

Domanda dopo domanda, ogni sessione costruisce senza accorgersene una **cornice interpretativa** (un "frame") che orienta le domande successive. La Mappa Sessione rende visibile questa cornice — **solo quando la richiedi tu**: per scelta di design non c'è nessuna analisi automatica in background.

## 17.1 Le tre modalità — sidebar `📊 Mappa sessione`

| Modalità | Comportamento |
|---|---|
| 🔄 Progressiva | La mappa si aggiorna dopo ogni risposta e diventa visibile dopo **4** domande |
| 🔔 A soglia *(default)* | Dopo **5** domande compare un invito: «💡 Hai fatto {N} domande in questa sessione. Sai da dove stai guardando il problema?» con il bottone **📊 Mostra mappa sessione**. L'invito resta nella sidebar finché non generi la mappa |
| ⏹️ Disattivata | Nessuna nuova mappa, nessun invito (una mappa già generata resta visibile) |

Le domande si contano **dall'inizio della sessione**: caricando una conversazione il conteggio riparte da zero.

Il popover **"❓ Cos'è la Mappa Sessione?"** accanto al titolo spiega la funzione e i suoi riferimenti teorici (sovrascopo, vincolo teleologico, capitale semantico → `PHILOSOPHY.md`).

## 17.2 Cosa mostra

La mappa (expander **"📊 Mappa della sessione"**) contiene tre elementi:

1. **Frame dominante** — una frase: la cornice implicita che stai presupponendo;
2. **Domande → frame** — per ogni tua domanda, come ha costruito o rinforzato quella cornice;
3. **Frame non esplorati** — 2–3 prospettive alternative, formulate come domande, che la sessione non ha percorso.

La mappa non giudica e non dà consigli. È generata **dallo stesso modello che stai già usando**: è una chiamata in più, che contiene tutte le tue domande della sessione. Se sei su cloud, quelle domande vengono inviate di nuovo al provider; in modalità **Progressiva** la chiamata parte dopo **ogni** risposta. Richiede almeno **2 domande** (con una sola, «📊 Genera mappa» non produce niente e non dice nulla) e può essere rigenerata con **🔄 Rigenera mappa**. **📊 Genera mappa** compare ogni volta che non c'è ancora una mappa e la modalità non è Disattivata, anche su una conversazione caricata. Sotto la mappa: «Mappa generata alle HH:MM  •  🤖 {modello}».

---

# Capitolo 18 — Gestione delle conversazioni

Sidebar → `### 💬 Conversazione`.

## 18.1 Salvataggio automatico

La checkbox **"Auto-save"** (attiva di default) salva la conversazione su disco a ogni messaggio. Dopo un'esplorazione socratica la conversazione viene salvata **anche con Auto-save spento**: con Auto-save spento e senza bottoni socratici, invece, la chat non viene salvata (e la KB Chat non la trova). Non esiste — e non serve — un bottone "Salva" manuale. Le conversazioni non si possono rinominare: il file prende nome da data e ora di creazione, l'elenco mostra la data dell'ultimo aggiornamento.

## 18.2 Caricare una conversazione

Il menu **"Carica"** elenca le conversazioni salvate, dalla più recente, come `{icone} {data ultimo aggiornamento} - {modello} ({N})` (modello tagliato a 12 caratteri, N = numero di messaggi); la prima voce è «-- Seleziona --». Senza conversazioni: «💡 Nessuna conversazione salvata». Le icone raccontano il contenuto:

| Icona | Significato |
|---|---|
| 🧠 | La chat è stata condotta con un vault attivo |
| 📚 | Usava una wiki come KB / inclusa nella KB Chat (📚⭐ rilevanza media, 📚⭐⭐ alta) |
| 📁 🟣 🟤 ⬛ | Usava cartella locale / vault Obsidian / LogSeq / Notion |
| 📎 | Contiene allegati |
| 🔒 | Sei fuori casa e la chat contiene dati locali (wiki, cartella, allegati): caricamento protetto. Compare dopo 🧠 |

Due conversazioni possono avere la stessa voce nel menu (stessa data, stesso modello, stesso numero di messaggi): dalla 1.16.1 il menu le tiene distinte e **📂 Carica** e **🗑️ Elimina** agiscono su quella scelta. Nella 1.16.0 vinceva sempre la prima delle due, anche per l'eliminazione.

Selezionata la conversazione, premi **📂 Carica**:
- se sei **fuori casa** (cloud, o dalla 1.16.0 un Remote host su Internet) e la chat contiene dati locali, il caricamento è **bloccato** per privacy («… Questa conversazione contiene dati locali (…). Non può essere caricata con un provider cloud…»); vale anche per una chat con fonti dalla KB Chat, che però non ha l'icona 🔒;
- al caricamento vengono ripristinati messaggi, contatori, impostazioni KB, storico socratico e metadati (la mappa sessione, il conteggio delle domande e i pannelli socratici ripartono da zero);
- **la Knowledge Base non viene ri-indicizzata** (dalla 1.16.3), e **dalla 1.17.0 si mette in uso l'indice della sua sorgente**, se c'è: l'apertura è immediata, il menu «Indice in uso» e il banner passano a quell'indice. Vale per cartelle e vault; per le conversazioni salvate dalla 1.17.0 in poi anche per le wiki (con la conversazione si salva l'indice in uso). Se la sua cartella **non ha un indice**, nel pannello della Knowledge Base compare un avviso: «⚠️ Questa conversazione usava la cartella «A», che non ha un indice. L'indice in uso è «B» (80 documenti | 392 chunks): le risposte cercano lì. Per usare «A» aprila in «➕ Indicizza una sorgente nuova»: l'indicizzazione non parte da sola.» Il riquadro si apre da solo, con il tipo giusto e il percorso già scritto (fino alla 1.16.3 il campo del percorso del vault restava vuoto): basta premere il pulsante. L'avviso resta finché non indicizzi, non scegli un indice dal menu, non apri un'altra conversazione o non premi «🔄 Nuova». Fino alla 1.16.2 l'indice veniva svuotato e rifatto da solo a ogni apertura (con una conferma sopra i 50 file): più di mezzo minuto per 80 note, più di un'ora per un vault grande, e l'indice di un'altra sorgente spariva senza avviso;
- se la conversazione era stata salvata con chunk fuori dall'intervallo di oggi (per esempio 2000), i cursori si fermano al limite (1600): non dà errore. Per le **wiki** salvate prima della 1.17.0 viene riattivata la KB con l'indice in uso: il banner dice di quale sorgente è.

**🗑️ Elimina** chiede conferma («🗑️ Eliminare definitivamente questa conversazione?», con «Verrà tolta anche dalla KB Chat.» se ne faceva parte; **✅ Elimina** / **❌ Annulla**) e poi cancella definitivamente la conversazione dal disco. Dalla **v1.15.4** toglie anche i suoi pezzi dalla **KB Chat**; se la KB Chat non risponde lo dice («⚠️ Conversazione eliminata, ma la KB Chat non ha risposto…») e basta «🔄 Aggiorna KB Chat». ⚠️ Se elimini la conversazione **aperta**, i messaggi restano sullo schermo e l'Auto-save la ricrea al messaggio successivo: dopo l'eliminazione premi «🔄 Nuova». Per le chat eliminate con versioni precedenti, «🔄 Aggiorna KB Chat» toglie ora dalla KB Chat i pezzi delle chat che non esistono più o non sono più incluse.

---

# Capitolo 19 — Esportazione

Sidebar → `### 📤 Export` (attivo appena c'è almeno un messaggio; prima: «💡 Inizia una conversazione per abilitare l'export»).

## 19.1 Esportare la conversazione corrente

1. **Formato Export**: `📝 Markdown (.md)`, `📋 JSON (.json)`, `📄 TXT (.txt)`, `📕 PDF (.pdf)`.
2. **Contenuto**: conversazione completa, oppure ultimi 10 / 20 / 50 messaggi.
3. **Nome file (senza estensione)** — default `conversation_{id}`.
4. **👁️ Anteprima Export** mostra il risultato nell'area principale, con **❌ Chiudi Anteprima** (il PDF non è anteprimabile: «📕 Preview PDF non disponibile…»); **📥 Download** genera il file e fa comparire il bottone di salvataggio **💾 Salva {formato}** (es. «💾 Salva Markdown»).

Contenuto per formato:
- **Markdown**: «# Conversazione LLM» con **Data** (di creazione), **Modello** e **Messaggi**, messaggi con intestazioni `## 👤 Tu - {data ora}` / `## 🤖 AI - {data ora}`, fonti in corsivo, footer «*Generato con DeepAiUG v1.16.0 - …*»;
- **JSON**: struttura completa e rielaborabile (info export + conversazione con id, data di creazione, modello, provider e messaggi integrali);
- **TXT**: testo semplice con `[Tu]` / `[AI]`;
- **PDF**: testo semplice impaginato (richiede `reportlab`): il Markdown non viene interpretato. ⚠️ Senza `reportlab` il bottone non produce niente e non dà errore.

Gli allegati non vengono esportati, solo i loro nomi.

## 19.2 Batch Export — `### 🗂️ Batch Export`

Esporta **tutte** le conversazioni salvate in un colpo solo (la sezione compare con una chat aperta non vuota e almeno una conversazione salvata: «📁 N conversazioni salvate»): scegli il **Formato batch** e premi **📦 Genera ZIP** → «✅ ZIP pronto (N conversazioni, {formato})» → **💾 Download ZIP** (`conversations_batch_{AAAAMMGG_HHMMSS}.zip`, con un file `conversation_{id}.{ext}` per chat). ⚠️ In formato PDF senza `reportlab` lo ZIP esce vuoto.

---

# Capitolo 20 — Privacy: come DeepAiUG protegge i tuoi dati

DeepAiUG applica quattro livelli di protezione quando entrano in gioco provider cloud o connessioni di rete:

## 20.0 Verifica della destinazione reale (novità v1.15.2)

Dalla v1.15.2 un **classificatore URL** (`core/url_validator.py`) verifica dove risolve **davvero** l'host di ogni connessione Local/Remote, indipendentemente dall'etichetta della modalità:

- **Rete fidata** — loopback (`127.x`), rete privata (`10/8`, `172.16/12`, `192.168/16`, e gli altri range che Python considera privati) e range CGNAT/VPN mesh come Tailscale (`100.64.0.0/10`): banner verde "🔒 **Rete fidata** - i dati restano nella tua rete ({host})". ℹ️ Il nome viene risolto solo in IPv4: un indirizzo IPv6 come `[::1]` risulta «non valido»;
- **Host esterno** — l'host risolve a un IP pubblico: banner giallo "⚠️ **Host esterno** - i dati escono dalla tua rete verso {host}";
- **Bloccato** — range link-local `169.254.0.0/16` (endpoint metadati cloud, es. `169.254.169.254`): banner rosso «🔒 **Connessione bloccata** - endpoint metadati cloud»; la connessione è **rifiutata** ovunque (chat, fetch modelli, adapter wiki) come protezione anti-SSRF;
- **URL non valido** — schema non http/https o host non risolvibile: banner informativo.

I banner di connessione riflettono quindi la **destinazione reale** dell'URL, non l'etichetta della modalità: se in "Remote host" inserisci un indirizzo Internet, l'interfaccia te lo segnala. Per i provider cloud il banner è «☁️ **Cloud** - Dati esterni (KB e Upload disabilitati)»; un provider «Custom» su loopback o LAN ha invece «🔒 **Rete fidata** - endpoint «Custom» nella tua rete ({host})». Dalla 1.16.0 la stessa classificazione decide anche i blocchi: «in casa» o «fuori casa» (Cap. 21.4).

## 20.1 Blocco: Knowledge Base + cloud

Con la **Knowledge Base attiva** il passaggio a una destinazione «fuori casa» è **impedito**: «🔒 **Cloud provider bloccato**: Knowledge Base o KB Chat attiva. I tuoi dati locali rimangono privati!» (per un Remote host su Internet «🔒 **host esterno ({host}) bloccato**: …», per un indirizzo non risolvibile «🔒 **destinazione non verificabile ({host}) bloccato**: …»), con l'indicazione «Disattiva Knowledge Base e KB Chat, oppure usa una destinazione in casa (Ollama locale, LAN, Tailscale)», e la connessione torna su Local. Dalla v1.15.2 il blocco copre anche **"📚 Usa KB Chat"** (`use_chat_kb`). Analogamente, fuori casa l'upload di file è disabilitato.

Fino alla 1.15.4 il blocco valeva solo per la modalità «Cloud provider» e un Remote host su Internet riceveva KB e allegati con il solo banner «Host esterno». **Dalla 1.16.0** conta la destinazione reale: un Remote host su IP pubblico si comporta come il cloud (KB, KB Chat, allegati e immagini bloccati), mentre un provider «Custom» su loopback o LAN conta come «in casa» (Capitolo 21.4).

## 20.2 Conferma esplicita: documenti in memoria

Se hai caricato file in chat e poi passi a una destinazione fuori casa, l'interfaccia si blocca sulla pagina **"🔐 Conferma Privacy Richiesta"**, che elenca i file coinvolti e offre tre uscite:

1. **🔄 Reset e usa Cloud** *(consigliato)* — cancella la cronologia e prosegue in sicurezza. Dalla 1.16.1 azzera come **🔄 Nuova** (è la stessa funzione): messaggi, contatori e stima dei token, memoria dei dati tolti, riquadri «👁️ Cosa ha visto il modello», badge, cache e storico socratici, mappa sessione, metadati KB della chat e flag privacy. Nella 1.16.0 azzerava solo messaggi e flag, e la chat nuova poteva mostrare il riquadro della vecchia;
2. **✅ Procedi con Cloud** (riquadro «Procedi comunque») — disponibile solo dopo aver spuntato "Confermo: i documenti non contenevano dati riservati". **Con rizzo-pii attivo nella configurazione** (Cap. 21) diventa **🛡️ Procedi con anonimizzazione**, con la spunta «Ho capito: parte il testo senza i dati personali riconosciuti»; la scelta dipende dalla configurazione, non dal fatto che rizzo-pii risponda in quel momento (se non risponde, l'invio si blocca: Cap. 21.4);
3. **↩️ Torna a Local/Remote** — riporta sempre su «Local (Ollama)».

Ogni nuovo documento caricato azzera un eventuale consenso precedente.

## 20.3 Protezione delle conversazioni salvate

Le chat che contengono dati locali (allegati, KB, vault) sono marcate con 🔒 quando sei fuori casa e **non possono essere caricate** finché resti fuori casa (Cap. 18.2).

⚠️ **Attenzione all'ordine:** se carichi una chat del genere mentre sei in Local/Remote, disattivi la KB e **poi** passi al cloud, non c'è nessun blocco: compare solo un avviso, e al primo messaggio **l'intera cronologia** (comprese le risposte ricavate da documenti locali) viene inviata al provider. La conferma esplicita del 20.2 scatta solo per i file caricati in questa sessione. Per restare privato, apri una **nuova conversazione** prima di passare al cloud.

## 20.4 Cosa è cambiato in v1.15.2 (e cosa devi comunque sapere)

Due dei tre limiti noti documentati per la v1.15.1 sono stati affrontati dall'audit di sicurezza v1.15.2:

- ✅ **RISOLTO** — *"Il toggle 📚 Usa KB Chat non è coperto dal blocco cloud"*: dalla v1.15.2 il blocco cloud copre anche `use_chat_kb`. Con KB Chat attiva il passaggio al cloud è impedito, esattamente come per la KB documentale (vedi 20.1).
- ✅ **MIGLIORATO** — *"Remote host è considerato fidato per definizione"*: ora il classificatore URL (vedi 20.0) verifica l'indirizzo a cui l'host risolve realmente e l'interfaccia ti avvisa con "⚠️ Host esterno" se la destinazione è fuori dalla tua rete; gli endpoint metadati cloud sono bloccati del tutto. Resta tua la decisione finale: l'avviso non impedisce di usare un host esterno.

Limiti ancora validi nella 1.16.0:

- La Mappa Sessione e i bottoni socratici usano il modello corrente: se sei fuori casa, anche quelle richieste vanno al fornitore (con rizzo-pii acceso, a soli segnaposto: Cap. 21.4).
- Una chat caricata e poi usata sul cloud manda tutta la cronologia (vedi 20.3).

Risolto nella 1.16.0: un Remote host su un indirizzo Internet non è più solo avvisato, si comporta come il cloud: la chat semplice funziona, KB, KB Chat, allegati e immagini sono bloccati (Capitolo 21.4).

---

# Capitolo 21 — L'ambiente ibrido: rizzo-pii e Annona (v1.16.0)

> Questo capitolo descrive una funzione della **1.16.0**, provata dal vivo con rizzo-pii vero e OpenAI. È **opzionale e spenta per default**: con la sezione `hybrid:` assente o spenta, DeepAiUG si comporta come la 1.15.4, salvo la regola della destinazione reale (21.4), che vale sempre. Il dettaglio tecnico è in `docs/SPEC_v1.16.0_hybrid.md`.

L'idea: usare un modello cloud senza mandargli i dati personali. Prima che il testo esca di casa, un programma locale toglie nomi, codici fiscali, indirizzi e simili e li sostituisce con **segnaposto** (`[FULLNAME_1]`, `[CF_1]`…). Il cloud risponde usando i segnaposto e DeepAiUG rimette i valori veri **sul tuo computer**, prima di mostrarti la risposta.

## 21.1 I due programmi

- **rizzo-pii** (licenza MIT, https://github.com/Rizzo-AI-Academy/rizzo-pii) — riconosce i dati personali nel testo italiano e li sostituisce con segnaposto. È il pezzo che serve: **l'ambiente ibrido funziona anche solo con rizzo-pii.** DeepAiUG lo chiama su `http://127.0.0.1:5005`.
- **Annona** (licenza Apache-2.0, https://github.com/akaion-ai/annona) — un «kernel» che decide dove può andare ogni passo, secondo una policy, e tiene un **registro** a catena delle decisioni. È **facoltativo**. DeepAiUG lo chiama su `http://127.0.0.1:7070`.

Entrambi sono **programmi separati**: DeepAiUG non li include, non li scarica e non li installa. Li chiama soltanto via HTTP, e solo su loopback (`127.0.0.1` o `localhost`): un indirizzo diverso viene rifiutato quando l'app prova a chiamarli (in chat la domanda resta «⚠️ **Non inviata** — PIINotLocal: …»; nella sezione Annona «configurazione non valida (AnnonaNotLocal)»). Licenze e note sono nel file `NOTICE`.

> Vincenzo Iodice (Gilles) ha un ruolo non retribuito di Technical Advisor in Akaion, che sviluppa Annona. Annona è opzionale e spenta per default; l'ambiente ibrido funziona anche solo con rizzo-pii, che non ha legami con Akaion.

## 21.2 Installarli (a parte)

Si installano **seguendo i loro README**, non con script di DeepAiUG:

- rizzo-pii: il README del suo repository (sopra). Attenzione: le build già pronte di rizzo-pii (AppImage, `.deb`, `.exe`, `.dmg`) e la sua immagine Docker sono rilasciate sotto **AGPL-3.0** (vedi il `NOTICE`); il codice sorgente è MIT.
- Annona: il README del suo repository (sopra), compresa la scrittura della policy.

Prima di accendere l'ambiente ibrido, verifica che il servizio risponda sul suo indirizzo (`/health`). Con `pii.enabled: true` e rizzo-pii spento, verso fuori casa **non parte niente** (21.4). Con la sola Annona accesa in modo `read` (e `pii.enabled: false`) il testo parte **in chiaro**, come senza ibrido.

**Chi aggiorna da una versione precedente** non ha la sezione `hybrid:` nel suo `security_settings.yaml` (lo script di aggiornamento non lo tocca): va aggiunta a mano, come nel Capitolo 4.1, copiando il blocco del 21.3.

## 21.3 La sezione `hybrid:` di `security_settings.yaml`

```yaml
hybrid:
  pii:
    enabled: false                  # rizzo-pii prima del cloud
    url: "http://127.0.0.1:5005"    # solo loopback
    timeout_s: 30
    exclude_tags: []                # tag lasciati in chiaro, es. ["AMOUNT", "DATE"]; nessuno per default
  annona:
    enabled: false
    url: "http://127.0.0.1:7070"    # solo loopback
    mode: "read"                    # read = sola lettura in sidebar; gateway = sperimentale (21.6)
  on_service_down:
    cloud: "block"                  # fisso: altri valori sono un errore
    local: "proceed"                # accetta proceed|block, ma nella 1.16.0 non ha effetto
```

È lo stesso blocco del `security_settings.yaml` del repository (lì con qualche commento in più): chi aggiorna può copiarlo da qui o da lì, in fondo al proprio file.

- File o sezione assente → tutto spento.
- Tipi sbagliati, YAML illeggibile o `on_service_down.cloud` diverso da `block` → **errore esplicito**, mai «spento» in silenzio: il messaggio della chat verso fuori casa non parte («🛡️ Configurazione ibrida non valida, messaggio non inviato: …») finché la configurazione non è corretta. Dalla 1.16.1 il blocco vale per **ogni** chiamata verso fuori casa, con lo stesso messaggio: chat, bottoni socratici, nudge, generazione e rigenerazione della mappa. In casa (Ollama locale, LAN, Tailscale) tutto funziona come prima. Nella 1.16.0 si bloccava solo il messaggio della chat e le altre vie partivano in chiaro.
- L'indirizzo (`url`) non viene controllato quando si legge il file, ma quando l'app chiama il servizio (21.1).
- `on_service_down.local: "block"` è accettato ma nella 1.16.0 non fa nulla: in casa si procede sempre.
- **Dove si anonimizza non si configura**: sempre e solo **fuori casa** (21.4). Una chiave `apply_to` nel file viene ignorata.

## 21.4 «In casa» e «fuori casa»: la destinazione reale

Dalla 1.16.0 i blocchi e l'anonimizzazione guardano **dove va davvero il testo**, non l'etichetta della connessione:

| Destinazione | Esito |
|---|---|
| `Cloud provider` OpenAI, Anthropic, Google | **fuori casa**, sempre |
| Ollama locale, Remote host o cloud «Custom» su loopback, rete privata (LAN) o Tailscale (`100.64.0.0/10`) | **in casa** |
| Remote host, Ollama locale o «Custom» su un **IP pubblico**, indirizzo link-local, nome non risolvibile o URL rotto (anche vuoto) | **fuori casa** (nel dubbio, si blocca) |

**Novità importante, anche con l'ambiente ibrido spento:** un Remote host su un IP pubblico **ora si comporta come il cloud**. Knowledge Base, KB Chat, allegati e immagini verso quell'host sono **bloccati** (prima c'era solo il banner «Host esterno», vedi 20.0 e 20.1). Dialogo privacy, icone 🔒, bordo rosso e titolo seguono la stessa regola.

Che cosa succede in ogni caso:

| Situazione | In casa | Fuori casa |
|---|---|---|
| ambiente ibrido spento | come la 1.15.4 | come la 1.15.4 (con la regola della destinazione reale qui sopra) |
| rizzo-pii acceso e funzionante | il testo parte così com'è | parte **solo il testo con i segnaposto**; la risposta torna con i valori veri |
| rizzo-pii spento, lento o in caricamento | si procede | **si blocca**: «🛡️ rizzo-pii non risponde: il messaggio non è stato inviato fuori dalla tua rete. Avvia rizzo-pii e riprova.» Il testo torna nella casella |
| rizzo-pii in modalità definitiva (senza tabella) | si procede | se nel testo ci sono dati personali si blocca: «🛡️ rizzo-pii è in modalità definitiva (senza tabella): il messaggio non è stato inviato. Riattiva la tabella dei segnaposto nelle impostazioni di rizzo-pii.»; un testo senza dati personali parte |
| rizzo-pii risponde male | si procede | si blocca: «🛡️ rizzo-pii ha risposto con un errore (…)» o «🛡️ Risposta di rizzo-pii non coerente: …» |
| immagine allegata | si procede | **mai fuori casa**: l'upload è già disattivato («📎 Upload file disabilitato per privacy»); se un'immagine arrivasse comunque al guard, si blocca |
| Knowledge Base, KB Chat, allegati | si procede | **restano bloccati** nella 1.16.0, anche con rizzo-pii |
| Annona attivata in modo `read` (accesa o spenta) | si procede; se è giù la sidebar lo dice | si procede come nelle righe sopra (con i segnaposto se rizzo-pii è acceso): Annona non vede i messaggi, e la risposta porta «📒 non registrato in Annona» |
| Annona attivata in modo `gateway` ma giù o senza policy | client di sempre | **si blocca**: «🧭 Annona non risponde o non ha una policy: con il gateway acceso il messaggio non è stato inviato.» |
| `annona.enabled: false` (qualunque `mode`) | client di sempre | il gateway non c'è: valgono le righe di rizzo-pii |
| Annona risponde `held` (gateway) | — | si blocca: «🧭 Annona ha trattenuto il passo (held): {motivo}»; se il passo è annullato, «🧭 Il passo è stato annullato in Annona: nessuna risposta.» |
| gateway acceso: bottoni socratici, nudge, mappa della sessione | client di sempre | con rizzo-pii acceso **passano da rizzo-pii**; con rizzo-pii spento **si bloccano**: «Con il gateway di Annona, questa funzione verso il cloud richiede rizzo-pii» |
| errore del modello (chiave sbagliata, rete, errore del fornitore) | come fuori casa | l'errore **resta visibile in chat** accanto alla domanda, «⚠️ **Non inviata** — …» o «⛔ **Rifiutata** dal fornitore — …», anche ricaricando |
| risposta interrotta a metà | come fuori casa | la parte già arrivata **non si salva**; resta la domanda, di solito segnata «rifiutata» |

In tutti i blocchi: niente verso il fornitore, un messaggio chiaro, nessun testo dell'utente nei log. I blocchi del messaggio della chat compaiono in rosso sopra la casella (e spariscono alla prima interazione successiva, mentre il testo resta: Appendice B); quelli dei bottoni socratici sotto il bottone; quelli della mappa nella sidebar.

## 21.5 Che cosa vedi nella chat

- **Il dialogo privacy**, con rizzo-pii attivo nella configurazione, offre **«🛡️ Procedi con anonimizzazione»** al posto di «✅ Procedi con Cloud» (Cap. 20.2).
- **Il badge** sotto la risposta: «🛡️ N dati tolti prima dell'invio» («1 dato tolto» al singolare; compare anche con 0). Il numero conta i segnaposto diversi in **tutto** il testo partito in quella chiamata (system prompt, cronologia, domanda), non solo nella nuova domanda. Si salva con la conversazione e resta ricaricandola. Con il gateway non c'è; i bottoni socratici non hanno né badge né riquadro.
- **Il riquadro «👁️ Cosa ha visto il modello»**: il testo com'è partito, con i segnaposto (con il gateway, quello che Annona dice di aver mandato). Vale **solo nella sessione corrente**: non si salva, sparisce con «Nuova» e quando carichi una conversazione.
- **Che cosa si salva**: la conversazione salvata contiene, come sempre, la tua domanda e la risposta **con i valori veri**, sul tuo computer; in più solo il numero dei dati tolti. La tabella segnaposto → valore **non si salva mai** (né nei log, né nella KB Chat, né nell'export): vive solo in memoria, per la sessione, e serve a togliere sempre con lo stesso segnaposto i valori già visti (21.7).
- **La sezione «🧭 Annona»** della sidebar (se Annona è attivata): un expander chiuso, «🧭 Annona — sola lettura» o «🧭 Annona — gateway (sperimentale)». Dentro: «🧭 Annona attiva — N regole, N substrati, N decisioni (N held)», le ultime 8 decisioni del registro (numero, classe, esito, → substrato, motivo: mai il testo) e la verifica della catena. Si aggiorna al massimo ogni 20 secondi o con «🔄 Aggiorna». Se Annona è giù la sezione lo dice: in modo `read` «L'app procede: gli invii non vengono registrati in Annona.»; in modo `gateway` «Con il gateway acceso, verso fuori casa non parte niente finché Annona non risponde.»

## 21.6 Il gateway di Annona (sperimentale)

Con `annona.enabled: true` e `annona.mode: "gateway"`, per le destinazioni **fuori casa** non è DeepAiUG a chiamare il modello: manda la domanda ad Annona, che decide, redige secondo la sua policy, chiama il modello e registra il passo. In pagina compare l'avviso «🧭 **Gateway Annona — SPERIMENTALE.** Verso fuori casa decide, redige, chiama il modello e registra Annona. Si perde: …», durante la chiamata la bolla dice «🧭 Gateway Annona — sperimentale» e la risposta porta «🧭 via Annona (sperimentale) · classe · esito · substrato · registrato in Annona».

Che cosa si perde:

- **lo streaming**: la risposta arriva tutta insieme;
- **la scelta del modello**: la fa la policy di Annona, non la sidebar (il modello salvato è `annona:<substrato>`, o `annona:?` se Annona non lo dice; il provider «Annona gateway (sperimentale)»);
- **le chiavi**: quelle dei fornitori stanno nella policy di Annona, non in DeepAiUG. ℹ️ Con «Cloud provider» la sidebar chiede comunque una chiave e un modello («❌ Inserisci API key!»), che il gateway non usa.

Da sapere:

- la domanda arriva ad Annona **in chiaro**, su loopback, insieme al system prompt e alla cronologia: la redazione la fa Annona secondo la sua policy, non rizzo-pii (timeout della chiamata: 180 s);
- se Annona è giù, senza policy, in errore, o trattiene il passo (`held`), **non parte niente** e la domanda resta in chat segnata «non inviata»;
- bottoni socratici, nudge e mappa della sessione **non passano da Annona**: con rizzo-pii acceso passano da rizzo-pii, con rizzo-pii spento si bloccano (21.4);
- in casa il gateway non si usa: resta il client di sempre;
- **Annona 0.1.3 offre sempre gli strumenti al modello** (per esempio `explorer`): `/api/kernel/ask` non ha un campo per toglierli, e anche il profilo `read-nothing` li nega senza toglierli. Un modello piccolo (nella prova `llama3.2:3b`) può tentare uno strumento invece di rispondere: Annona lo trattiene e il testo resta vuoto. La domanda resta in chat con l'avviso **«🧭 Senza risposta»**, che dice quale strumento il modello ha tentato (solo il nome, mai percorsi). Rimedi: un modello più capace nella policy di Annona, oppure la strada senza gateway (rizzo-pii con il client dell'Interface).
- **Il registro di Annona 0.1.3 può contenere dati della domanda.** Quando il modello tenta uno strumento, Annona registra la chiamata trattenuta con i suoi argomenti: i **percorsi di file inventati dal modello** finiscono **in chiaro** nel registro, e il modello li costruisce spesso con parole della domanda (nomi, luoghi, aziende). DeepAiUG non li mostra (la sidebar dà solo il nome dello strumento), ma chi può leggere i file di Annona li vede. È lo stesso rimedio del punto sopra; vale anche il limite generale «Annona scrive il testo del passo in chiaro nel suo log» (21.7).

## 21.7 Limiti onesti

- **Pseudonimizzato non è anonimo** (GDPR): la tabella dei valori veri esiste, sul tuo computer, **in memoria per tutta la sessione**: si azzera con «Nuova», quando carichi una conversazione e quando chiudi o ricarichi la scheda del browser. Non va mai su disco. Dalla 1.16.1 la azzera anche «🔄 Reset e usa Cloud» del dialogo privacy (Cap. 20.2).
- **Il contesto si perde**: il modello cloud vede `[FULLNAME_1]` e non sa se è un cliente o un fornitore. Dentro la sessione un valore già tolto riprende sempre lo stesso segnaposto, anche quando rizzo-pii non lo riconoscerebbe più (es. «**Paolo**» in grassetto nel testo del modello, rimandato da «Limiti»). Vale solo per le forme che rizzo-pii ha già tolto così come sono: un diminutivo o un nome storpiato che rizzo-pii non riconosce esce in chiaro.
- **rizzo-pii lavora bene sul testo italiano, non su codice o testo tecnico**: lì toglie troppo, in modo prudente. Una domanda con codice incollato può tornare piena di segnaposto.
- **Importi, date e URL** vengono tolti per default: in una domanda tecnica il modello perde informazioni utili. Chi vuole li lascia in chiaro con `exclude_tags` (es. `["AMOUNT", "DATE"]`).
- **Annona scrive il testo del passo in chiaro nel suo log**: con il gateway, chi ha accesso al computer vede quei file.
- **Le prestazioni**: rizzo-pii gira sul processore e a ogni turno anonimizza di nuovo tutta la cronologia. Con conversazioni lunghe può essere lento.
- **Knowledge Base e allegati verso il cloud restano bloccati** nella 1.16.0: lo sblocco si valuterà dopo aver misurato rizzo-pii sui documenti veri.

Dalla prova dal vivo (06/11/2026, rizzo-pii vero e OpenAI):

- **Le date spezzate**: «12 novembre» può diventare due segnaposto, e il modello può leggerli come giorno e ora («il 12 alle novembre»). Se la data serve, lasciala in chiaro con `exclude_tags: ["DATE"]` o rileggi la risposta.
- **La seconda passata**: un bottone come «Limiti» manda di nuovo al cloud il testo scritto dal modello, ripristinato. rizzo-pii lo anonimizza di nuovo, ma il modello può aver scritto i dati in forme che rizzo-pii non riconosce (nella prova una data storpiata è uscita in chiaro).
- **I log del fornitore**: il fornitore cloud conserva nei suoi log la domanda e la risposta; con rizzo-pii acceso sono a soli segnaposto.
- **I segnaposto spiegati al modello**: senza istruzioni il modello li commentava («l'uso di segnaposto, ad esempio Mario Rossi»). Dalla 1.16.0 il system prompt ha una riga che gli dice di usarli così come sono; resta un'istruzione, non una garanzia.

---

# Appendice A — Tabella dei limiti e valori predefiniti

| Parametro | Valore | Regolabile da UI |
|---|---|---|
| Dimensione massima file allegato | 200 MB (limite di Streamlit; i «10 MB» del testo d'aiuto non sono controllati) | No |
| Troncamento testo documento | 50.000 caratteri | No |
| Formati upload | pdf, txt, md, docx, png, jpg, jpeg, gif, webp | No |
| Temperature | 0.7 (0.0–2.0) | Sì |
| Max messaggi in contesto | 50 (10–100) | Sì |
| Ragionamento del modello | Spento (Spento, Basso, Medio, Alto); solo Local e Remote host | Sì |
| La riga «Il server potrebbe stare caricando il modello…» accanto ai pallini | dopo 10 secondi senza risposta; solo Local e Remote host (dalla 1.21.0) | No |
| Timeout della domanda a Ollama «il modello accetta le immagini?» (`/api/show`) | 5 s, una richiesta per server e modello (dalla 1.21.0); dalla 1.22.0 solo per un Ollama che nell'elenco non lo dice | No |
| Timeout dell'elenco dei modelli di «Local (Ollama)» via HTTP | 5 s, poi il ripiego su `ollama list` (dalla 1.22.0) | No |
| Timeout della domanda «che cosa c'è in memoria?» | 5 s per il server scelto, 3 s per l'altra voce della stessa macchina; solo con un pulsante (dalla 1.22.0) | No |
| Timeout di «Scarica dalla memoria» | 15 s (dalla 1.22.0) | No |
| Chunk size RAG | 1200 caratteri (400–1600, passi di 100); fino alla 1.16.2: 1000 (200–3000) | Sì |
| Chunk overlap RAG | 200 caratteri (0–400, passi di 50); fino alla 1.16.2: 0–500 | Sì |
| Chunk KB Chat | 1000 / overlap 200 | No |
| Documenti per query (top-k) | 5 (1–15); fino alla 1.16.2: 1–10 | Sì |
| Lunghezza massima letta dall'embedder | 512 token per chunk con `multilingual-e5-small` (letta dal modello) | No |
| Modello embedding | `intfloat/multilingual-e5-small` (384 dim) | Solo via env `DEEPAIUG_EMBEDDING_MODEL` |
| Boost rilevanza KB Chat | 1.0 / 1.15 / 1.30 | Indiretto (livello di rilevanza) |
| Soglia nudge Mappa Sessione | 5 domande | No |
| Visibilità mappa (modalità progressiva) | dopo 4 domande | No |
| Minimo domande per generare la mappa | 2 | No |
| Blocco di embedding e scrittura in ChromaDB | 32 chunk (dalla 1.16.3; prima 500) | No |
| Gruppo di file nella scrittura di cartelle e vault | circa 320 chunk (dalla 1.18.0): dentro il gruppo i chunk si ordinano per lunghezza | No |
| «Aggiorna» chiede conferma | se più della metà dei file dell'indice non si trova più nella cartella (dalla 1.18.0) | No |
| Tempo misurato usato per la stima | solo se i chunk ricalcolati sono almeno 20 | No |
| Stima prima di indicizzare una cartella | chunk × secondi a chunk (dall'ultima indicizzazione, o 0,15 s per un chunk pieno) | No |
| Timeout `ollama list` / elenco dei modelli remoti (`/api/tags`, `/v1/models`) | 5 s / 10 s per richiesta (dalla 1.20.0 è il `connection_timeout` di `remote_servers.yaml`) | No / Sì (YAML) |
| Pausa tra richieste wiki | 0,5 s | Sì (YAML) |
| Timeout / batch wiki | 30 s / 50 | Sì (YAML) |
| Esplorazioni socratiche in sidebar | ultime 10 | No |
| Porta web | 8501 (default Streamlit) | Sì (opzioni Streamlit) |
| rizzo-pii: indirizzo / timeout | `http://127.0.0.1:5005` / 30 s | Sì (YAML `hybrid:`) |
| Annona: indirizzo | `http://127.0.0.1:7070` | Sì (YAML `hybrid:`) |
| Annona: timeout lettura / gateway | 3 s / 180 s | No |
| Annona: aggiornamento sezione / decisioni mostrate | al massimo ogni 20 s / ultime 8 | No |

# Appendice B — Risoluzione dei problemi

| Sintomo | Causa probabile | Rimedio |
|---|---|---|
| «❌ Scegli un modello: premi «🔄 Aggiorna modelli» o scrivi il nome.» (dalla 1.20.0) | Con un Remote host, nessun modello scelto dal menu e campo «Modello» vuoto | Premere «🔄 Aggiorna modelli» e scegliere dal menu, oppure scrivere il nome nel campo «Modello» (Cap. 12.2). La domanda è rimasta nella casella |
| "❌ Seleziona un modello!" | Nessun modello rilevato/scelto | Premere 🔄 Aggiorna; verificare `ollama list`; installare un modello (`ollama pull llama3.2:3b`) |
| Nessun modello locale trovato | Ollama spento | Avviare Ollama (`ollama serve`); il launcher lo fa automaticamente |
| "⚠️ Nessun server configurato in remote_servers.yaml" | YAML mancante/vuoto | Il sistemista deve configurare `remote_servers.yaml` (Cap. 6.3) |
| «Elenco dei modelli non disponibile: …» sotto «🔄 Aggiorna modelli» (dalla 1.20.0) | Il Remote host non ha dato l'elenco: la riga dice se è spento, se l'indirizzo è sbagliato, se la chiave è rifiutata | Controllare indirizzo e porta (11434 per Ollama, 8080 per `llama-server`), che il server sia acceso, la chiave; oppure scrivere il nome del modello a mano (Cap. 12.2) |
| «⛔ **Rifiutata** dal fornitore — … model '…' not found» con un Remote host | Il nome scritto a mano nel campo «Modello» non è fra quelli del server (per esempio un nome di Ollama verso un `llama-server`) | Premere «🔄 Aggiorna modelli» e scegliere dal menu (Cap. 12.2) |
| Nel riquadro «💾 In memoria sul server»: «⚠️ Stato non disponibile: …» (dalla 1.22.0) | Il server non ha detto che cosa ha in memoria: la riga dice se è spento, lento, se chiede o rifiuta la chiave, se l'indirizzo è bloccato | Controllare che il server sia acceso e la chiave; poi «🔄 Aggiorna stato» (Cap. 12.5) |
| «⚠️ `…` non scaricato: …» dopo «Scarica dalla memoria» (dalla 1.22.0) | Lo sgancio non è riuscito: la riga dice perché (server spento, chiave, un server che non conosce il comando) | Il modello resta in memoria finché il server non lo scarica da solo (Cap. 12.5) |
| «⚠️ Il server ha accettato il comando, ma `…` risulta ancora in memoria» (dalla 1.22.0) | Il server ha detto sì ma dopo tre letture il modello è ancora lì (può stare rispondendo a qualcuno) | Premere «🔄 Aggiorna stato» dopo qualche secondo (Cap. 12.5) |
| Il riquadro dice «Nessun modello in memoria» ma ho appena fatto una domanda (dalla 1.22.0) | Lo stato non è in diretta: è quello dell'ora scritta in fondo al riquadro | Premere «🔄 Aggiorna stato» (Cap. 12.5) |
| I tre pallini restano a lungo alla prima domanda verso un `llama-server` o un Ollama; dalla 1.21.0, dopo dieci secondi, accanto compare «Il server potrebbe stare caricando il modello…» | Il server sta caricando il modello (primo uso, o dopo che è stato fermo). La riga compare anche se l'attesa ha un altro motivo (un modello che ragiona a lungo, un server occupato) | Aspettare: la domanda non va persa. Le domande dopo partono subito (Cap. 12.2) |
| «🔒 **Cloud provider bloccato**: Knowledge Base o KB Chat attiva…» (o «🔒 host esterno (…) bloccato…») | Comportamento voluto: KB o KB Chat con una destinazione fuori casa | Disattivare la KB documentale e/o «📚 Usa KB Chat», o restare in casa (Local, Remote in LAN/Tailscale) |
| «🧮 Il modello degli embedding `…` non si carica (…)» | `sentence-transformers` mancante, download o cache del modello rotti, rete al primo uso, memoria | Leggere il motivo fra parentesi (e il terminale); installare la dipendenza o ripristinare la cache HuggingFace. Le KB non si toccano: tornato il modello (dopo un minuto, o al riavvio) funzionano come prima |
| "🔤 Embedding: ChromaDB default (MiniLM-L6, EN)" | Indice creato dalla 1.16.0 o prima mentre il modello e5 non si caricava | Re-indicizzare: con il modello e5 di nuovo a posto quella collection viene svuotata alla prima apertura (Cap. 9.3) |
| KB svuotata dopo aggiornamento a v1.15.x | Migrazione automatica per cambio modello embedding | Ri-indicizzare le sorgenti e premere 🔄 Aggiorna KB Chat |
| "⚠️ Storage: Memoria (temporaneo)" | ChromaDB non installato | Installare `chromadb`; senza, l'indice si perde alla chiusura |
| KB documentale e KB Chat svuotate senza aggiornamenti | Nella 1.16.0: il modello e5 non si era caricato e il fallback cambiava il tag (corretto nella 1.16.1, Cap. 9.3) | Re-indicizzare le sorgenti e premere 🔄 Aggiorna KB Chat |
| Nella KB ci sono file di `.obsidian/`, `templates/`, `.trash/`, `logseq/bak/` | Indice creato con la 1.16.0 o prima, quando le esclusioni valevano solo per il conteggio | Re-indicizzare il vault (Cap. 14.2) |
| Nelle risposte compaiono file di cartelle nascoste (`.claude/`, `.strumenti/`) | Indice fatto prima della 1.19.0, quando i nascosti entravano | «🔄 Aggiorna»: li toglie e lo dice nel riepilogo, senza rifare l'indice (Cap. 14.4) |
| Nelle risposte compaiono file di una cartella che non c'entra (`_demo/`, `Excalidraw/`) | La cartella non è fra quelle escluse | «📂 Cartelle escluse»: aggiungila, «💾 Salva», poi «🔄 Aggiorna» (Cap. 14.4) |
| «❌ Cartelle escluse da correggere: …» | Nel campo c'è un percorso assoluto, `..`, una riga vuota in mezzo, un doppione o un carattere jolly | Scrivi il nome della cartella, o il percorso a partire dalla sorgente, uno per riga (Cap. 14.2) |
| «0 documenti» nel banner KB dopo un riavvio, con i chunk giusti | Versione 1.16.2 o precedente: il numero di documenti era tenuto in memoria | L'indice c'è e funziona: non serve re-indicizzare. Dalla 1.16.3 il numero è giusto anche dopo un riavvio |
| Nel banner «sorgente non registrata», «data dell'indice: non registrato» | Indice costruito prima della 1.16.3 | Funziona lo stesso. Nel menu è «📦 indice precedente (sorgente non registrata)». Per avere i dati, indicizza la sua cartella da «➕ Indicizza una sorgente nuova» e poi cancella quello vecchio |
| «✂️ N chunk su M superano il limite dell'embedder» | Indice fatto con chunk lunghi (per esempio 2000): la coda di quei chunk non entra nella ricerca | Re-indicizzare con chunk da 1200 (il predefinito) |
| Aprendo una conversazione: «⚠️ Questa conversazione usava la cartella «A», che non ha un indice…» | La cartella della conversazione non è mai stata indicizzata, oppure il suo indice è stato cancellato, o la cartella è stata spostata | Le risposte cercano nell'indice in uso («B»). Per usare «A», il riquadro «➕ Indicizza una sorgente nuova» è già aperto con il percorso scritto: premi il pulsante. Non parte da sola |
| Nel menu «Indice in uso» una riga finisce con «· da rifare» | Indice fatto con un altro modello degli embedding (dalla 1.17.0 non viene più azzerato) | Sceglilo e premi ♻️ Rifai, oppure 🗑️ Cancella se non serve più |
| «ℹ️ L'indice che era in uso non c'è più…» oppure «…è stato rifatto da un'altra scheda» | Un'altra scheda del browser ha cancellato o rifatto quell'indice | Niente: l'app ha già riletto l'elenco. Controlla nel menu quale indice è in uso |
| ♻️ Rifai risponde «La cartella … non c'è più» | La cartella è stata spostata o rinominata, o il disco non è collegato | L'indice si può ancora interrogare. Per rifarlo indicizza la cartella nel posto nuovo (diventa un indice nuovo) e cancella quello vecchio |
| `knowledge_base/vectorstore/` occupa molto più spazio degli indici che ci sono | Fino alla 1.18.0 ogni indice rifatto o cancellato lasciava sul disco la sua cartella | Dalla 1.18.1: «🧹 Libera spazio» nel pannello della Knowledge Base (Cap. 14.4). `chroma.sqlite3` non rimpicciolisce (Cap. 14.5) |
| La riga «🗂️ Sul disco: …» c'è ma il pulsante «🧹 Libera spazio» no | C'è un'indicizzazione in corso o rimasta a metà | Lasciala finire, oppure «▶️ Riprendi» o «🗑️ Butta via»; poi il pulsante compare |
| Dopo «Rifai» o «Cancella» lo spazio non è tornato subito | ChromaDB tiene aperti i file dell'indice tolto finché l'app è accesa | Chiudi e riavvia l'app; su Windows, dopo il riavvio, «🧹 Libera spazio» (Cap. 14.5) |
| Dopo l'aggiornamento alla 1.17.0 non so se devo rifare l'indice | — | No: l'indice di prima si adotta e compare nel menu (Cap. 9.1) |
| Dopo l'aggiornamento alla 1.18.0 non so se devo rifare l'indice | — | Se è stato fatto con la 1.17.0, no: si aggiorna così com'è. Se è più vecchio (adottato dalla 1.16.3 o da prima), una volta sì: «Aggiorna» lo dice e propone «Rifai» |
| 🔄 Aggiorna risponde «va rifatto una volta» | Indice costruito prima della 1.17.0: nei chunk mancano i dati dei file | Conferma «✅ Rifai» qui sotto. Dopo, «Aggiorna» funziona |
| 🔄 Aggiorna risponde «non si può aggiornare a pezzi» | Dimensione dei chunk, modello degli embedding, estensioni o sottocartelle non sono più quelli dell'indice (dalla 1.19.0 le cartelle escluse non contano più) | Conferma «✅ Rifai» |
| 🔄 Aggiorna risponde «La cartella … non si vede. Non ho tolto niente» | Cartella spostata o rinominata, o disco non collegato | Collega il disco e riprova. Se la cartella è stata spostata, indicizzala nel posto nuovo (è una sorgente nuova) e cancella l'indice vecchio |
| 🔄 Aggiorna chiede «Li tolgo dall'indice?» | Più della metà dei file dell'indice non si trova più | Se li hai tolti davvero, «✅ Toglili e aggiorna». Se il disco non è collegato o la cartella è vuota per sbaglio, «❌ Annulla» |
| Ho cambiato una nota ma «Aggiorna» dice «Niente da aggiornare» | Il file ha la stessa dimensione e la stessa data di prima (raro) | Salvalo di nuovo, o «♻️ Rifai» |
| Ho cambiato le note ma le risposte sono quelle di prima | Niente si aggiorna da solo | Premi «🔄 Aggiorna» |
| «⏸️ Indicizzazione di «…» interrotta: N file su M» | L'app è stata chiusa, o c'è stato un errore, o hai premuto altro mentre indicizzava | «▶️ Riprendi» continua da dove era; «🗑️ Butta via» toglie il lavoro a metà. L'indice di prima, se c'era, è in uso |
| ▶️ Riprendi risponde «non si può riprendere» | Il modello degli embedding o i parametri non sono più quelli di quando era cominciata | «🗑️ Butta via», poi indicizza di nuovo |
| «⚠️ L'ultimo aggiornamento è rimasto a metà» | Un «Aggiorna» è stato interrotto | L'indice si interroga. Premi «🔄 Aggiorna»: finisce il lavoro |
| Non trovo «🔄 Aggiorna» per l'indice di una wiki | Per le wiki non c'è | «♻️ Rifai» |
| Cerco la riga «l'indice di «X» verrà sostituito» | Era della 1.16.3 | Dalla 1.17.0 indicizzare una sorgente non sostituisce l'indice di un'altra: la riga non c'è più |
| Chunk enormemente numerosi, indicizzazione lunghissima | Overlap uguale o maggiore della dimensione del chunk | Tenere l'overlap sotto la dimensione del chunk (Cap. 9.2) |
| CPU al 100% durante l'indicizzazione | Normale: embedding in CPU | Attendere; non chiudere l'app |
| Le immagini allegate vengono ignorate | Dalla 1.21.0 lo dice l'avviso: o il server dice che il modello non le accetta («lo dice il server»), o il server non lo dice e il nome non è fra quelli riconosciuti; oppure la destinazione è fuori casa | Scegliere un modello che accetta le immagini. Se il server era spento, o è un `llama-server` a cui non hai chiesto l'elenco, premere «🔄 Aggiorna modelli» e ricaricare l'immagine (Cap. 13.1) |
| I file allegati prima ricompaiono nel messaggio dopo | Il riquadro allegati non si svuota da solo, né dopo l'invio né con «🔄 Nuova» | Togliere i file con la ✕ o ricaricare la pagina |
| «⚠️ **Non inviata** — …» sotto una domanda | L'invio è fallito (chiave, rete, fornitore, pacchetto Anthropic/Google mancante) | Leggere il tipo d'errore; correggere e reinviare. La domanda segnata non viene rimandata al modello |
| Il messaggio rosso del blocco («🛡️ rizzo-pii non risponde…», «❌ Inserisci API key!»…) sparisce appena tocchi la sidebar, mentre il testo resta nella casella | **Limite noto della 1.16.0**: l'avviso si mostra per un solo giro della pagina | Il testo non è partito: correggere la causa e premere di nuovo «🚀 Invia». La correzione è prevista in una 1.16.x |
| «🛡️ rizzo-pii non risponde: il messaggio non è stato inviato fuori dalla tua rete…» | rizzo-pii spento, lento o in caricamento, con `pii.enabled: true` | Avviare rizzo-pii e verificare `/health` (Cap. 21.2); il testo è rimasto nella casella |
| «🛡️ rizzo-pii è in modalità definitiva (senza tabella)…» | rizzo-pii configurato senza tabella dei segnaposto | Riattivare la tabella nelle impostazioni di rizzo-pii |
| «🛡️ Configurazione ibrida non valida, messaggio non inviato: …» | Sezione `hybrid:` scritta male (tipi, rientri, `on_service_down.cloud`) | Correggere il blocco come nel Cap. 21.3. Finché è sbagliato, verso fuori casa non parte niente (chat, bottoni socratici, nudge, mappa); in casa si lavora come sempre |
| «⚠️ **Non inviata** — PIINotLocal…» / «configurazione non valida (AnnonaNotLocal)» | `url` di rizzo-pii o Annona non di loopback | Usare `http://127.0.0.1:…` (Cap. 21.1) |
| «🧭 Annona non risponde o non ha una policy…» / «🧭 Annona ha trattenuto il passo (held)…» | Gateway acceso e Annona giù, senza policy, o passo trattenuto | Avviare Annona, controllare la policy, o tornare a `mode: "read"` |
| Risposte lente (decine di secondi) da Ollama locale o dal Remote host | Il modello ragiona prima di rispondere (Qwen 3.6, Gemma 4, gpt-oss…) | «🧠 Ragionamento del modello» su Spento (Cap. 12.4) |
| «🧠 **Senza risposta** — il modello ha ragionato senza arrivare a una risposta…» | Con il ragionamento acceso il modello ha finito i token prima di rispondere | Riprovare con il ragionamento Spento o una domanda più semplice (Cap. 12.4) |
| «🧭 **Senza risposta** — …» | Gateway: il modello ha tentato uno strumento e Annona l'ha fermato (Annona 0.1.3) | Modello più capace nella policy di Annona, o strada senza gateway (Cap. 21.6) |
| Con l'ambiente ibrido acceso aggiornando dalla 1.15.x non succede niente | La sezione `hybrid:` non c'è: l'updater preserva `security_settings.yaml` | Aggiungerla a mano (Cap. 4.1, 21.3) |
| Su Windows l'installer si ferma al download di Python o di Ollama | Nella 1.16.0 la cartella `%USERPROFILE%\DeepAiUG` si creava dopo quei download (corretto nella 1.16.1, Cap. 3.3) | Usare l'installer della 1.16.1, o creare a mano la cartella e rilanciarlo |
| "❌ Pacchetto `mwclient` non installato" | Dipendenza wiki mancante | `pip install mwclient` (o `dokuwiki`) nel venv |
| PDF non esportabile | `reportlab` mancante | `pip install reportlab` nel venv |
| Verifica generale dell'installazione | — | Eseguire `installer/check_deepaiug.sh` |

# Appendice C — Glossario

| Termine | Definizione |
|---|---|
| **Ollama** | Runtime open source per eseguire LLM in locale; espone un'API compatibile OpenAI sulla porta 11434 |
| **RAG** (Retrieval-Augmented Generation) | Tecnica che recupera passaggi pertinenti dai tuoi documenti e li fornisce al modello come contesto |
| **Chunk** | Frammento di documento (qui: ~1200 caratteri) indicizzato singolarmente |
| **Embedding** | Rappresentazione numerica del testo che consente la ricerca per somiglianza di significato |
| **Aggiorna / Rifai** | «Aggiorna» ricalcola solo i file nuovi o cambiati di una cartella o di un vault (dalla 1.18.0); «Rifai» ricostruisce tutto l'indice |
| **Impronta** (di un file) | Un numero ricavato dal contenuto del file: se il contenuto non cambia, non cambia. Serve a capire se un file è cambiato davvero o è stato solo toccato |
| **Raccolta provvisoria** | La collection `….tmp` in cui si costruisce un indice: prende il posto di quello vecchio solo quando è completa; se resta a metà si riprende |
| **ChromaDB** | Database vettoriale usato per memorizzare gli embedding su disco |
| **Vault** | Raccolta di note personali (Obsidian, LogSeq, export Notion) indicizzabile come KB |
| **KB Chat / KB epistemica** | Le conversazioni salvate e marcate come rilevanti, usate come memoria consultabile |
| **Bottoni socratici** | I 5 strumenti di analisi critica (Alternative, Assunzioni, Limiti, Confuta, Rifletti) |
| **Frame / sovrascopo** | La cornice interpretativa implicita costruita dalle domande di una sessione; resa visibile dalla Mappa Sessione |
| **Nudge** | L'invito non invasivo che propone la Mappa Sessione dopo 5 domande |
| **Top-k** | Numero di passaggi recuperati dalla KB per ogni domanda (default 5) |
| **System Prompt** | Istruzioni permanenti date al modello all'inizio di ogni scambio |
| **Temperature** | Parametro che regola la variabilità delle risposte del modello |
| **rizzo-pii** | Programma locale e separato che sostituisce i dati personali con segnaposto prima del cloud (v1.16.0, Capitolo 21) |
| **Segnaposto** | Etichetta come `[FULLNAME_1]` al posto di un dato personale; il valore vero resta sul computer |
| **Annona** | Kernel locale e separato, facoltativo, che decide dove può andare un passo e ne tiene il registro (v1.16.0, Capitolo 21) |
| **In casa / fuori casa** | La destinazione reale del testo: loopback, LAN e Tailscale sono in casa; cloud, IP pubblici e indirizzi non verificabili fuori casa (Capitolo 21.4) |
| **Gateway (Annona)** | Modo sperimentale in cui è Annona, non DeepAiUG, a chiamare il modello fuori casa (Capitolo 21.6) |
| **Destinazione reale** | Dove risolve davvero l'indirizzo di una connessione, indipendentemente dall'etichetta (Capitolo 20.0) |

---

*Manuale generato dall'analisi del codice sorgente DeepAiUG v1.15.2 — 2026-07-13; aggiornato alla v1.15.4 il 2026-11-06 dopo l'audit `docs/AUDIT_pre_v1.16.0.md`; aggiornato alla v1.16.0 (Capitolo 21, ambiente ibrido) il 2026-11-06; rivisto per intero contro il codice della v1.16.0 il 2026-11-08.*
