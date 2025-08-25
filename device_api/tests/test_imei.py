from __future__ import annotations
from device_api.api.core.base import FeatureContext
from device_api.api.core.versioning import Version

def test_imei_all_versions(imei_versions, imei, modem_device):
    assert imei_versions, "No imei versions discovered"
    for v in imei_versions:
        impl = imei(v)
        ctx = FeatureContext(device=modem_device, params={})
        value = impl.execute(ctx)
        assert isinstance(value, str)
        assert len(value) >= 14  # IMEI-like length; stub returns 15
        assert value.isdigit()
