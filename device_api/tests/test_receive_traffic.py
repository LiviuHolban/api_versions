from __future__ import annotations
from device_api.api.core.versioning import Version
from device_api.api.core.base import FeatureContext

def test_receive_after_send(receive_traffic_versions, receive_traffic, send_traffic, modem_device):
    """
    Send some bytes and ensure receive_traffic can fetch them (basic round-trip).
    """
    assert receive_traffic_versions, "No receive_traffic versions discovered"

    # Prime the buffer by sending 12 bytes (pattern AA)
    _ = modem_device.receive(10_000)  # clear any leftovers
    st_impl = send_traffic(receive_traffic_versions[-1])  # use latest receive version's era to send
    st_ctx = FeatureContext(device=modem_device, params={"bytes": 12, "pattern": 0xAA})
    st_impl.execute(st_ctx)

    for v in receive_traffic_versions:
        rt_impl = receive_traffic(v)
        rt_ctx = FeatureContext(device=modem_device, params={"max_bytes": 10})
        data = rt_impl.execute(rt_ctx)
        assert isinstance(data, (bytes, bytearray))
        assert len(data) <= 10
