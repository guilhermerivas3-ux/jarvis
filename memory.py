import os
import json
import hashlib
import logging
from datetime import datetime
from typing import List, Dict

log = logging.getLogger("jarvis.memory")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "memory_db")
HIST_PATH = os.path.join(BASE_DIR, "history.json")
PROFILE_PATH = os.path.join(BASE_DIR, "profile_memory.json")
SUMMARY_PATH = os.path.join(BASE_DIR, "summary_memory.json")

_chroma = None
_mem_col = None


def _ensure_json(path: str, default):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f, ensure_ascii=False, indent=2)


_ensure_json(PROFILE_PATH, {"facts": []})
_ensure_json(SUMMARY_PATH, {"summaries": []})


def _init_db():
    global _chroma, _mem_col
    if _chroma is not None:
        return

    try:
        import chromadb

        try:
            _chroma = chromadb.PersistentClient(path=DB_PATH)
        except AttributeError:
            _chroma = chromadb.Client(
                settings=chromadb.config.Settings(
                    persist_directory=DB_PATH,
                    anonymized_telemetry=False,
                )
            )

        _mem_col = _chroma.get_or_create_collection("jarvis_memory")
        log.info("✓ ChromaDB iniciado em %s (memórias: %d)", DB_PATH, _mem_col.count())
    except ImportError:
        log.warning("chromadb não instalado. Memória semântica ficará desativada.")
        _chroma = None
        _mem_col = None
    except Exception as e:
        log.warning("ChromaDB falhou: %s", e)
        _chroma = None
        _mem_col = None


def _uid(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def save_memory(text: str, metadata: dict = None) -> None:
    _init_db()
    if _mem_col is None or not text.strip():
        return

    try:
        uid = _uid(text)
        try:
            existing = _mem_col.get(ids=[uid])
            if existing and existing.get("ids"):
                return
        except Exception:
            pass

        _mem_col.add(
            documents=[text],
            ids=[uid],
            metadatas=[{**(metadata or {}), "ts": datetime.now().isoformat()}],
        )
    except Exception as e:
        log.warning("save_memory erro: %s", e)


def remember_fact(text: str) -> None:
    text = text.strip()
    if not text:
        return

    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        facts = data.get("facts", [])
        if text not in facts:
            facts.append(text)

        data["facts"] = facts[-50:]

        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log.warning("remember_fact erro: %s", e)


def save_summary(text: str) -> None:
    text = text.strip()
    if not text:
        return

    try:
        with open(SUMMARY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        arr = data.get("summaries", [])
        arr.append(text)
        data["summaries"] = arr[-80:]

        with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log.warning("save_summary erro: %s", e)


def recall_memory(query: str, n: int = 4) -> str:
    _init_db()
    parts = []

    # fatos estáveis
    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            profile = json.load(f)
        facts = profile.get("facts", [])[-10:]
        if facts:
            parts.append("Fatos importantes do usuário:\n" + "\n".join(f"• {x}" for x in facts))
    except Exception:
        pass

    # resumos recentes
    try:
        with open(SUMMARY_PATH, "r", encoding="utf-8") as f:
            summaries = json.load(f).get("summaries", [])[-5:]
        if summaries:
            parts.append("Resumo recente:\n" + "\n".join(f"• {x}" for x in summaries))
    except Exception:
        pass

    # memória semântica
    if _mem_col is not None and query.strip():
        try:
            count = _mem_col.count()
            if count > 0:
                results = _mem_col.query(query_texts=[query], n_results=min(n, count))
                docs = results.get("documents", [[]])[0]
                if docs:
                    parts.append("Memórias relacionadas:\n" + "\n".join(f"• {d}" for d in docs))
        except Exception as e:
            log.warning("recall_memory erro: %s", e)

    return "\n\n".join(parts).strip()


def memory_count() -> int:
    _init_db()
    if _mem_col is None:
        return 0
    try:
        return _mem_col.count()
    except Exception:
        return 0


def _load_history() -> List[Dict]:
    try:
        if os.path.exists(HIST_PATH):
            with open(HIST_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception as e:
        log.warning("Erro ao carregar histórico: %s", e)
    return []


def _save_history(data: List[Dict]) -> None:
    try:
        with open(HIST_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log.warning("save_history erro: %s", e)


def create_session() -> str:
    sessions = _load_history()
    sid = datetime.now().strftime("session_%Y%m%d_%H%M%S")
    sessions.append(
        {
            "id": sid,
            "title": f"Conversa {datetime.now().strftime('%d/%m %H:%M')}",
            "messages": [],
            "created_at": datetime.now().isoformat(),
        }
    )
    _save_history(sessions)
    log.info("Nova sessão: %s", sid)
    return sid


def add_message(session_id: str, role: str, content: str) -> None:
    sessions = _load_history()

    for s in sessions:
        if s["id"] == session_id:
            s["messages"].append(
                {
                    "role": role,
                    "content": str(content),
                    "ts": datetime.now().strftime("%H:%M"),
                }
            )

            if role == "user" and s.get("title", "").startswith("Conversa"):
                text = str(content)
                s["title"] = text[:40] + ("…" if len(text) > 40 else "")
            break

    _save_history(sessions)


def get_sessions() -> List[Dict]:
    return list(reversed(_load_history()))


def get_session_messages(session_id: str) -> List[Dict]:
    for s in _load_history():
        if s["id"] == session_id:
            return s.get("messages", [])
    return []


def delete_session(session_id: str) -> None:
    sessions = [s for s in _load_history() if s["id"] != session_id]
    _save_history(sessions)
    log.info("Sessão deletada: %s", session_id)


def rename_session(session_id: str, new_title: str) -> None:
    sessions = _load_history()
    for s in sessions:
        if s["id"] == session_id:
            s["title"] = new_title.strip() or s["title"]
            break
    _save_history(sessions)