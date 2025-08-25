from __future__ import annotations
from ..core.registry import Registry
from .modem.device import ModemDevice
from .router.device import RouterDevice

DeviceRegistry = Registry()
# DeviceRegistry.register("modem", lambda **kw: ModemDevice(**kw))
# DeviceRegistry.register("router", lambda **kw: RouterDevice(**kw))

DeviceRegistry.register("modem",  ModemDevice)
DeviceRegistry.register("router", RouterDevice)
