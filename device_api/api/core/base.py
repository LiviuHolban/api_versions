from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Protocol

# ---- Devices ----
class Device(ABC):
    @abstractmethod
    def connect(self) -> None: 
        pass
    @abstractmethod
    def disconnect(self) -> None: 
        pass

# Example device capabilities for network/modem type devices
class TrafficCapable(Protocol):
    def send(self, data: bytes) -> int: ...
    def receive(self, max_bytes: int) -> bytes: ...

class ImeiCapable(Protocol):
    def get_imei(self) -> str: ...

# ---- Feature API ----
@dataclass(frozen=True)
class FeatureContext:
    device: Device
    params: Dict[str, Any]

class FeatureBase(ABC):
    """
    All feature implementations should inherit from their feature-specific
    base (e.g., SendTrafficBase), which itself inherits from FeatureBase.
    """
    @abstractmethod
    def execute(self, ctx: FeatureContext) -> Any: ...
