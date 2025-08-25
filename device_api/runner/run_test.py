from __future__ import annotations
import argparse
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List

from device_api.api.core.base import FeatureContext
from device_api.api.core.versioning import Version
from device_api.api.factory.feature_factory import create_feature
from device_api.api.devices import DeviceRegistry

class _ErrorBufferHandler(logging.Handler):
    def __init__(self, dst_list: List[str]):
        super().__init__(level=logging.ERROR)
        self._dst = dst_list
        self._fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self._fmt.format(record)
        except Exception:
            msg = f"{record.levelname} {record.name}: {record.getMessage()}"
        self._dst.append(msg)

def run_from_spec(spec: Dict[str, Any], results_dir: str = "artifacts") -> str:
    os.makedirs(results_dir, exist_ok=True)
    started_at = time.time()

    # Configure root logger (INFO for console; ERROR captured by buffer)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
    )
    run_error_logs: List[str] = []
    err_handler = _ErrorBufferHandler(run_error_logs)
    logging.getLogger().addHandler(err_handler)

    # Prepare export structure
    export: Dict[str, Any] = {
        "started_at": started_at,
        "release": spec.get("release", "default"),
        "summary": {"actions": 0, "devices": 0, "passed": 0, "failed": 0},
        "actions": [],   # list of {feature, version, devices: [{name, outcome, error_logs: [...] }]}
        "error_logs": run_error_logs,  # run-level error logs
        "spec": spec,    # include the spec for traceability
    }

    release = spec.get("release", "default")

    # 1) Create & connect devices
    devices = {}
    for d in spec.get("devices", []):
        name = d["name"]
        dev_type = d["type"]
        params = d.get("connection", {})
        device = DeviceRegistry.create(dev_type, name=name, **params)
        device.connect()
        devices[name] = device
    export["summary"]["devices"] = len(devices)

    # 2) Execute actions
    for action in spec.get("actions", []):
        feature = action["feature"]
        v = Version.from_dict(action["version"])
        params = action.get("params", {})
        per_device = action.get("devices", list(devices.keys()))
        export["summary"]["actions"] += 1

        act_rec = {
            "feature": feature,
            "version": str(v),
            "release": release,
            "devices": []
        }

        try:
            impl = create_feature(feature, v, release=release)
        except Exception as e:
            logging.getLogger(__name__).error("Failed to create feature '%s' v%s: %s", feature, v, e)
            # mark all devices as failed for this action
            for dev_name in per_device:
                act_rec["devices"].append({
                    "name": dev_name,
                    "outcome": "failed",
                    "error_logs": [f"Factory error: {e!r}"]
                })
                export["summary"]["failed"] += 1
            export["actions"].append(act_rec)
            continue

        # Execute per device with dedicated error log buffer
        for dev_name in per_device:
            device = devices[dev_name]
            dev_errs: List[str] = []
            dev_handler = _ErrorBufferHandler(dev_errs)
            logging.getLogger().addHandler(dev_handler)
            try:
                ctx = FeatureContext(device=device, params=params)
                _ = impl.execute(ctx)
                act_rec["devices"].append({
                    "name": dev_name,
                    "outcome": "passed",
                    "error_logs": []  # empty because passed; we only keep ERROR entries
                })
                export["summary"]["passed"] += 1
            except Exception as e:
                logging.getLogger(__name__).error(
                    "Action '%s' v%s failed on device '%s': %s", feature, v, dev_name, e
                )
                act_rec["devices"].append({
                    "name": dev_name,
                    "outcome": "failed",
                    "error_logs": dev_errs[:]  # captured error logs for this device/action
                })
                export["summary"]["failed"] += 1
            finally:
                logging.getLogger().removeHandler(dev_handler)

        export["actions"].append(act_rec)

    # 3) Disconnect devices
    for dev in devices.values():
        try:
            dev.disconnect()
        except Exception as e:
            logging.getLogger(__name__).error("Error during disconnect: %s", e)

    # 4) Write export JSON
    finished_at = time.time()
    export["finished_at"] = finished_at
    export["duration_s"] = round(finished_at - started_at, 3)

    ts = time.strftime("%Y%m%d-%H%M%S", time.localtime(finished_at))
    out_path = os.path.join(results_dir, f"test_results-{ts}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(export, f, indent=2)

    logging.getLogger(__name__).info("Wrote run export to %s", out_path)
    logging.getLogger().removeHandler(err_handler)
    return out_path

def main():
    parser = argparse.ArgumentParser(description="Run feature tests from spec.")
    parser.add_argument("spec", help="Path to JSON spec file")
    parser.add_argument("--results-dir", default=os.getenv("RESULTS_DIR", "artifacts"),
                        help="Folder to write run export JSON (default: artifacts/)")
    args = parser.parse_args()
    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)
    out_path = run_from_spec(spec, results_dir=args.results_dir)
    print(f"==> Export: {out_path}")

if __name__ == "__main__":
    main()
