from __future__ import annotations
import os
import json
import time
import logging
from dataclasses import dataclass, field, asdict
from typing import Callable, Dict, List, Tuple, Any
import pytest

from device_api.api.core.versioning import Version
from device_api.api.core.base import FeatureContext
from device_api.api.devices import DeviceRegistry
from device_api.api.factory import get_feature_class, list_feature_versions

# -----------------------------
# CLI options (NEW: results-dir)
# -----------------------------
def pytest_addoption(parser: pytest.Parser):
    parser.addoption(
        "--release",
        action="store",
        default=os.getenv("API_RELEASE", "default"),
        help="API release to test (defaults to env API_RELEASE or 'default').",
    )
    parser.addoption(
        "--results-dir",
        action="store",
        default=os.getenv("RESULTS_DIR", "artifacts"),
        help="Folder to write run export JSON (default: artifacts/)",
    )

# -----------------------------
# Session-scoped release fixture
# -----------------------------
@pytest.fixture(scope="session")
def release(pytestconfig) -> str:
    return pytestconfig.getoption("--release")

@pytest.fixture(scope="session")
def results_dir(pytestconfig) -> str:
    path = pytestconfig.getoption("--results-dir")
    os.makedirs(path, exist_ok=True)
    return path

# -----------------------------
# Feature catalog & picker (unchanged)
# -----------------------------
@pytest.fixture(scope="session")
def feature_catalog(release: str) -> Dict[str, List[Tuple[Version, type]]]:
    catalog: Dict[str, List[Tuple[Version, type]]] = {}
    for feature in ("send_traffic", "receive_traffic", "imei"):
        versions = list_feature_versions(feature, release)
        catalog[feature] = versions
    return catalog

@pytest.fixture(scope="session")
def feature_picker(release: str) -> Callable[[str, Version], type]:
    def pick(feature: str, version: Version) -> type:
        return get_feature_class(feature, version, release=release)
    return pick

# -----------------------------
# Device fixtures (unchanged)
# -----------------------------
@pytest.fixture
def modem_device():
    ModemDeviceCls  = DeviceRegistry.create("modem")
    dev = ModemDeviceCls(name="modem-test", port="TEST")
    print(dev, type(dev))  
    dev.connect()
    try:
        yield dev
    finally:
        dev.disconnect()

@pytest.fixture
def router_device():
    RouterDeviceCls = DeviceRegistry.create("router")
    dev = RouterDeviceCls(name="router-test", mgmt_ip="127.0.0.1")
    dev.connect()
    try:
        yield dev
    finally:
        dev.disconnect()

# -----------------------------
# Per-feature factories (unchanged)
# -----------------------------
@pytest.fixture
def send_traffic(feature_picker):
    def _make(version: Version, **kwargs):
        cls = feature_picker("send_traffic", version)
        return cls(**kwargs)
    return _make

@pytest.fixture
def receive_traffic(feature_picker):
    def _make(version: Version, **kwargs):
        cls = feature_picker("receive_traffic", version)
        return cls(**kwargs)
    return _make

@pytest.fixture
def imei(feature_picker):
    def _make(version: Version, **kwargs):
        cls = feature_picker("imei", version)
        return cls(**kwargs)
    return _make

@pytest.fixture(scope="session")
def send_traffic_versions(feature_catalog) -> List[Version]:
    return [v for v, _ in feature_catalog.get("send_traffic", [])]

@pytest.fixture(scope="session")
def receive_traffic_versions(feature_catalog) -> List[Version]:
    return [v for v, _ in feature_catalog.get("receive_traffic", [])]

@pytest.fixture(scope="session")
def imei_versions(feature_catalog) -> List[Version]:
    return [v for v, _ in feature_catalog.get("imei", [])]

# # ======================================================
# # Result aggregation & ERROR log capture (NEW)
# # ======================================================

# @dataclass
# class TestResult:
#     nodeid: str
#     outcome: str = "unknown"   # "passed" | "failed" | "skipped"
#     error_logs: List[str] = field(default_factory=list)

# @dataclass
# class RunResults:
#     started_at: float = field(default_factory=time.time)
#     finished_at: float = 0.0
#     results: Dict[str, TestResult] = field(default_factory=dict)

