# rag/manager.py
# DeepAiUG v1.19.1 - Knowledge Base Manager: un indice per sorgente, che si aggiorna
# ============================================================================

import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple, Callable

from .models import Document, Chunk
from .adapters import WikiAdapter
from .chunker import TextChunker
from .vector_store import SimpleVectorStore
from .embeddings import get_embeddings_helper, get_default_seconds_per_chunk, get_active_model_tag
from . import index_info, incremental
from . import vector_store as _vector_store
from config import DEFAULT_TOP_K_RESULTS


class KnowledgeBaseManager:
    """
    Gestisce l'intera knowledge base: adapter, chunking, indicizzazione e ricerca.
    
    Orchestrazione:
    1. Adapter carica documenti dalla sorgente
    2. Chunker divide i documenti in chunks
    3. VectorStore indicizza i chunks
    4. Search trova chunks rilevanti per una query
    
    Attributes:
        adapter: WikiAdapter per caricare documenti
        chunker: TextChunker per dividere documenti
        vector_store: SimpleVectorStore per indicizzazione
        documents: Lista documenti caricati
        chunks: Lista chunks creati
        last_indexed: Timestamp ultima indicizzazione
    """
    
    def __init__(self):
        self.adapter: Optional[WikiAdapter] = None
        self.chunker = TextChunker()
        self.vector_store = SimpleVectorStore()
        self.documents: List[Document] = []
        self.chunks: List[Chunk] = []
        self.last_indexed: Optional[str] = None
    
    def set_adapter(self, adapter: WikiAdapter):
        """
        Imposta l'adapter da usare per caricare documenti.
        
        Args:
            adapter: WikiAdapter configurato
        """
        self.adapter = adapter
    
    def set_chunker(self, chunker: TextChunker):
        """
        Imposta il chunker da usare.
        
        Args:
            chunker: TextChunker configurato
        """
        self.chunker = chunker
    
    def index_documents(
        self,
        progress_callback: Callable[[str, float], None] = None,
        plan_callback: Callable[[int, int, float], None] = None,
    ) -> bool:
        """
        Indicizza tutti i documenti dalla sorgente.

        Processo:
        1. Carica documenti via adapter
        2. Divide in chunks via chunker
        3. Indicizza in vector_store, a blocchi piccoli
        4. Registra con l'indice di che cosa è fatto (v1.16.3)

        Args:
            progress_callback: Funzione (status_text, progress_fraction) per UI
            plan_callback: Funzione (documenti, chunk, secondi_stimati), chiamata
                una volta dopo il taglio in chunk e prima degli embedding (v1.16.3)

        Returns:
            True se indicizzazione completata con successo
        """
        if not self.adapter:
            print("❌ Nessun adapter configurato")
            return False

        # v1.16.1 — senza il modello degli embedding non si indicizza e la KB
        # vecchia non si svuota
        if not self.vector_store.ready():
            print(f"⚠️ {self.vector_store.embedding_error}")
            return False

        # 1. Carica documenti (leggere e tagliare costa poco: quasi tutto il
        #    tempo è negli embedding, e la barra è quasi tutta per loro)
        if progress_callback:
            progress_callback("📂 Caricamento documenti...", 0.01)

        # v1.18.0 — cartelle e vault si scrivono a gruppi di file, in una
        # provvisoria che si può riprendere se resta a metà. Le wiki no:
        # proseguono qui sotto, come nella 1.17.0.
        if self._by_files(self.adapter):
            return self._index_by_files(progress_callback, plan_callback)

        self.documents = self.adapter.load_documents()

        if not self.documents:
            print("⚠️ Nessun documento trovato")
            return False

        if progress_callback:
            progress_callback(f"📄 Trovati {len(self.documents)} documenti", 0.03)

        # 2. Chunking
        self.chunks = self.chunker.chunk_documents(self.documents)

        # v1.17.0 — ogni sorgente ha il suo indice: il nome della raccolta
        # viene dal tipo e dalla chiave della sorgente
        fields = index_info.adapter_fields(self.adapter)
        name = index_info.collection_name(fields["source_type"], fields["key"])
        previous = self.find_index(fields["source_type"], fields["key"])

        # v1.16.3 — la stima dai chunk, tarata sull'ultima indicizzazione
        # registrata: quella di questa sorgente se c'è, altrimenti dell'indice in uso
        estimate = len(self.chunks) * index_info.seconds_per_chunk(
            (previous or {}).get("info") or self.vector_store.get_index_info(),
            self.chunker.chunk_size,
            default=get_default_seconds_per_chunk(),
        )
        if plan_callback:
            plan_callback(len(self.documents), len(self.chunks), estimate)
        if progress_callback:
            progress_callback(f"📦 Creati {len(self.chunks)} chunks", 0.05)

        # 3. Indicizzazione. v1.17.0 — in una raccolta provvisoria: l'indice
        #    che c'è già (di questa sorgente) resta com'è finché il nuovo non
        #    è completo, e gli indici delle altre sorgenti non si toccano.
        #    Fino alla 1.16.3 qui si svuotava la raccolta prima di avere i
        #    chunk nuovi.
        provisional = None
        if self.vector_store.use_chromadb:
            provisional = self.vector_store.begin_index(name)
            if provisional is None:
                return False
        else:
            self.vector_store.clear()  # store in memoria: un indice solo

        # Callback interno: il progresso degli embedding nel range 0.05 → 1.0
        def _batch_cb(status: str, frac: float):
            if progress_callback:
                progress_callback(status, 0.05 + frac * 0.95)

        started = time.monotonic()
        added = self.vector_store.add_chunks(
            self.chunks, progress_callback=_batch_cb, collection=provisional
        )
        seconds = time.monotonic() - started

        if added < len(self.chunks):
            # v1.16.3 — indice incompleto: non si registra come buono.
            # v1.17.0 — e la provvisoria si butta: l'indice vecchio è intatto
            print(f"❌ Indicizzazione incompleta: {added} chunk su {len(self.chunks)}")
            if provisional is not None:
                self.vector_store.abort_index(provisional)
            return False

        # 4. Che cosa c'è nell'indice, scritto con l'indice
        over_limit, token_limit = self._count_over_limit()
        # v1.17.0 — con i microsecondi: gli indici si elencano dal più recente
        self.last_indexed = datetime.now().isoformat(timespec="microseconds")
        info = {
            **fields,
            "documents": len(self.documents),
            "chunks": len(self.chunks),
            "chunk_size": int(self.chunker.chunk_size),
            "chunk_overlap": int(self.chunker.chunk_overlap),
            "at": self.last_indexed,
            "over_limit": over_limit,
            "token_limit": token_limit,
            "seconds": round(seconds, 1),
            # v1.19.1 — i PDF senza testo o non letti (una cartella senza ChromaDB)
            **self._pdf_fields(self._adapter_pdf_skipped()),
        }
        if provisional is not None:
            replaces = [previous["name"]] if previous and previous["name"] != name else []
            if not self.vector_store.commit_index(provisional, name, info, replaces=replaces):
                return False
        else:
            self.vector_store.set_index_info(info)

        if progress_callback:
            progress_callback("✅ Indicizzazione completata!", 1.0)

        return True

    # ------------------------------------------------------------------
    # v1.18.0 — cartelle e vault: a gruppi di file, «Aggiorna», «Riprendi»
    # (il confronto e la scrittura per file sono in rag/incremental.py)
    # ------------------------------------------------------------------

    def _by_files(self, adapter) -> bool:
        """True se la sorgente è una cartella e c'è ChromaDB: si lavora per file."""
        return bool(
            self.vector_store.use_chromadb
            and hasattr(adapter, "file_stats")
            and index_info.describe_adapter(adapter)[0] == "local"
        )

    def _index_by_files(self, progress_callback, plan_callback) -> bool:
        """La prima indicizzazione, o «Rifai», di una cartella: tutto, in una provvisoria."""
        fields = index_info.adapter_fields(self.adapter)
        name = index_info.collection_name(fields["source_type"], fields["key"])
        building = {
            **fields,
            "chunk_size": int(self.chunker.chunk_size),
            "chunk_overlap": int(self.chunker.chunk_overlap),
        }
        provisional = self.vector_store.begin_index(name)
        if provisional is None:
            return False
        # da qui la provvisoria è «a gruppi»: se resta a metà si può riprendere
        self.vector_store.write_info(provisional, {**building, "building": 1})
        with self.vector_store.working(provisional.name):
            return self._fill(provisional, name, building, progress_callback, plan_callback, resumed=False)

    def _fill(self, provisional, name, building, progress_callback, plan_callback, resumed: bool) -> bool:
        """
        Riempie la provvisoria con quello che le manca e, se alla fine è
        completa, la mette al posto dell'indice. A ogni blocco scritto
        registra a che punto è: se si interrompe, quello che c'è resta e si
        riprende da lì.
        """
        store = self.vector_store
        try:
            plan = incremental.make_plan(provisional, self.adapter, self.chunker)
        except Exception as e:  # noqa: BLE001
            print(f"❌ Cartella non confrontata con la raccolta provvisoria: {e}")
            return False
        if plan.document_count == 0:
            print("⚠️ Nessun documento trovato")
            if not resumed:
                store.abort_index(provisional)
            return False

        self.documents = list(plan.to_write)
        self.chunks = plan.all_chunks()
        if progress_callback:
            progress_callback(f"📄 Trovati {plan.document_count} documenti", 0.03)

        previous = self.find_index(building["source_type"], building["key"])
        # v1.16.3 — la stima dai chunk, tarata sull'ultima indicizzazione
        # registrata: quella di questa sorgente se c'è, altrimenti dell'indice in uso
        estimate = plan.chunk_total * index_info.seconds_per_chunk(
            (previous or {}).get("info") or store.get_index_info(),
            self.chunker.chunk_size,
            default=get_default_seconds_per_chunk(),
        )
        if plan_callback:
            plan_callback(plan.document_count, plan.chunk_total, estimate)
        if progress_callback:
            progress_callback(f"📦 Creati {plan.chunk_total} chunks", 0.05)

        before = store.read_info(provisional.name) if resumed else {}
        base_seconds = float(before.get("seconds") or 0.0)
        base_chunks = int(before.get("seconds_chunks") or 0)
        already = plan.unchanged + len(plan.touched)

        def _progress_info(outcome) -> Dict[str, Any]:
            return {
                **building,
                "building": 1,
                "files_total": plan.file_count,
                "files_done": already + (outcome.files_done if outcome else 0),
                "seconds": round(base_seconds + (outcome.seconds if outcome else 0.0), 1),
                "seconds_chunks": base_chunks + (outcome.computed if outcome else 0),
            }

        store.write_info(provisional, _progress_info(None))

        def _batch_cb(status: str, frac: float):
            if progress_callback:
                progress_callback(status, 0.05 + frac * 0.95)

        try:
            outcome = incremental.apply_plan(
                provisional, plan, get_embeddings_helper(),
                batch_size=_vector_store.EMBED_BATCH_SIZE,
                progress_callback=_batch_cb,
                on_progress=lambda o: store.write_info(provisional, _progress_info(o)),
                subtract_over=False,
            )
        except Exception as e:  # noqa: BLE001
            # v1.18.0 — la provvisoria NON si butta: i gruppi già scritti sono
            # lavoro salvato, e il pannello propone «Riprendi». L'indice
            # vecchio, se c'era, è intatto.
            print(f"❌ Indicizzazione interrotta da un errore: {e}")
            return False

        expected = plan.kept_chunks + plan.chunk_total
        written = provisional.count()
        if written != expected:
            print(f"❌ Indicizzazione incompleta: {written} chunk su {expected}")
            return False

        # Che cosa c'è nell'indice, scritto con l'indice
        if resumed or not outcome.over_known:
            # dopo una ripresa il conto fatto strada facendo non copre i
            # gruppi di prima: si rifà sui testi della raccolta
            over_limit, token_limit = incremental.count_over_in_collection(
                provisional, get_embeddings_helper()
            )
        else:
            over_limit, token_limit = outcome.over_added, outcome.token_limit or self._token_limit()
        self.last_indexed = datetime.now().isoformat(timespec="microseconds")
        progress = _progress_info(outcome)
        info = {
            **{k: v for k, v in building.items() if k != "building"},
            "documents": plan.document_count,
            "chunks": written,
            "at": self.last_indexed,
            "over_limit": over_limit,
            "token_limit": token_limit,
            "seconds": progress["seconds"],
            "seconds_chunks": progress["seconds_chunks"] or None,
            # v1.19.1 — i PDF che non sono entrati: il numero e i nomi restano con l'indice
            **self._pdf_fields(plan.pdf_skipped),
        }
        replaces = [previous["name"]] if previous and previous["name"] != name else []
        if not store.commit_index(provisional, name, info, replaces=replaces):
            return False
        if progress_callback:
            progress_callback("✅ Indicizzazione completata!", 1.0)
        return True

    @staticmethod
    def _pdf_fields(skipped: Dict[str, List[str]]) -> Dict[str, Any]:
        """v1.19.1 — i campi dei PDF non indicizzati, senza quelli vuoti."""
        return {k: v for k, v in index_info.pdf_fields(skipped).items() if v is not None}

    def _adapter_pdf_skipped(self) -> Dict[str, List[str]]:
        problems = getattr(self.adapter, "pdf_problems", None) or {}
        return {
            "no_text": [r for r, why in problems.items() if why == "no_text"],
            "unreadable": [r for r, why in problems.items() if why == "unreadable"],
        }

    def _token_limit(self) -> Optional[int]:
        try:
            helper = get_embeddings_helper()
            return helper.count_over_limit([])[1] if helper is not None else None
        except Exception:  # noqa: BLE001
            return None

    def _from_info(self, info: Dict[str, Any]):
        """
        L'adapter e il chunker con i dati registrati con un indice: per
        «Aggiorna» e «Riprendi» valgono quelli, non i cursori del pannello.
        (None, None) se all'indice mancano (fatto prima della 1.17.0).
        """
        from .adapters import LocalFolderAdapter

        if info.get("extensions") is None or info.get("chunk_size") is None:
            return None, None
        adapter = LocalFolderAdapter({
            "folder_path": str(info["source"]),
            "extensions": list(info["extensions"]),
            "recursive": bool(info.get("recursive", True)),
            # v1.19.0 — l'elenco registrato, così com'è (anche vuoto)
            "exclude_patterns": None if info.get("exclusions") is None else list(info["exclusions"]),
            "display_name": info.get("name"),
        })
        chunker = TextChunker(
            chunk_size=int(info["chunk_size"]),
            chunk_overlap=int(info.get("chunk_overlap") or 0),
        )
        return adapter, chunker

    @staticmethod
    def _wanted(adapter, chunker) -> Dict[str, Any]:
        fields = index_info.adapter_fields(adapter)
        return {
            "chunk_size": int(chunker.chunk_size),
            "chunk_overlap": int(chunker.chunk_overlap),
            "extensions": fields.get("extensions"),
            "exclusions": fields.get("exclusions"),
            "recursive": fields.get("recursive"),
        }

    def update_index(
        self,
        name: str,
        progress_callback: Callable[[str, float], None] = None,
        plan_callback: Callable[[Dict[str, int], int, float], None] = None,
        confirm_missing: bool = False,
        adapter=None,
        chunker: TextChunker = None,
    ) -> Dict[str, Any]:
        """
        «Aggiorna»: confronta la cartella con l'indice `name` e ricalcola solo
        i file nuovi o cambiati; toglie quelli che non ci sono più. Scrive
        nell'indice vivo, che resta interrogabile.

        Valgono i parametri registrati con l'indice (chunk, estensioni,
        esclusioni, sottocartelle). Se `adapter` o `chunker` sono dati e non
        coincidono con quelli registrati, non parte.

        v1.19.0 — le cartelle escluse fanno eccezione: non fermano mai
        l'aggiornamento. Valgono quelle registrate con l'indice (si cambiano
        con set_exclusions); i file che ne escono sono «tolti», quelli che
        entrano sono «nuovi», gli altri restano come sono.

        Restituisce un dizionario con «status»:
          done      fatto: «summary» (il riepilogo), «counts», «computed», «seconds»
          nothing   niente da fare: «message»
        (v1.19.1 — in questi due casi anche «pdf_notice»: l'avviso dei PDF
        senza testo o non letti, o None)
          rebuild   l'aggiornamento parziale non vale: «reasons», e va rifatto
          missing   la cartella non si vede: non si toglie niente
          confirm   più della metà dei file risulta sparita: si chiede prima
                    («missing», «indexed»); si richiama con confirm_missing=True
          busy      un'altra scheda sta già scrivendo in questo indice
          error     interrotto da un errore: quello che è scritto resta
        In tutti i casi c'è «message», da mostrare.
        """
        store = self.vector_store
        started = time.monotonic()
        entry = next((e for e in self.list_indexes() if e["name"] == name), None)
        if entry is None or not store.use_chromadb:
            return {"status": "error", "message": "❌ Questo indice non c'è più."}
        info = entry.get("info") or {}
        shown = index_info.entry_name(entry)
        if not index_info.is_recorded(info) or info.get("source_type", "local") != "local":
            return {"status": "rebuild", "reasons": [], "message": (
                f"ℹ️ «Aggiorna» vale per cartelle e vault. L'indice di «{shown}» si rifà per intero."
            )}
        if entry.get("stale"):
            reason = index_info.model_reason(entry, get_active_model_tag())
            return {"status": "rebuild", "reasons": [reason], "message": (
                f"⚠️ L'indice di «{shown}» non si può aggiornare: è cambiato {reason}. Va rifatto."
            )}
        if store.is_working(name):
            return {"status": "busy", "message": (
                f"ℹ️ L'indice di «{shown}» lo sta già aggiornando un'altra scheda."
            )}
        collection = store.open_index(name)
        if collection is None:
            return {"status": "error", "message": "❌ Questo indice non si apre."}

        old_format = {"status": "rebuild", "reasons": [], "message": (
            f"ℹ️ L'indice di «{shown}» va rifatto una volta: è stato costruito prima della "
            f"versione 1.17.0 e non ha i dati dei file (dimensione, data, impronta) che "
            f"servono per capire quali sono cambiati. Dopo, «Aggiorna» funziona."
        )}
        registered_adapter, registered_chunker = self._from_info(info)
        try:
            if registered_adapter is None or not incremental.has_file_data(collection):
                return old_format
        except Exception as e:  # noqa: BLE001
            return {"status": "error", "message": f"❌ Indice non leggibile: {e}"}

        folder = str(info["source"])
        from pathlib import Path

        if not Path(folder).is_dir():
            return {"status": "missing", "message": (
                f"⚠️ La cartella `{folder}` non si vede (spostata, rinominata, o su un disco "
                f"non collegato). Non ho tolto niente: l'indice di «{shown}» è com'era e si "
                f"può interrogare."
            )}

        reasons = index_info.rebuild_reasons(
            info, self._wanted(adapter or registered_adapter, chunker or registered_chunker)
        )
        if reasons:
            return {"status": "rebuild", "reasons": reasons, "message": (
                f"⚠️ L'indice di «{shown}» non si può aggiornare a pezzi, perché rispetto a "
                f"quando è stato fatto è cambiato: {'; '.join(reasons)}. Va rifatto."
            )}
        adapter, chunker = registered_adapter, registered_chunker

        with store.working(name):
            if progress_callback:
                progress_callback("🔎 Leggo che cosa c'è nell'indice…", 0.0)

            def _scan(done: int, total: int):
                if progress_callback:
                    progress_callback(
                        f"🔎 Leggo che cosa c'è nell'indice: {index_info.thousands(done)} "
                        f"chunk su {index_info.thousands(total)}", 0.0,
                    )

            try:
                plan = incremental.make_plan(collection, adapter, chunker, _scan)
            except Exception as e:  # noqa: BLE001
                return {"status": "error", "message": f"❌ Confronto non riuscito: {e}"}
            if plan.without_data:
                return old_format

            half_before = bool(info.get("updating"))
            # v1.19.1 — i PDF senza testo o non letti: l'elenco di adesso
            pdf_now = index_info.pdf_fields(plan.pdf_skipped)
            pdf_notice = index_info.pdf_notice(pdf_now)
            if plan.nothing and not half_before:
                pdf_changed = any(info.get(k) != pdf_now[k] for k in index_info.PDF_FIELDS)
                if pdf_changed:
                    # nessun file da scrivere, ma l'elenco dei PDF è cambiato (o
                    # l'indice è di prima della 1.19.1 e non l'aveva): si
                    # registra quello, e solo quello
                    store.write_info(collection, {
                        **{k: v for k, v in info.items() if k not in index_info.PDF_FIELDS},
                        **self._pdf_fields(plan.pdf_skipped),
                    })
                return {
                    "status": "nothing", "counts": plan.counts,
                    "seconds": time.monotonic() - started,
                    "message": "✅ " + index_info.nothing_to_update_text(plan.unchanged),
                    "pdf_notice": pdf_notice,
                    # l'elenco registrato è appena cambiato: chi disegna lo rilegge
                    "pdf_changed": pdf_changed,
                }
            if plan.mostly_missing and not confirm_missing:
                return {
                    "status": "confirm", "missing": len(plan.removed), "indexed": plan.indexed_files,
                    "counts": plan.counts,
                    "message": (
                        f"⚠️ {index_info.thousands(len(plan.removed))} file su "
                        f"{index_info.thousands(plan.indexed_files)} dell'indice di «{shown}» non "
                        f"si trovano più in `{folder}`. Se la cartella è su un disco non collegato "
                        f"o è stata svuotata per sbaglio, annulla. Li tolgo dall'indice?"
                    ),
                }

            estimate = plan.to_compute * index_info.seconds_per_chunk(
                info, chunker.chunk_size, default=get_default_seconds_per_chunk()
            )
            if plan_callback:
                plan_callback(plan.counts, plan.to_compute, estimate)

            # finché si scrive l'indice è segnato «in aggiornamento»: se il
            # segno resta, l'ultimo aggiornamento è rimasto a metà
            store.write_info(collection, {**info, "updating": 1})
            try:
                outcome = incremental.apply_plan(
                    collection, plan, get_embeddings_helper(),
                    batch_size=_vector_store.EMBED_BATCH_SIZE,
                    progress_callback=progress_callback,
                    subtract_over=bool(info.get("over_limit")) and not half_before,
                )
            except Exception as e:  # noqa: BLE001
                print(f"❌ Aggiornamento interrotto da un errore: {e}")
                return {"status": "error", "message": (
                    f"❌ Aggiornamento di «{shown}» interrotto da un errore ({e}). Quello che "
                    f"era già scritto resta e l'indice si può interrogare: premi di nuovo "
                    f"«Aggiorna» per finire."
                )}

            # I dati dell'indice: documenti, chunk, oltre il limite e data si
            # ricalcolano; i secondi solo sui chunk ricalcolati
            new_info = {
                k: v for k, v in info.items() if k != "updating" and k not in index_info.PDF_FIELDS
            }
            new_info.update(self._pdf_fields(plan.pdf_skipped))
            new_info["documents"] = plan.document_count
            new_info["chunks"] = collection.count()
            new_info["at"] = self.last_indexed = datetime.now().isoformat(timespec="microseconds")
            if half_before or not outcome.over_known:
                # dopo un aggiornamento rimasto a metà il conto si rifà sui testi
                over, limit = incremental.count_over_in_collection(collection, get_embeddings_helper())
                new_info["over_limit"] = over
                new_info["token_limit"] = limit if limit is not None else info.get("token_limit")
            elif info.get("over_limit") is not None:
                new_info["over_limit"] = max(
                    0, int(info["over_limit"]) + outcome.over_added - outcome.over_removed
                )
            if outcome.computed >= index_info.MIN_CHUNKS_FOR_TIMING:
                new_info["seconds"] = round(outcome.seconds, 1)
                new_info["seconds_chunks"] = outcome.computed
            elif info.get("seconds") is not None and not info.get("seconds_chunks"):
                # i secondi di prima erano di tutti i chunk di allora: lo si
                # scrive, perché il numero dei chunk adesso è un altro
                new_info["seconds_chunks"] = int(info.get("chunks") or 0) or None
            seconds = time.monotonic() - started
            summary = index_info.update_summary(plan.counts, outcome.computed, seconds, outcome.reused)
            new_info["last_update"] = summary
            store.write_info(collection, new_info)
            if progress_callback:
                progress_callback("✅ Aggiornamento completato!", 1.0)
            return {
                "status": "done", "summary": summary, "counts": plan.counts,
                "computed": outcome.computed, "reused": outcome.reused, "seconds": seconds,
                "message": f"✅ Indice di «{shown}» aggiornato: {summary}",
                "pdf_notice": pdf_notice,
            }

    # ------------------------------------------------------------------
    # v1.19.1 — il pulsante della sorgente nuova, su una cartella che ha già
    # un indice, aggiorna invece di rifare
    # ------------------------------------------------------------------

    def new_source_plan(self, folder_path: str, wanted: Dict[str, Any]) -> Dict[str, Any]:
        """
        Che cosa farà il pulsante di «Indicizza una sorgente nuova» con questa
        cartella e questi parametri (`wanted`: chunk_size, chunk_overlap,
        extensions, recursive): vedi index_info.new_source_plan. In più
        «entry», l'indice che c'è già (o None).
        """
        key = index_info.source_key("local", folder_path)
        entry = self.find_index("local", key) if key else None
        interrupted = False
        if entry is not None:
            final = index_info.collection_name("local", key)
            interrupted = any(i.get("final") == final for i in self.list_interrupted())
        plan = index_info.new_source_plan(entry, wanted, get_active_model_tag(), interrupted)
        return {**plan, "entry": entry}

    def refresh_source(
        self,
        adapter,
        chunker: TextChunker,
        progress_callback: Callable[[str, float], None] = None,
        plan_callback: Callable[[Dict[str, int], int, float], None] = None,
    ) -> Dict[str, Any]:
        """
        Il pulsante della sorgente nuova su una cartella che ha già un indice
        fatto con gli stessi parametri e lo stesso modello: fa quello che fa
        «Aggiorna» (solo i file nuovi, cambiati e tolti), e alla fine l'indice
        è quello in uso. Se le cartelle escluse dell'adapter sono diverse da
        quelle registrate si salvano prima, e ci pensa l'aggiornamento.

        Restituisce il dizionario di update_index, con in più «name»; oppure
        {"status": "full"} se non è il caso di aggiornare (nessun indice,
        parametri o modello diversi, un indice senza i dati per file,
        un'indicizzazione a metà): allora chi chiama indicizza per intero,
        come fino alla 1.19.0.
        """
        store = self.vector_store
        if not self._by_files(adapter):
            return {"status": "full"}
        fields = index_info.adapter_fields(adapter)
        plan = self.new_source_plan(fields["source"], self._wanted(adapter, chunker))
        entry = plan.get("entry")
        if plan["mode"] != "update" or entry is None:
            return {"status": "full", "reasons": plan.get("reasons") or []}
        name = entry["name"]
        shown = index_info.entry_name(entry)
        if store.is_working(name):
            return {"status": "busy", "name": name, "message": (
                f"ℹ️ L'indice di «{shown}» lo sta già aggiornando un'altra scheda."
            )}
        wanted_exclusions = [str(p) for p in (fields.get("exclusions") or [])]
        info = entry.get("info") or {}
        if info.get("exclusions") is None or wanted_exclusions != self.exclusions_of(entry):
            if not store.set_info_fields(name, {"exclusions": wanted_exclusions}):
                return {"status": "error", "name": name, "message": (
                    "❌ Cartelle escluse non salvate: l'indice non si lascia scrivere."
                )}
        result = self.update_index(
            name, progress_callback=progress_callback, plan_callback=plan_callback,
            adapter=adapter, chunker=chunker,
        )
        if result["status"] == "rebuild":
            # l'indice non ha i dati per file: si rifà, come prima
            return {"status": "full", "reasons": result.get("reasons") or []}
        if result["status"] in ("done", "nothing", "confirm"):
            self.use_index(name)
        return {**result, "name": name}

    # ------------------------------------------------------------------
    # v1.19.0 — le cartelle escluse si cambiano dal pannello
    # ------------------------------------------------------------------

    def exclusions_of(self, entry: Dict[str, Any]) -> List[str]:
        """
        Le cartelle escluse di un indice, così come sono registrate. Per un
        indice che non le ha (fatto con la 1.16.3) quelle di serie del tipo
        di vault riconosciuto, se la cartella c'è.
        """
        from pathlib import Path
        from .vault import default_exclusions

        info = entry.get("info") or {}
        if info.get("exclusions") is not None:
            return [str(p) for p in info["exclusions"]]
        source = str(info.get("source") or "")
        return default_exclusions(source) if source and Path(source).is_dir() else []

    def set_exclusions(self, name: str, patterns: List[str]) -> Dict[str, Any]:
        """
        «Salva» del campo «Cartelle escluse»: registra l'elenco con l'indice
        `name` e conta, sul disco e senza calcolare embedding, quanti file
        usciranno e quanti entreranno al prossimo «Aggiorna». Non fa partire
        niente e non tocca i chunk.

        Restituisce {"status": "saved" | "same" | "busy" | "error", "message",
        e con "saved": "out", "incoming"}.
        """
        store = self.vector_store
        entry = next((e for e in self.list_indexes() if e["name"] == name), None)
        if entry is None or not store.use_chromadb:
            return {"status": "error", "message": "❌ Questo indice non c'è più."}
        info = entry.get("info") or {}
        shown = index_info.entry_name(entry)
        if not index_info.is_recorded(info) or info.get("source_type", "local") != "local":
            return {"status": "error", "message": (
                f"ℹ️ Le cartelle escluse valgono per cartelle e vault, non per «{shown}»."
            )}
        if store.is_working(name):
            return {"status": "busy", "message": (
                f"ℹ️ L'indice di «{shown}» lo sta aggiornando un'altra scheda: riprova quando ha finito."
            )}
        old = self.exclusions_of(entry)
        new = [str(p) for p in patterns]
        if new == old and info.get("exclusions") is not None:
            return {"status": "same", "message": "ℹ️ Le cartelle escluse sono quelle di prima: niente da salvare."}
        if not store.set_info_fields(name, {"exclusions": new}):
            return {"status": "error", "message": "❌ Cartelle escluse non salvate: l'indice non si lascia scrivere."}
        preview = self.exclusions_preview(name, old)
        return {
            "status": "saved", **preview,
            "message": index_info.exclusions_saved_text(shown, preview),
        }

    def exclusions_preview(self, name: str, old_patterns: List[str] = None) -> Dict[str, Any]:
        """
        Che cosa farà il prossimo «Aggiorna» per via delle cartelle escluse e
        dei nascosti: «out», i file dell'indice che sul disco ci sono ancora
        ma ora sono esclusi o nascosti; «incoming», i file non vuoti che le
        esclusioni di prima (`old_patterns`) tenevano fuori e ora entrano.
        Legge i metadati dell'indice e l'elenco dei file: nessun embedding,
        nessun file aperto. {"out": None, "incoming": None} se non si può contare.
        """
        from pathlib import Path
        from .vault import is_excluded

        unknown = {"out": None, "incoming": None}
        store = self.vector_store
        info = store.read_info(name)
        adapter, _ = self._from_info(info)
        folder = str(info.get("source") or "")
        if adapter is None or not Path(folder).is_dir():
            return unknown
        try:
            fresh = store._fresh(name)
            if fresh is None or not incremental.has_file_data(fresh):
                return unknown
            indexed, _, _ = incremental.scan_index(fresh)
            on_disk = adapter.file_stats()
        except Exception as e:  # noqa: BLE001 - il conto è un'informazione in più
            print(f"⚠️ File che usciranno e che entreranno non contati: {e}")
            return unknown
        root = Path(folder)
        out = sum(1 for rel in indexed if rel not in on_disk and (root / rel).is_file())
        incoming = 0
        if old_patterns is not None:
            incoming = sum(
                1 for rel, (path, size, _) in on_disk.items()
                if rel not in indexed and size > 0 and is_excluded(path, root, old_patterns)
            )
        return {"out": out, "incoming": incoming}

    def list_interrupted(self) -> List[Dict[str, Any]]:
        """Le indicizzazioni rimaste a metà che si possono riprendere."""
        return self.vector_store.list_interrupted()

    def discard_interrupted(self, tmp_name: str) -> bool:
        """«Butta via» una indicizzazione rimasta a metà."""
        return self.vector_store.discard_interrupted(tmp_name)

    def resume_index(
        self,
        tmp_name: str,
        progress_callback: Callable[[str, float], None] = None,
        plan_callback: Callable[[int, int, float], None] = None,
    ) -> Dict[str, Any]:
        """
        «Riprendi»: riparte dai file che mancano nella raccolta provvisoria,
        dopo aver controllato che quelli già scritti non siano cambiati nel
        frattempo (quelli cambiati si rifanno, quelli spariti si tolgono). Se
        i parametri o il modello non sono più quelli, non riprende e lo dice.

        Restituisce {"status": "done" | "refused" | "missing" | "busy" | "error", "message": ...}.
        """
        store = self.vector_store
        item = next((i for i in self.list_interrupted() if i["name"] == tmp_name), None)
        if item is None:
            return {"status": "error", "message": "❌ Questa indicizzazione interrotta non c'è più."}
        info = item["info"]
        shown = index_info.source_name(info)
        if item["working"]:
            return {"status": "busy", "message": f"ℹ️ «{shown}»: un'altra scheda ci sta già lavorando."}
        if item["stale"]:
            return {"status": "refused", "message": (
                f"⚠️ L'indicizzazione di «{shown}» era cominciata con "
                f"{index_info._short_model(item.get('embedding_model') or 'un altro modello')}, ora il "
                f"modello degli embedding è {index_info._short_model(get_active_model_tag())}: non "
                f"si può riprendere. Buttala via e indicizza di nuovo."
            )}
        from pathlib import Path

        folder = str(info.get("source") or "")
        if not Path(folder).is_dir():
            return {"status": "missing", "message": (
                f"⚠️ La cartella `{folder}` non si vede: non riprendo. Quello che era già "
                f"scritto resta dov'è."
            )}
        adapter, chunker = self._from_info(info)
        if adapter is None:
            return {"status": "refused", "message": f"⚠️ «{shown}»: mancano i parametri, non si può riprendere."}
        reasons = index_info.rebuild_reasons(info, self._wanted(adapter, chunker))
        if reasons:
            return {"status": "refused", "message": (
                f"⚠️ Non riprendo l'indicizzazione di «{shown}»: rispetto a quando è cominciata "
                f"è cambiato: {'; '.join(reasons)}. Buttala via e indicizza di nuovo."
            )}
        provisional = store.open_index(tmp_name)
        if provisional is None:
            return {"status": "error", "message": "❌ La raccolta provvisoria non si apre."}
        self.adapter, self.chunker = adapter, chunker
        building = {k: v for k, v in info.items() if k in (
            "source", "source_type", "key", "name", "kind", "source_id",
            "extensions", "exclusions", "recursive", "chunk_size", "chunk_overlap",
        )}
        with store.working(tmp_name):
            ok = self._fill(provisional, item["final"], building, progress_callback, plan_callback, resumed=True)
        if ok:
            return {"status": "done", "message": "✅ Indicizzazione ripresa e completata."}
        return {"status": "error", "message": (
            f"❌ L'indicizzazione di «{shown}» si è fermata di nuovo. Quello che è scritto resta: "
            f"si può riprendere ancora."
        )}

    # ------------------------------------------------------------------
    # v1.17.0 — gli indici: l'elenco, quello in uso, cancellare
    # ------------------------------------------------------------------

    def list_indexes(self) -> List[Dict[str, Any]]:
        """Gli indici già fatti, dal più recente (vedi SimpleVectorStore.list_indexes)."""
        return self.vector_store.list_indexes()

    def active_index(self) -> Optional[Dict[str, Any]]:
        """La voce dell'indice in uso, o None."""
        self.vector_store.check_active()
        return self.vector_store.active_entry()

    def use_index(self, name: str) -> bool:
        """Mette in uso un indice: da qui in poi si cerca lì."""
        return self.vector_store.use_index(name)

    def find_index(self, source_type: str, key: str) -> Optional[Dict[str, Any]]:
        """L'indice di una sorgente (anche la raccolta adottata di prima della 1.17.0), o None."""
        return index_info.find_entry(self.list_indexes(), source_type, key)

    def find_folder_index(self, folder_path: str) -> Optional[Dict[str, Any]]:
        """L'indice di una cartella o di un vault, o None."""
        return self.find_index("local", index_info.source_key("local", folder_path))

    def delete_index(self, name: str) -> bool:
        """Cancella un indice, e solo quello."""
        if name == self.vector_store.active_name:
            self.documents, self.chunks, self.last_indexed = [], [], None
        return self.vector_store.delete_index(name)

    def orphan_folders(self) -> Dict[str, Any]:
        """v1.18.1 — Le cartelle di indici vecchi rimaste sul disco: quante e quanto pesano."""
        return self.vector_store.orphan_folders()

    def cleanup_blocked(self) -> Optional[str]:
        """v1.18.1 — Perché adesso «Libera spazio» non si può fare, o None."""
        return self.vector_store.cleanup_blocked()

    def remove_orphan_folders(self) -> Dict[str, Any]:
        """v1.18.1 — «Libera spazio»: toglie le cartelle di indici vecchi (mai da sola)."""
        return self.vector_store.remove_orphan_folders()

    def _count_over_limit(self) -> Tuple[Optional[int], Optional[int]]:
        """
        v1.16.3 — (chunk oltre la lunghezza massima dell'embedder, la lunghezza
        massima), con il tokenizer del modello già caricato. (None, None) se
        non si può contare: allora non si registra niente, non zero.
        """
        try:
            helper = get_embeddings_helper()
            return helper.count_over_limit([c.text for c in self.chunks])
        except Exception as e:  # noqa: BLE001 - il conto è un'informazione in più
            print(f"⚠️ Chunk oltre il limite dell'embedder non contati: {e}")
            return None, None

    def search(
        self, 
        query: str, 
        top_k: int = DEFAULT_TOP_K_RESULTS
    ) -> List[Dict[str, Any]]:
        """
        Cerca nella knowledge base.
        
        Args:
            query: Testo della query
            top_k: Numero massimo di risultati
            
        Returns:
            Lista di risultati dal vector store
        """
        return self.vector_store.search(query, top_k)
    
    def get_context_for_prompt(
        self, 
        query: str, 
        top_k: int = DEFAULT_TOP_K_RESULTS
    ) -> Tuple[str, List[str]]:
        """
        Genera contesto da inserire nel prompt LLM.
        
        Cerca i documenti più rilevanti e li formatta per l'iniezione
        nel prompt del modello.
        
        Args:
            query: Domanda dell'utente
            top_k: Numero documenti da includere
            
        Returns:
            Tupla (context_text, list_of_sources)
        """
        results = self.search(query, top_k)
        
        if not results:
            return "", []
        
        context_parts = []
        sources = []
        
        for i, result in enumerate(results, 1):
            text = result.get("text", "")
            metadata = result.get("metadata", {})
            source = metadata.get("filename", metadata.get("source", "Unknown"))
            
            context_parts.append(f"[Documento {i}: {source}]\n{text}")
            if source not in sources:
                sources.append(source)
        
        context_text = "\n\n---\n\n".join(context_parts)
        
        return context_text, sources
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Ritorna statistiche della knowledge base.

        v1.16.3 — il numero dei documenti viene dai dati registrati con
        l'indice, non dalla lista in memoria: dopo un riavvio la lista è vuota
        ma l'indice su disco c'è, e non si deve leggere «0 documenti».

        Returns:
            Dizionario con document_count, chunk_count, index (i dati
            registrati con l'indice, vedi rag/index_info.py), etc.
        """
        vs_stats = self.vector_store.get_stats()
        chunk_count = vs_stats.get("chunk_count", len(self.chunks))
        info = self.vector_store.get_index_info() if chunk_count else {}
        # la lista in memoria è dell'ultima sorgente indicizzata in questa
        # sessione, che può non essere l'indice in uso: vale solo senza ChromaDB
        in_memory = 0 if vs_stats.get("using_chromadb") else len(self.documents)

        return {
            "document_count": int(info.get("documents", in_memory)) if chunk_count else 0,
            "chunk_count": chunk_count,
            "total_chars": sum(len(d.content) for d in self.documents),
            "using_chromadb": vs_stats.get("using_chromadb", False),
            "last_indexed": info.get("at") or (self.last_indexed if chunk_count else None),
            "index_name": vs_stats.get("index_name"),   # v1.17.0 — la raccolta in uso
            "stale": bool(vs_stats.get("stale")),       # v1.17.0 — indice «da rifare»
            "persist_path": vs_stats.get("persist_path"),
            "embedding_model": vs_stats.get("embedding_model"),
            "embedding_unavailable": vs_stats.get("embedding_unavailable"),  # v1.16.1
            "index": info,  # v1.16.3
        }

    def is_indexed(self) -> bool:
        """
        Verifica se la knowledge base è indicizzata.
        
        Returns:
            True se ci sono chunks indicizzati
        """
        stats = self.get_stats()
        return stats.get("chunk_count", 0) > 0
    
    def clear(self):
        """Cancella l'indice in uso (v1.17.0: solo quello)."""
        self.documents = []
        self.chunks = []
        self.vector_store.clear()
        self.last_indexed = None
