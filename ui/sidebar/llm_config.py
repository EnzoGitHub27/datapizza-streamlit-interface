# ui/sidebar/llm_config.py
# DeepAiUG v1.12.0 - Sidebar: Configurazione LLM
# ============================================================================
# 🆕 v1.5.0: Aggiunto controllo privacy per passaggio a Cloud con documenti
# 🆕 v1.8.0: Aggiunto toggle modalità socratica
# 🆕 v1.12.0: container parameter per supporto st.expander
# ============================================================================

import streamlit as st
from typing import Tuple, Optional

from config import CLOUD_PROVIDERS, SOCRATIC_MODES, DEFAULT_SOCRATIC_MODE
from config.settings import (
    load_api_key,
    save_api_key_to_file,
    load_security_settings,
    should_show_saved_api_keys,
    get_api_key_message
)
from core import get_local_ollama_models
from core.llm_client import fetch_local_models, first_chat_index  # v1.22.0
from core.url_validator import is_blocked
from core.egress import classify_destination, outside_label  # v1.16.0 P2
from core.llm_client import REASONING_LEVELS, DEFAULT_REASONING_LEVEL  # v1.16.2
from ui.file_upload import forget_vision_answers  # v1.21.0
from ui.file_upload import LOCAL_INFO_KEY, VISION_MARK, shows_vision_mark  # v1.22.0
from ui.sidebar.loaded_models import (  # v1.22.0
    ask_loaded, forget_loaded, render_loaded_box, sibling_servers,
)


def _local_kind(base_url: str) -> str:
    """Il tipo del server di «Local», se l'elenco via HTTP l'ha detto."""
    info = st.session_state.get(LOCAL_INFO_KEY) or {}
    return info.get("kind", "") if info.get("base_url") == base_url else ""


def _load_local_models(base_url: str) -> list:
    """
    v1.22.0 — l'elenco di «Local (Ollama)»: via HTTP a /api/tags del Base
    URL (così arrivano anche le «capabilities»), con «ollama list» come
    ripiego. Ricorda l'elenco e quello che il server ha detto.
    """
    fetched = fetch_local_models(base_url, fallback=get_local_ollama_models)
    st.session_state["models_local"] = fetched["models"]
    st.session_state["models_local_asked"] = True
    st.session_state[LOCAL_INFO_KEY] = {
        "base_url": base_url, "kind": fetched.get("kind", ""),
        "vision": fetched.get("vision") or {},
        "chat": fetched.get("chat") or {},
    }
    return fetched["models"]


