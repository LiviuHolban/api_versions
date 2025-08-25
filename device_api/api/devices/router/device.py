from __future__ import annotations
from dataclasses import dataclass
from ...core.base import Device

@dataclass
class RouterDevice(Device):
    name: str
    mgmt_ip: str
    connected: bool = False

    def connect(self) -> None:
        self.connected = True
        print(f"[{self.name}] Connected to {self.mgmt_ip}")

    def disconnect(self) -> None:
        self.connected = False
        print(f"[{self.name}] Disconnected")
