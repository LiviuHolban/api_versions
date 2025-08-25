from __future__ import annotations
from typing import Callable, Dict, Type, TypeVar
from threading import RLock

T = TypeVar("T")

class Registry:
    def __init__(self):
        self._lock = RLock()
        self._creators: Dict[str, Callable[..., T]] = {}

    def register(self, key: str, creator: Callable[..., T]) -> None:
        with self._lock:
            self._creators[key] = creator

    def create(self, key: str, **kwargs):
        with self._lock:
            if key not in self._creators:
                raise KeyError(f"Unknown key '{key}'. Available: {list(self._creators)}")
            return self._creators[key]

    def keys(self):
        with self._lock:
            return tuple(self._creators.keys())