def render_llm_config(container=None) -> Tuple[str, str, str, str, str, str, float, int]:
    """
    Renderizza la sezione configurazione LLM nella sidebar.

    Args:
        container: Container Streamlit in cui renderizzare (default: st.sidebar)

    Returns:
        Tupla con:
        - connection_type: Tipo connessione
        - provider: Provider cloud (se applicabile)
        - api_key: API key
        - model: Nome modello
        - base_url: URL base
        - system_prompt: System prompt
        - temperature: Temperatura
        - max_messages: Max messaggi in context
    """
    container = container or st.sidebar

    # Tipo connessione
    # 🆕 v1.5.0: Controlla se mostrare warning privacy
    current_connection = st.session_state.get("connection_type", "Local (Ollama)")

    connection_type = container.selectbox(
        "Tipo connessione",
        ["Local (Ollama)", "Remote host", "Cloud provider"],
        index=["Local (Ollama)", "Remote host", "Cloud provider"].index(current_connection)
    )

    st.session_state["connection_type"] = connection_type

    # Blocco fuori casa se Knowledge Base attiva (PRIVACY) — 🔒 v1.16.0 P2:
    # deciso sulla destinazione reale più sotto; qui solo il messaggio
    _kb_blocked_label = st.session_state.pop("_egress_kb_blocked", None)
    if _kb_blocked_label:
        container.error(
            f"🔒 **{_kb_blocked_label} bloccato**: Knowledge Base o KB Chat attiva. "
            "I tuoi dati locali rimangono privati!"
        )
        container.info("Disattiva Knowledge Base e KB Chat, oppure usa una destinazione in casa (Ollama locale, LAN, Tailscale)")

    # Variabili default
    base_url = "http://localhost:11434/v1"
    api_key = ""
    provider = None
    model = ""

    # ========== LOCAL (OLLAMA) ==========
    if connection_type == "Local (Ollama)":
        container.markdown("### 🖥️ Locale")
        base_url = container.text_input("Base URL", value=base_url)

        col_r, col_c = container.columns([3, 1])
        with col_r:
            if st.button("🔄 Aggiorna", use_container_width=True):
                _load_local_models(base_url)  # v1.22.0: via HTTP
                forget_vision_answers(base_url)  # v1.21.0
                # v1.22.0 — con l'elenco, che cosa c'è in memoria
                blocked, _reason = is_blocked(base_url)
                if not blocked:
                    ask_loaded(base_url, kind=_local_kind(base_url))

        # L'elenco si chiede una volta per sessione, poi solo con il pulsante.
        # Prima «ollama list» partiva a ogni ridisegno della pagina, e il suo
        # elenco non arrivava mai al menu: app.py apre la sessione con
        # models_local = [], e con la chiave già presente il menu restava un
        # campo di testo fino al primo «🔄 Aggiorna».
        if not st.session_state.get("models_local") and not st.session_state.get("models_local_asked"):
            _load_local_models(base_url)
        models_local = st.session_state.get("models_local") or []

        with col_c:
            if models_local:
                st.metric("", len(models_local))

        if models_local:
            # Senza una scelta dell'utente il menu parte dal primo modello che
            # risponde alle domande («completion»), non da un embedding; una
            # scelta già fatta non si tocca
            prev = st.session_state.get("model_select")
            _info = st.session_state.get(LOCAL_INFO_KEY) or {}
            idx = (models_local.index(prev) if prev in models_local
                   else first_chat_index(models_local, _info.get("chat")))
            model = container.selectbox("Modello", models_local, index=idx, key="model_select")
        else:
            model = container.text_input("Modello", value="llama3.2")

        # v1.22.0 — sotto il menu: il segno delle immagini, quando il server
        # l'ha già detto, e che cosa ha in memoria
        if shows_vision_mark(connection_type, model, base_url):
            container.caption(VISION_MARK)
        render_loaded_box(container, connection_type, base_url, model=model,
                          kind=_local_kind(base_url))

    # ========== REMOTE HOST ==========
    elif connection_type == "Remote host":
        container.markdown("### 🌐 Remote")

        # Carica configurazione YAML
        from config.settings import (
            load_remote_servers_config,
            get_remote_server_mode,
            get_available_remote_servers,
            get_remote_servers_settings
        )
        from core import fetch_remote_models

        remote_config = load_remote_servers_config()
        mode = get_remote_server_mode(remote_config)

        selected_server_url = None
        # v1.22.0 — le voci del file fra cui cercare «la stessa macchina»;
        # resta vuoto quando l'indirizzo è scritto a mano
        yaml_servers = []

        # MODE: FIXED (solo server default, no scelta)
        if mode == "fixed" and remote_config:
            servers = get_available_remote_servers(remote_config)
            default_id = remote_config.get("default_server")
            default_server = next((s for s in servers if s["id"] == default_id), servers[0] if servers else None)

            if default_server:
                container.info(f"{default_server['icon']} {default_server['name']}")
                if default_server.get("description"):
                    container.caption(default_server["description"])
                selected_server_url = f"http://{default_server['host']}:{default_server['port']}/v1"
                yaml_servers = servers
            else:
                container.error("⚠️ Nessun server configurato in remote_servers.yaml")
                selected_server_url = "http://localhost:11434/v1"

        # MODE: SELECTABLE (solo lista, no manuale)
        elif mode == "selectable" and remote_config:
            servers = get_available_remote_servers(remote_config)

            if servers:
                server_options = [f"{s['icon']} {s['name']}" for s in servers]
                # v1.20.0 — il menu parte dal default_server (prima: dalla prima voce)
                default_id = remote_config.get("default_server")
                selected_idx = container.selectbox(
                    "Server",
                    range(len(servers)),
                    index=next((i for i, s in enumerate(servers) if s["id"] == default_id), 0),
                    format_func=lambda i: server_options[i]
                )
                selected_server = servers[selected_idx]
                if selected_server.get("description"):
                    container.caption(selected_server["description"])
                selected_server_url = f"http://{selected_server['host']}:{selected_server['port']}/v1"
                yaml_servers = servers
            else:
                container.error("⚠️ Nessun server configurato in remote_servers.yaml")
                selected_server_url = "http://localhost:11434/v1"

        # MODE: CUSTOM_ALLOWED (lista + manuale) o legacy (no yaml)
        else:
            options = []
            server_map = {}
            default_label = None

            # Se esiste YAML, aggiungi server configurati
            if remote_config:
                servers = get_available_remote_servers(remote_config)
                for s in servers:
                    label = f"{s['icon']} {s['name']}"
                    url = f"http://{s['host']}:{s['port']}/v1"
                    options.append(label)
                    server_map[label] = (url, s.get("description", ""))
                    if s["id"] == remote_config.get("default_server"):
                        default_label = label

            # Aggiungi opzione manuale
            manual_option = "✏️ Inserisci manualmente..."
            options.append(manual_option)

            # Se non ci sono server YAML, default a manuale
            if not options[:-1]:
                selected_option = manual_option
            else:
                # v1.20.0 — il menu parte dal default_server (prima: dalla prima voce)
                selected_option = container.selectbox(
                    "Server", options,
                    index=options.index(default_label) if default_label in options else 0,
                )

            # Se manuale, mostra text_input
            if selected_option == manual_option:
                selected_server_url = container.text_input(
                    "Host",
                    value="http://192.168.1.100:11434/v1"
                )
            else:
                selected_server_url, description = server_map[selected_option]
                yaml_servers = servers
                # Mostra descrizione se disponibile
                if description:
                    container.caption(description)

        base_url = selected_server_url
        api_key = container.text_input("API Key (opzionale)", type="password", value="")

        # Bottone refresh modelli + dropdown
        settings = get_remote_servers_settings(remote_config) if remote_config else {"show_refresh_button": True}

        # 🆕 v1.20.0 — l'elenco dei modelli segue il server scelto. Per ogni
        # indirizzo la sessione ricorda l'elenco, il modello scelto, il nome
        # scritto a mano e, se l'elenco non è arrivato, il perché: cambiando
        # server non restano i modelli di quello di prima, e tornando a un
        # server già visto si ritrova tutto. L'elenco si chiede solo con il
        # pulsante: scegliere un server spento non ferma la pagina.
        by_url = st.session_state.setdefault("models_remote_by_url", {})
        entry = by_url.get(base_url) or {}
        # v1.22.0 — le altre voci del file sulla stessa macchina (stesso host)
        siblings = sibling_servers(yaml_servers, base_url)

        def _remember(field: str, value: str) -> None:
            by_url.setdefault(base_url, {})[field] = value

        def _typed_model() -> str:
            # Il campo parte vuoto: un nome proposto di serie (era «llama3.2»)
            # su un server che non ce l'ha diventa un errore alla prima
            # domanda. Senza nome la domanda non parte: lo dice app.py.
            typed = container.text_input(
                "Modello", value=entry.get("typed", ""),
                placeholder="scrivi qui il nome",
                key=f"model_typed_remote::{base_url}",
            ).strip()
            _remember("typed", typed)
            return typed

        if settings.get("show_refresh_button", True):
            col_r, col_c = container.columns([3, 1])
            with col_r:
                if st.button("🔄 Aggiorna modelli", use_container_width=True, key="refresh_remote"):
                    blocked, reason = is_blocked(base_url)
                    if blocked:
                        container.error(f"🔒 Connessione bloccata per sicurezza: {reason}")
                    else:
                        with st.spinner("Recupero modelli..."):
                            # Ollama o un server compatibile con OpenAI, con la
                            # chiave se c'è; se l'elenco non arriva, il perché
                            _fetched = fetch_remote_models(
                                base_url, api_key,
                                timeout=settings.get("connection_timeout", 10),
                            )
                        # v1.21.0 — con l'elenco, il tipo di server e chi
                        # accetta le immagini; le risposte di prima si buttano
                        entry = {**entry, "models": _fetched["models"],
                                 "notice": _fetched["error"], "asked": True,
                                 "kind": _fetched.get("kind", ""),
                                 "vision": _fetched.get("vision") or {},
                                 "chat": _fetched.get("chat") or {}}
                        by_url[base_url] = entry
                        forget_vision_answers(base_url)
                        # v1.22.0 — con l'elenco, che cosa c'è in memoria.
                        # Se l'elenco non è arrivato non si chiede altro.
                        if entry["kind"]:
                            ask_loaded(base_url, api_key, kind=entry["kind"], siblings=siblings)
                        else:
                            forget_loaded(base_url)

            models_remote = entry.get("models", [])

            if entry.get("notice"):
                container.warning(entry["notice"])
            elif not entry.get("asked"):
                container.caption("👆 Premi «🔄 Aggiorna modelli» per vedere i modelli di questo server.")

            with col_c:
                if models_remote:
                    st.metric("", len(models_remote))

            if models_remote:
                # come in Local: senza una scelta, il primo che risponde
                prev = entry.get("choice")
                idx = (models_remote.index(prev) if prev in models_remote
                       else first_chat_index(models_remote, entry.get("chat")))
                # la chiave del menu porta l'indirizzo: ogni server ha il suo
                model = container.selectbox(
                    "Modello", models_remote, index=idx, key=f"model_select_remote::{base_url}"
                )
                _remember("choice", model)
            else:
                model = _typed_model()
        else:
            # Nessun bottone refresh, solo text_input
            model = _typed_model()

        # v1.22.0 — sotto il menu: il segno delle immagini, quando il server
        # l'ha già detto, e che cosa ha in memoria
        if shows_vision_mark(connection_type, model, base_url):
            container.caption(VISION_MARK)
        render_loaded_box(container, connection_type, base_url, api_key,
                          model=model, kind=entry.get("kind", ""), siblings=siblings)

    # ========== CLOUD PROVIDER ==========
    else:
        container.markdown("### ☁️ Cloud")

        # Load YAML config (None = fallback to hardcoded CLOUD_PROVIDERS)
        from config.settings import (
            load_cloud_models_config,
            get_cloud_providers,
            get_cloud_provider_models,
            get_cloud_models_settings,
        )
        cloud_config = load_cloud_models_config()

        if cloud_config:
            # ── YAML-based provider selection ──
            yaml_providers = get_cloud_providers(cloud_config)
            provider_labels = [f"{p['icon']} {p['name']}" for p in yaml_providers]

            selected_idx = container.selectbox(
                "Provider",
                range(len(yaml_providers)),
                format_func=lambda i: provider_labels[i],
            )
            selected_provider = yaml_providers[selected_idx]

            provider = selected_provider["name"]
            pk = selected_provider["id"]               # key_name for secrets
            ev = f"{pk.upper()}_API_KEY"               # env var convention
            dm = selected_provider["default_model"]
            db = selected_provider["base_url"]
        else:
            # ── Fallback: hardcoded CLOUD_PROVIDERS ──
            provider = container.selectbox(
                "Provider",
                list(CLOUD_PROVIDERS.keys())
            )
            fallback_cfg = CLOUD_PROVIDERS.get(provider, CLOUD_PROVIDERS["Custom"])
            pk = fallback_cfg["key_name"]
            ev = fallback_cfg["env_var"]
            dm = fallback_cfg["default_model"]
            db = fallback_cfg["base_url"]

        existing_key = load_api_key(pk, ev)

        # Carica impostazioni sicurezza
        security_config = load_security_settings()
        show_keys = should_show_saved_api_keys(security_config)

        # Se esiste una key salvata
        if existing_key:
            # Se le key NON devono essere visibili (default sicuro)
            if not show_keys:
                # Mostra solo messaggio, non la key
                message = get_api_key_message(security_config, key_visible=False)
                container.success(message)

                # Flag per permettere cambio key
                change_key_flag = f"change_key_{pk}"
                if change_key_flag not in st.session_state:
                    st.session_state[change_key_flag] = False

                # Bottone per usare altra key
                if not st.session_state[change_key_flag]:
                    if container.button("🔄 Usa altra key", key=f"btn_change_{pk}"):
                        st.session_state[change_key_flag] = True
                        st.rerun()
                    # Usa la key esistente
                    api_key = existing_key
                else:
                    # Modalità cambio key: mostra input
                    api_key = container.text_input("Nuova API Key", type="password", key=f"new_key_{pk}")
                    col1, col2 = container.columns(2)
                    with col1:
                        if st.button("💾 Salva", key=f"save_new_{pk}"):
                            if api_key:
                                save_api_key_to_file(pk, api_key)
                                st.session_state[change_key_flag] = False
                                container.success("Key aggiornata!")
                                st.rerun()
                    with col2:
                        if st.button("❌ Annulla", key=f"cancel_new_{pk}"):
                            st.session_state[change_key_flag] = False
                            api_key = existing_key
                            st.rerun()

            # Se le key DEVONO essere visibili (configurato dal sistemista)
            else:
                message = get_api_key_message(security_config, key_visible=True)
                container.success(message)

                # Usa session_state per permettere modifica
                session_key = f"api_key_{pk}"
                if session_key not in st.session_state:
                    st.session_state[session_key] = existing_key

                api_key = container.text_input(
                    "API Key",
                    type="password",
                    value=st.session_state[session_key],
                    key=f"input_api_key_{pk}"
                )

                # Aggiorna session_state se modificato
                if api_key != st.session_state[session_key]:
                    st.session_state[session_key] = api_key

                # Bottone per salvare modifiche
                if container.button("💾 Salva modifiche"):
                    save_api_key_to_file(pk, api_key)
                    container.success("Key aggiornata!")
                    st.rerun()
        else:
            # Nessuna key esistente, input vuoto
            api_key = container.text_input("API Key", type="password")
            if api_key and container.button("💾 Salva"):
                save_api_key_to_file(pk, api_key)
                st.rerun()

        # ── Model selection ──
        if cloud_config:
            cloud_settings = get_cloud_models_settings(cloud_config)
            yaml_models = get_cloud_provider_models(cloud_config, selected_provider["id"])

            if yaml_models:
                model_labels = [m["name"] for m in yaml_models]
                model_ids = [m["id"] for m in yaml_models]

                # Add custom option if allowed
                allow_custom = cloud_settings.get("allow_custom_models", True)
                custom_option = "✏️ Altro..."
                if allow_custom:
                    model_labels.append(custom_option)
                    model_ids.append("__custom__")

                # Find default index
                default_idx = 0
                if dm in model_ids:
                    default_idx = model_ids.index(dm)

                chosen = container.selectbox(
                    "Modello",
                    range(len(model_labels)),
                    index=default_idx,
                    format_func=lambda i: model_labels[i],
                )

                if model_ids[chosen] == "__custom__":
                    model = container.text_input("Nome modello", value="")
                else:
                    model = model_ids[chosen]
            else:
                # Provider without predefined models (e.g. Custom)
                model = container.text_input("Modello", value=dm)
        else:
            # Fallback: simple text input
            model = container.text_input("Modello", value=dm)

        base_url = db

    # 🔒 v1.16.0 P2 — dove va davvero il testo (SPEC §3.1). Con KB o KB Chat
    # attive, una destinazione fuori casa torna a Ollama locale, come nella
    # 1.15.x faceva il solo «Cloud provider»: ora vale anche per un Remote
    # host su IP pubblico, e non per un cloud «Custom» su localhost.
    destination = classify_destination(connection_type, provider, base_url)
    if destination["outside"] and (
        st.session_state.get("use_knowledge_base") or st.session_state.get("use_chat_kb")
    ):
        st.session_state["connection_type"] = "Local (Ollama)"
        st.session_state["_egress_kb_blocked"] = outside_label(destination)
        st.rerun()
    st.session_state["egress_destination"] = destination

    # 🔒 v1.16.0 — gli avvisi dopo la destinazione reale (prima guardavano l'etichetta)
    # 🆕 v1.5.0: Rileva cambio verso Cloud con documenti in memoria
    docs_uploaded = st.session_state.get("documents_uploaded_this_session", False)
    privacy_acknowledged = st.session_state.get("privacy_acknowledged_for_cloud", False)

    if destination["outside"] and docs_uploaded and not privacy_acknowledged:
        # Segnala che serve il dialog di privacy (gestito in app.py)
        st.session_state["show_privacy_dialog"] = True
        container.warning(
            "⚠️ **Documenti in memoria!**\n\n"
            "Conferma richiesta prima di usare un modello fuori dalla tua rete."
        )
    else:
        st.session_state["show_privacy_dialog"] = False

    # 🆕 v1.9.1: Warn when switching to cloud with sensitive loaded conversation
    # 🔒 v1.16.0: fuori casa = cloud o host su internet (destinazione reale)
    if destination["outside"]:
        from core.persistence import conversation_has_sensitive_content
        from ui.sidebar.knowledge_base import conversation_kb_fields  # v1.17.0
        session_data = {
            "knowledge_base": {
                "use_knowledge_base": st.session_state.get("use_knowledge_base", False),
                # v1.17.0 — la cartella dell'indice in uso, non il campo scritto
                "kb_folder_path": conversation_kb_fields()["kb_folder_path"],
            },
            "messages": st.session_state.get("messages", []),
        }
        sensitivity = conversation_has_sensitive_content(session_data)
        # Only warn for attachments/sources; KB is hard-blocked below
        if sensitivity["is_sensitive"] and not sensitivity["has_knowledge_base"]:
            icons: list[str] = []
            if sensitivity["has_documents"]:
                icons.append("📎")
            if sensitivity["has_sources"]:
                icons.append("📎")
            icon_str = "🔒" + "".join(dict.fromkeys(icons))  # deduplicate
            container.warning(
                f"⚠️ Questa conversazione contiene **{sensitivity['reason']}** ({icon_str}).\n\n"
                "Procedendo fuori dalla tua rete (cloud o host su internet), l'intera cronologia dei messaggi — incluso il testo "
                "derivato da questi contenuti locali — verrà inviata al provider esterno. "
                + (
                    "🛡️ rizzo-pii toglie i dati personali riconosciuti (nomi, CF, IBAN...), "
                    "ma il resto del testo parte com'è.\n\n"
                    if st.session_state.get("hybrid_pii_active")
                    else "Non c'è alcun filtro che escluda i contenuti locali.\n\n"
                )
                + "Per mantenerli privati, avvia una nuova conversazione oppure usa un server locale."
            )


    # Salva modello corrente
    st.session_state["current_model"] = model

    # ========== PARAMETRI LLM ==========
    with container.expander("⚙️ Parametri", expanded=False):
        system_prompt = st.text_area(
            "System Prompt",
            value="Sei un assistente utile. Rispondi in modo chiaro e preciso.",
            height=80,
        )

        temperature = st.slider(
            "Temperature",
            0.0, 2.0, 0.7, 0.1,
        )

        max_messages = st.slider(
            "Max messaggi",
            10, 100, 50, 10,
        )

        render_reasoning_level(connection_type)

    return (
        connection_type,
        provider,
        api_key,
        model,
        base_url,
        system_prompt,
        temperature,
        max_messages,
    )


