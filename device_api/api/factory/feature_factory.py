from __future__ import annotations
import importlib
import pkgutil
from typing import Type, Any, List, Tuple
from ..core.base import FeatureBase
from ..core.versioning import Version, parse_version_from_module_name

def _list_available_versions(feature: str, release: str) -> List[Tuple[Version, str]]:
    """
    Returns list of (Version, module_name) for modules like v1_2_3 under:
    device_api.api.features.<feature>.<release>
    """
    pkg_name = f"device_api.api.features.{feature}.{release}"
    try:
        pkg = importlib.import_module(pkg_name)
    except ModuleNotFoundError:
        return []
    versions: List[Tuple[Version, str]] = []
    for m in pkgutil.iter_modules(pkg.__path__):
        v = parse_version_from_module_name(m.name)
        if v:
            versions.append((v, f"{pkg_name}.{m.name}"))
    return sorted(versions, key=lambda t: t[0])  # ascending

def _pick_version(available: List[Tuple[Version, str]], wanted: Version) -> Tuple[Version, str] | None:
    # pick the highest version <= wanted
    candidates = [t for t in available if t[0] <= wanted]
    if not candidates:
        return None
    return sorted(candidates, key=lambda t: t[0])[-1]

def _class_name(feature: str, v: Version) -> str:
    # send_traffic -> SendTraffic, v1_2_3 -> class SendTraffic_v1_2_3
    camel = "".join([p.capitalize() for p in feature.split("_")])
    return f"{camel}_v{v.major}_{v.minor}_{v.patch}"

def get_feature_class(feature: str, version: Version, release: str | None = None) -> Type[FeatureBase]:
    release = release or "default"

    available = _list_available_versions(feature, release)
    if not available:
        if release != "default":
            # fallback to default release
            available = _list_available_versions(feature, "default")
            release = "default"

    if not available:
        raise ModuleNotFoundError(f"No implementations found for feature '{feature}' in release '{release}' or default.")

    picked = _pick_version(available, version)
    if not picked:
        raise LookupError(
            f"No implementation <= requested version {version} "
            f"for feature '{feature}' in release '{release}'. "
            f"Available: {[str(v) for v,_ in available]}"
        )

    v, module_name = picked
    mod = importlib.import_module(module_name)
    cls_name = _class_name(feature, v)
    try:
        cls = getattr(mod, cls_name)
    except AttributeError as e:
        raise AttributeError(f"Module '{module_name}' missing class '{cls_name}'") from e

    if not issubclass(cls, FeatureBase):
        raise TypeError(f"Class '{cls_name}' must inherit from FeatureBase")
    return cls

def create_feature(feature: str, version: Version, release: str | None = None, **kwargs) -> FeatureBase:
    cls = get_feature_class(feature, version, release)
    return cls(**kwargs)  # kwargs for ctor if needed
# ... (existing imports & code) ...

def list_feature_versions(feature: str, release: str | None = None):
    """
    Returns a list of (Version, FeatureClass) tuples for a given feature and release.
    Falls back to 'default' release if no versions exist in the requested release.
    """
    release = release or "default"
    avail = _list_available_versions(feature, release)
    if not avail and release != "default":
        release = "default"
        avail = _list_available_versions(feature, release)

    out = []
    for v, module_name in avail:
        mod = importlib.import_module(module_name)
        cls_name = _class_name(feature, v)
        try:
            cls = getattr(mod, cls_name)
        except AttributeError as e:
            raise AttributeError(f"Module '{module_name}' missing class '{cls_name}'") from e
        out.append((v, cls))
    return out