#     def serialize(self) -> Dict[str, Any]:
#         return {
#             "started_at": self.started_at,
#             "finished_at": self.finished_at,
#             "duration_s": round(self.finished_at - self.started_at, 3) if self.finished_at else None,
#             "summary": {
#                 "total": len(self.results),
#                 "passed": sum(1 for r in self.results.values() if r.outcome == "passed"),
#                 "failed": sum(1 for r in self.results.values() if r.outcome == "failed"),
#                 "skipped": sum(1 for r in self.results.values() if r.outcome == "skipped"),
#             },
#             "tests": [
#                 {"nodeid": r.nodeid, "outcome": r.outcome, "error_logs": r.error_logs}
#                 for r in self.results.values()
#             ],
#         }

@pytest.fixture(scope="session")
def run_results() -> RunResults:
    return RunResults()

# class _ErrorBufferHandler(logging.Handler):
#     """Handler capturing only ERROR+ records as strings."""
#     def __init__(self, dst_list: List[str]):
#         super().__init__(level=logging.ERROR)
#         self._dst = dst_list
#         self._fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

#     def emit(self, record: logging.LogRecord) -> None:
#         try:
#             msg = self._fmt.format(record)
#         except Exception:
#             msg = f"{record.levelname} {record.name}: {record.getMessage()}"
#         self._dst.append(msg)

# @pytest.fixture(autouse=True)
# def _per_test_error_log_collector(request, run_results: RunResults):
#     """
#     Autouse fixture that attaches an ERROR-only handler for each test
#     and stores logs under its nodeid.
#     """
#     nodeid = request.node.nodeid
#     tr = run_results.results.setdefault(nodeid, TestResult(nodeid=nodeid))
#     handler = _ErrorBufferHandler(tr.error_logs)
#     root = logging.getLogger()
#     root.addHandler(handler)
#     try:
#         yield
#     finally:
#         root.removeHandler(handler)

# def pytest_runtest_logreport(report: pytest.TestReport, run_results: RunResults):
#     """
#     Capture outcome after the call phase. Attach failure longrepr as an error log.
#     """
#     if report.when != "call":
#         return
#     tr = run_results.results.setdefault(report.nodeid, TestResult(nodeid=report.nodeid))
#     tr.outcome = report.outcome
#     if report.outcome == "failed" and hasattr(report, "longreprtext"):
#         # add the assertion/traceback text as an error-log line
#         tr.error_logs.append(str(report.longreprtext))

# def pytest_sessionfinish(session: pytest.Session, exitstatus: int):
#     """
#     Write the export JSON at the end of the session.
#     """
#     config = session.config
#     results_dir = config.getoption("--results-dir")
#     os.makedirs(results_dir, exist_ok=True)

#     rr: RunResults = config._store.get("run_results", None) or None
#     # If not available via store, attempt to fetch via fixturemanager
#     if rr is None:
#         # safer: request the fixture value from FixtureManager
#         try:
#             rr = session._fixturemanager.getfixturedefs("run_results", session.nodeid)[0].func()
#         except Exception:
#             rr = RunResults()

#     # Prefer the session-scoped fixture instance if available
#     for plugin in session.config.pluginmanager._plugins:
#         if isinstance(plugin, RunResults):
#             rr = plugin

#     # We can locate the concrete fixture via session's 'getfixturevalue' on one node,
#     # but if not, we’ll search in our node results.
#     try:
#         rr = session.config.hook.pytest_namespace().get("run_results")  # may not exist
#     except Exception:
#         pass

#     # If the fixture was correctly created during testing, it should be in the item’s funcargs.
#     if hasattr(session, "items") and session.items:
#         first_item = session.items[0]
#         if "run_results" in getattr(first_item, "funcargs", {}):
#             rr = first_item.funcargs["run_results"]

#     if rr is None or not isinstance(rr, RunResults):
#         # Fallback: construct an empty results object
#         rr = RunResults()

#     rr.finished_at = time.time()

#     ts = time.strftime("%Y%m%d-%H%M%S", time.localtime(rr.finished_at))
#     out_path = os.path.join(results_dir, f"test_results-{ts}.json")
#     with open(out_path, "w", encoding="utf-8") as f:
#         json.dump(rr.serialize(), f, indent=2)
#     session.config._metadata = getattr(session.config, "_metadata", {})
#     print(f"\n==> Wrote test results export: {out_path}")