REASONING_HELP = (
    "Spento: risposte veloci, adatto a domande sui documenti. "
    "Acceso: il modello ragiona prima di rispondere, è più lento ma sbaglia meno sui calcoli. "
    "Molti modelli (Qwen, Gemma) distinguono solo acceso e spento; i livelli contano "
    "per i modelli che li supportano, come gpt-oss."
)
REASONING_CLOUD_NOTE = (
    "🧠 Ragionamento del modello: vale solo per Local (Ollama) e Remote host. "
    "Ai fornitori cloud non si manda niente in più."
)


def render_reasoning_level(connection_type: str) -> Optional[str]:
    """🧠 v1.16.2 — l'interruttore «Ragionamento del modello».

    Il livello scelto sta in st.session_state["reasoning_level"] (Spento
    predefinito) e resta nella sessione anche passando al cloud e tornando.
    Per il cloud l'interruttore non si mostra: solo una riga che lo spiega.

    Returns:
        Il livello scelto («Spento», «Basso», «Medio», «Alto»), o None per il cloud.
    """
    levels = list(REASONING_LEVELS)
    saved = st.session_state.get("reasoning_level", DEFAULT_REASONING_LEVEL)
    if saved not in levels:
        saved = DEFAULT_REASONING_LEVEL
    st.session_state["reasoning_level"] = saved

    if connection_type == "Cloud provider":
        st.caption(REASONING_CLOUD_NOTE)
        return None

    # il widget ha la sua chiave; il valore vero sta in "reasoning_level",
    # che Streamlit non cancella quando il widget non si mostra (cloud)
    if st.session_state.get("_reasoning_level_widget") not in levels:
        st.session_state["_reasoning_level_widget"] = saved
    level = st.selectbox(
        "🧠 Ragionamento del modello",
        levels,
        key="_reasoning_level_widget",
        help=REASONING_HELP,
    )
    st.session_state["reasoning_level"] = level
    return level


