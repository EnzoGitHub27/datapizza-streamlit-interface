# Un llama-server a più modelli, da usare con «Remote host»

Due file di esempio per accendere, su una macchina della rete di casa, un `llama-server` (llama.cpp) che serve più modelli GGUF: il preset e il servizio di systemd. Sono quelli in uso su una Dell Precision 5820 con Ubuntu e una NVIDIA Quadro P6000 da 24 GB, provati il 9 dicembre 2026 con la DeepAiUG Interface 1.20.0.

Non è un installatore: i percorsi e il nome dell'utente sono quelli di quella macchina, e vanno cambiati con i tuoi.

## A che cosa serve

Dalla 1.20.0 «Remote host» trova i modelli anche su un server che non è Ollama. Un `llama-server` avviato senza un modello sulla riga di comando elenca i GGUF che trova nella cache di Hugging Face e carica quello che gli chiedi alla prima domanda. Nella Interface basta una voce in `remote_servers.yaml` con l'indirizzo della macchina e la porta 8080: «🔄 Aggiorna modelli» riempie il menu.

Qui il `llama-server` è quello che Unsloth Studio installa in `~/.unsloth/llama.cpp/`, e i modelli sono i GGUF scaricati con Unsloth Studio.

## I due file

**`preset.ini`** dice al server come trattare i modelli.

- La sezione `[*]` vale per tutti: contesto di 32.768 token (`c`), una richiesta alla volta (`parallel`), e il modello che lascia la scheda video dopo 5 minuti che è fermo (`sleep-idle-seconds = 300`).
- Le sezioni con il nome di un modello aggiungono le sue opzioni: qui la generazione più veloce con l'MTP (`spec-type = draft-mtp`) per Gemma 4 e Qwen4.
- Un modello che non ha una sezione sua compare lo stesso nell'elenco, con le opzioni di `[*]`.

**`llama-unsloth.service`** avvia il server all'accensione della macchina.

- `User` e `Group`: l'utente che ha scaricato i modelli.
- `ExecStart`: il percorso del `llama-server`, la porta (`8080`), un modello alla volta sulla scheda (`--models-max 1`) e il percorso del preset. `--host 0.0.0.0` lo fa rispondere a tutta la rete, non solo alla macchina stessa.
- `Environment`: su quella macchina il `llama-server` non trovava da solo le librerie CUDA, e senza questa riga girava sul processore (2,5 token al secondo). Su un'altra macchina (un MSI EdgeXpert) le ha trovate da solo e la riga non è servita.

## Per accenderlo

Dopo aver cambiato nei due file l'utente e i percorsi, e aver messo il preset dove dice `ExecStart`, dal terminale della macchina, un comando alla volta:

```bash
sudo cp llama-unsloth.service /etc/systemd/system/
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now llama-unsloth
```

```bash
sudo ufw allow from 192.168.1.0/24 to any port 8080 proto tcp
```

Il terzo apre la porta 8080 nel firewall solo alla rete di casa: `192.168.1.0/24` è quella dell'esempio, metti la tua.

Per controllare, da un altro computer della rete (con l'indirizzo della tua macchina):

```bash
curl -s http://192.168.1.21:8080/v1/models
```

Deve rispondere con l'elenco dei modelli.

## Nella Interface

In `remote_servers.yaml` una voce con l'indirizzo della macchina e `port: 8080` (c'è già un esempio: «Unsloth · Precision P6000»). Poi «⚙️ Configurazione» → «Remote host» → scegli la voce → «🔄 Aggiorna modelli».

## Da sapere

- **Senza chiave, chi è nella rete può usare il server.** Questo esempio non mette una chiave: chiunque sia collegato alla stessa rete può fare domande ai modelli, caricarli e toglierli dal server. Per questo la porta si apre solo alla rete di casa.
- **Il modello lascia la scheda dopo 5 minuti fermo.** Su quella macchina la scheda torna libera per altri programmi (per esempio Ollama), e la domanda dopo riparte in circa 6 secondi. Quando il modello va caricato da capo, la prima risposta si fa aspettare di più: dalla Interface, tra 8 e 18 secondi nelle nostre prove.
- **Un modello alla volta.** Chiedendo un altro modello, quello di prima viene scaricato.
- **Le velocità misurate su quella macchina** (una domanda, 300 token al massimo, il secondo giro; prove di funzionamento, non medie): Gemma 4 12B a 45 token al secondo con l'MTP (22 senza), Inkling 2 Mini a 34, Qwen4 35B-A3B a 49.
- **Che cosa non abbiamo provato:** altre versioni di llama.cpp, un firewall diverso da `ufw`, un server con la chiave.
