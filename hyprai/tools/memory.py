from __future__ import annotations

from typing import Any, Optional

from langchain.tools import tool

from hyprai.utils import memory as mem


def _ok(msg: str) -> str:
    return msg


def _err(msg: str) -> str:
    return f"Error: {msg}"


@tool
def memory_set(subject: str, predicate: str, value: str) -> str:
    """Set a memory: subject, predicate -> value. Example: (earpods, name, JBL WAVE BEAM)."""
    mem.set_value(subject, predicate, value)
    return _ok("Saved")


@tool
def memory_get(subject: str, predicate: str = "") -> str:
    """Get a memory. If predicate is empty, returns all properties for subject."""
    pred = predicate or None
    res = mem.get_value(subject, pred)
    return str(res) if res is not None else _err("Not found")


@tool
def memory_find(term: str) -> str:
    """Search memory by substring across subjects, properties, and values."""
    return str(mem.find(term))


@tool
def memory_learn(statement: str) -> str:
    """Parse a natural phrase and save. Examples:
    - my earpods name is JBL WAVE BEAM
    - set earpods color to black
    - earpods is JBL WAVE BEAM (stores under _value)
    """
    out = mem.learn(statement)
    return (
        _ok(f"Saved: {out.subject}.{out.predicate} = {out.value}")
        if out
        else _err("Could not parse statement")
    )


@tool
def memory_delete(query: str) -> str:
    """Delete a memory: "subject" or "subject.property" or "property of subject"."""
    ok = mem.delete_value(query)
    return _ok("Deleted") if ok else _err("Nothing to delete")


TOOLS = [
    memory_set,
    memory_get,
    memory_find,
    memory_learn,
    memory_delete,
]
