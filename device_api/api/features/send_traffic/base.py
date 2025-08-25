from __future__ import annotations
from ...core.base import FeatureBase, FeatureContext, TrafficCapable

class SendTrafficBase(FeatureBase):
    """Base for send_traffic feature."""
    def execute(self, ctx: FeatureContext) -> int:
        # Default behavior: send 'bytes' of zeroes
        dev: TrafficCapable = ctx.device  # type: ignore
        count: int = int(ctx.params.get("bytes", 0))
        data = bytes(count)
        return dev.send(data)