def render_socratic_mode_settings() -> str:
    """
    Renderizza la sezione modalità socratica nella sidebar.

    Returns:
        Chiave della modalità selezionata ("fast", "standard", "socratic")
    """
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🧠 Modalità Socratica")

    # Ottieni modalità corrente da session_state (default = standard)
    current_mode = st.session_state.get("socratic_mode", DEFAULT_SOCRATIC_MODE)

    # Costruisci opzioni per selectbox
    mode_options = list(SOCRATIC_MODES.keys())
    mode_labels = [
        f"{SOCRATIC_MODES[m]['icon']} {SOCRATIC_MODES[m]['name']}"
        for m in mode_options
    ]

    # Trova indice corrente
    current_idx = mode_options.index(current_mode) if current_mode in mode_options else 1

    selected_idx = st.sidebar.selectbox(
        "Profondità analisi",
        range(len(mode_options)),
        index=current_idx,
        format_func=lambda i: mode_labels[i],
        help="Veloce: niente bottoni | Standard: bottoni visibili | Socratico: bottoni + inviti riflessione"
    )

    socratic_mode = mode_options[selected_idx]
    st.session_state["socratic_mode"] = socratic_mode

    # Mostra descrizione modalità selezionata
    st.sidebar.caption(SOCRATIC_MODES[socratic_mode]["description"])

    return socratic_mode
