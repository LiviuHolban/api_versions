from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True, order=True)
class Version:
    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

    @staticmethod
    def from_dict(d: dict) -> "Version":
        return Version(int(d["major"]), int(d["minor"]), int(d["patch"]))

def parse_version_from_module_name(name: str) -> Version | None:
    # expects "vM_m_p"
    if not name.startswith("v"):
        return None
    try:
        m, n, p = name[1:].split("_")
        return Version(int(m), int(n), int(p))
    except Exception:
        return None
