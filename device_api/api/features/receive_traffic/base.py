from __future__ import annotations
from ...core.base import FeatureBase, FeatureContext, TrafficCapable

class ReceiveTrafficBase(FeatureBase):
    def execute(self, ctx: FeatureContext) -> bytes:
        dev: TrafficCapable = ctx.device  # type: ignore
        max_bytes: int = int(ctx.params.get("max_bytes", 1024))
        return dev.receive(max_bytes)
