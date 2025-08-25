from __future__ import annotations
from ...core.base import FeatureBase, FeatureContext, ImeiCapable

class ImeiBase(FeatureBase):
    def execute(self, ctx: FeatureContext) -> str:
        dev: ImeiCapable = ctx.device  # type: ignore
        return dev.get_imei()
