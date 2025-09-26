from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


DEFAULT_FILE = "memory.json"
APP_DIR = "hyprai"


def _config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(Path.home(), ".config")
    p = Path(base) / APP_DIR
    p.mkdir(parents=True, exist_ok=True)
    return p


def _file_path() -> Path:
    return _config_dir() / DEFAULT_FILE


def _default_store() -> Dict[str, Any]:
    return {"entities": {}}


def load_store() -> Dict[str, Any]:
    fp = _file_path()
    if not fp.exists():
        return _default_store()
    try:
        with fp.open("r", encoding="utf-8") as f:
            data = json.load(f)
            if (
                isinstance(data, dict)
                and "entities" in data
                and isinstance(data["entities"], dict)
            ):
                return data
            return _default_store()
    except Exception:
        # Corrupt file -> start fresh
        return _default_store()


def save_store(store: Dict[str, Any]) -> None:
    fp = _file_path()
    tmp = fp.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)
    tmp.replace(fp)


def _norm(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s


def _norm_key(s: str) -> str:
    s = _norm(s)
    return s.replace(" ", "_")


def set_value(subject: str, predicate: str, value: str) -> None:
    store = load_store()
    entities: Dict[str, Any] = store.setdefault("entities", {})
    sub_key = _norm_key(subject)
    pred_key = _norm_key(predicate)
    entity = entities.setdefault(sub_key, {})
    if not isinstance(entity, dict):
        entities[sub_key] = {}
        entity = entities[sub_key]
    entity[pred_key] = value
    save_store(store)


def get_value(subject: str, predicate: Optional[str] = None) -> Optional[Any]:
    store = load_store()
    entities: Dict[str, Any] = store.get("entities", {})
    sub_key = _norm_key(subject)
    entity = entities.get(sub_key)
    if entity is None:
        return None
    if predicate is None:
        return entity
    pred_key = _norm_key(predicate)
    if isinstance(entity, dict):
        return entity.get(pred_key)
    return None


def delete_value(query: str) -> bool:
    """Delete an entity or a property. Accepts formats:
    - "subject" -> delete entity
    - "subject.property" -> delete property
    - "property of subject" -> delete property
    """
    store = load_store()
    entities: Dict[str, Any] = store.get("entities", {})

    q = _norm(query)
    m = re.match(r"^(?P<subject>[^.]+)\.(?P<predicate>.+)$", q)
    if not m:
        m = re.match(r"^(?P<predicate>[^ ]+)\s+of\s+(?P<subject>.+)$", q)
    if m:
        sub = _norm_key(m.group("subject"))
        pred = _norm_key(m.group("predicate"))
        if (
            sub in entities
            and isinstance(entities[sub], dict)
            and pred in entities[sub]
        ):
            del entities[sub][pred]
            save_store(store)
            return True
        return False
    # Delete entity
    sub = _norm_key(q)
    if sub in entities:
        del entities[sub]
        save_store(store)
        return True
    return False


def find(term: str) -> Dict[str, Any]:
    """Search entities and properties by substring (case-insensitive)."""
    t = _norm(term)
    store = load_store()
    entities: Dict[str, Any] = store.get("entities", {})
    results: Dict[str, Any] = {}
    for sub, props in entities.items():
        sub_h = sub.replace("_", " ")
        if t in sub_h:
            results[sub] = props
            continue
        if isinstance(props, dict):
            for k, v in props.items():
                if t in (k.replace("_", " ")) or (isinstance(v, str) and t in _norm(v)):
                    results.setdefault(sub, {})[k] = v
    return results


@dataclass
class LearnOutcome:
    subject: str
    predicate: str
    value: str


def _parse_learn(statement: str) -> Optional[LearnOutcome]:
    s = statement.strip()
    # Patterns
    patterns = [
        # "my earpods name is JBL WAVE BEAM"
        r"^my\s+(?P<subject>.+?)\s+name\s+is\s+(?P<value>.+)$",
        # "earpods name is JBL WAVE BEAM"
        r"^(?P<subject>.+?)\s+name\s+is\s+(?P<value>.+)$",
        # "name of earpods is JBL WAVE BEAM"
        r"^name\s+of\s+(?P<subject>.+?)\s+is\s+(?P<value>.+)$",
        # "set earpods name to JBL WAVE BEAM"
        r"^set\s+(?P<subject>.+?)\s+(?P<predicate>\w[\w\s-]*)\s+to\s+(?P<value>.+)$",
        # "my earpods is JBL WAVE BEAM" (store as _value)
        r"^my\s+(?P<subject>.+?)\s+is\s+(?P<value>.+)$",
        # "earpods is JBL WAVE BEAM" (store as _value)
        r"^(?P<subject>.+?)\s+is\s+(?P<value>.+)$",
    ]
    for i, pat in enumerate(patterns):
        m = re.match(pat, s, re.IGNORECASE)
        if not m:
            continue
        gd = m.groupdict()
        subject = gd.get("subject", "").strip()
        value = gd.get("value", "").strip()
        if i == 3:  # set subject predicate to value
            predicate = gd.get("predicate", "").strip()
        elif i in (0, 1, 2):
            predicate = "name"
        else:
            predicate = "_value"
        if subject and predicate and value:
            return LearnOutcome(subject=subject, predicate=predicate, value=value)
    return None


def learn(statement: str) -> Optional[LearnOutcome]:
    parsed = _parse_learn(statement)
    if not parsed:
        return None
    set_value(parsed.subject, parsed.predicate, parsed.value)
    return parsed
