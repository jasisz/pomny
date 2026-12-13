"""Pomny: a small language where the program says what can happen and what may be asked, and memory follows from that."""
from .syntax import Program, PomnyError
from .derive import Memory
from .runtime import World

__all__ = ["Program", "Memory", "World", "PomnyError", "load"]
__version__ = "0.1.0a1"


def load(path):
    with open(path, encoding="utf-8") as f:
        return Memory(Program(f.read()))
