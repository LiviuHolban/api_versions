# device_api/api/features/send_traffic/default/v1_1_0.py
import logging
from .v1_0_0 import SendTraffic_v1_0_0
from ....core.base import FeatureContext
logger = logging.getLogger(__name__)

class SendTraffic_v1_1_0(SendTraffic_v1_0_0):
    """
    Patch update: preserves behavior, could include bugfixes/logging.
    Inherits patch>patch from 1.0.0.
    """

    def execute(self, ctx: FeatureContext) -> int:
        dev = ctx.device  # type: ignore
        count = int(ctx.params.get("bytes", 0))
        if count < 0:
            logger.error("Negative 'bytes' parameter: %s", count)
            raise ValueError("bytes must be >= 0")
        pattern: int = int(ctx.params.get("pattern", 0xAB)) & 0xFF
        data = bytes([pattern]) * count
        return dev.send(data)
