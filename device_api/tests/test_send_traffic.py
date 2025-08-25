from __future__ import annotations
import pytest
from device_api.api.core.versioning import Version
from device_api.api.core.base import FeatureContext

def test_send_traffic_all_versions(send_traffic_versions, send_traffic, modem_device):
    """
    Smoke-test every available send_traffic implementation for basic behavior.
    Ensures execute() returns the number of bytes sent.
    """
    assert send_traffic_versions, "No send_traffic versions discovered"
    for v in send_traffic_versions:
        impl = send_traffic(v)
        ctx = FeatureContext(device=modem_device, params={"bytes": 8, "pattern": 0xAA})
        sent = impl.execute(ctx)
        assert sent == 8

def test_send_traffic_payload_semantics(send_traffic_versions, send_traffic, modem_device):
    """
    Verify payload pattern logic:
    - v1.0.0: sends zeros (pattern ignored)
    - v>=1.1.0: uses 'pattern' to fill payload
    """
    # Clear RX
    _ = modem_device.receive(10_000)

    for v in send_traffic_versions:
        # Send 4 bytes; try with pattern 0xAB (171)
        impl = send_traffic(v)
        ctx = FeatureContext(device=modem_device, params={"bytes": 4, "pattern": 0xAB})
        impl.execute(ctx)

        data = modem_device.receive(10_000)
        if (v.major, v.minor, v.patch) == (1, 0, 0):
            assert data == b"\x00" * 4, f"v{v} should send zeros"
        else:
            # For v>=1.1.0 test should send the pattern
            if (v.major, v.minor) >= (1, 1):
                assert data == bytes([0xAB]) * 4, f"v{v} should use pattern"
            else:
                # Future pre-1.1 minor variants would be treated as zeros by default
                assert data == b"\x00" * 4
