# device_api/api/devices/modem/device.py
import logging
logger = logging.getLogger(__name__)

# from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from ...core.base import Device

@dataclass
class ModemDevice(Device):
    name: str
    port: str
    connected: bool = False
    _rx_buffer: bytearray = field(default_factory=bytearray)

    def connect(self) -> None:
        # In real life: open serial/TCP/USB, etc.
        self.connected = True
        print(f"[{self.name}] Connected on {self.port}")

    def disconnect(self) -> None:
        self.connected = False
        print(f"[{self.name}] Disconnected")

    # Traffic-like capabilities
    def send(self, data: bytes) -> int:
        if not self.connected:
            raise RuntimeError("Device not connected")
        # loopback into rx for demo
        self._rx_buffer.extend(data)
        print(f"[{self.name}] Sent {len(data)} bytes")
        return len(data)

    def receive(self, max_bytes: int) -> bytes:
        if not self.connected:
            raise RuntimeError("Device not connected")
        n = min(max_bytes, len(self._rx_buffer))
        out = bytes(self._rx_buffer[:n])
        del self._rx_buffer[:n]
        print(f"[{self.name}] Received {len(out)} bytes")
        return out

    def get_imei(self) -> str:
        # stubbed
        return "490154203237518"

def send(self, data: bytes) -> int:
    if not self.connected:
        logger.error("Attempted to send while disconnected")
        raise RuntimeError("Device not connected")
    # ...
