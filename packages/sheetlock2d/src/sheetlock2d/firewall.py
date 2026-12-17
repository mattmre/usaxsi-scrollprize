"""G13 3D-Ink / Grand Prize Data Firewall.

Enforces the ScrollPrize/villa 3D Ink Detection Prize spatial reservation:
the highest-z third ``[floor(2 * Z / 3), Z)`` of the 13 protected Grand Prize
volumes is strictly excluded from training, calibration, label derivation, and
benchmark evaluation (including any receptive-field halo, resampled cube extent,
chunk fetch, or registration uncertainty). Sealed Fragment 4 (F4) is always
rejected.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Exact full-resolution Z dimensions of the 13 Grand Prize protected scrolls.
G13_VOLUME_Z: dict[str, int] = {
    "PHerc1447": 24297,
    "PHerc0211": 19416,
    "PHerc0125": 20840,
    "PHerc0191": 18977,
    "PHerc0257": 18872,
    "PHerc0268": 14833,
    "PHerc0358": 14744,
    "PHerc0800": 24298,
    "PHerc0813": 16993,
    "PHerc0826": 16920,
    "PHerc1203": 18977,
    "PHerc1218": 23247,
    "PHerc1545": 20961,
}

G13_Z_LIMIT: dict[str, int] = {
    scroll: (z_total * 2) // 3 for scroll, z_total in G13_VOLUME_Z.items()
}

SEALED_IDENTIFIERS: frozenset[str] = frozenset({"F4", "FRAGMENT4", "PHERCF4"})


class FirewallViolation(RuntimeError):
    """Raised when an operation attempts to access a reserved or sealed region."""


@dataclass(frozen=True)
class FirewallCheckResult:
    allowed: bool
    scroll_canonical: str
    z_limit: int | None
    z_max_effective: float
    reason: str


def canonicalize_scroll_id(scroll: str) -> str:
    """Normalize scroll aliases (e.g. 'pherc_0800', 'PHerc 800') to canonical form."""
    if not scroll or not scroll.strip():
        raise FirewallViolation("Empty scroll identifier is quarantined by G13 firewall.")
    s = re.sub(r"[\s_\-]+", "", scroll.strip())
    upper = s.upper()
    if upper in SEALED_IDENTIFIERS or upper.startswith("FRAGMENT4") or upper == "F4":
        return "F4"
    m = re.fullmatch(r"PHERC0*(\d+)([A-Z0-9]*)", upper)
    if m:
        digits, suffix = m.group(1), m.group(2)
        if len(digits) < 4:
            digits = digits.zfill(4)
        return f"PHerc{digits}{suffix}"
    return s


def check_region_allowed(
    scroll: str,
    z_max_voxel: float,
    *,
    halo_voxels: float = 0.0,
    registration_margin: float = 0.0,
    chunk_size_z: int = 0,
    z_scale_to_l0: float = 1.0,
    strict_unknown: bool = False,
) -> FirewallCheckResult:
    """Check whether physical support up to ``z_max_voxel`` clears the G13 firewall.

    When ``chunk_size_z > 0``, rounds the physical fetch extent up to the next
    chunk boundary so no chunk intersecting ``[floor(2Z/3), Z)`` can be fetched.
    """
    canon = canonicalize_scroll_id(scroll)
    if canon == "F4":
        return FirewallCheckResult(
            allowed=False,
            scroll_canonical=canon,
            z_limit=0,
            z_max_effective=float(z_max_voxel),
            reason="Sealed Fragment 4 (F4) is strictly prohibited.",
        )

    eff_z = (float(z_max_voxel) + float(halo_voxels) + float(registration_margin)) * float(z_scale_to_l0)
    if chunk_size_z > 0:
        cz = int(chunk_size_z)
        chunk_idx = int(eff_z) // cz
        eff_z = float((chunk_idx + 1) * cz - 1)

    lim = G13_Z_LIMIT.get(canon)
    if lim is None:
        if strict_unknown:
            return FirewallCheckResult(
                allowed=False,
                scroll_canonical=canon,
                z_limit=None,
                z_max_effective=eff_z,
                reason=f"Unknown scroll '{scroll}' quarantined in strict_unknown mode.",
            )
        return FirewallCheckResult(
            allowed=True,
            scroll_canonical=canon,
            z_limit=None,
            z_max_effective=eff_z,
            reason="Scroll not in G13 reserved set.",
        )

    if eff_z >= float(lim):
        return FirewallCheckResult(
            allowed=False,
            scroll_canonical=canon,
            z_limit=lim,
            z_max_effective=eff_z,
            reason=(
                f"G13 firewall violation on {canon}: effective z_max={eff_z:.1f} "
                f">= reserved limit floor(2*{G13_VOLUME_Z[canon]}/3)={lim}."
            ),
        )

    return FirewallCheckResult(
        allowed=True,
        scroll_canonical=canon,
        z_limit=lim,
        z_max_effective=eff_z,
        reason=f"Cleared G13 firewall on {canon} (effective z_max={eff_z:.1f} < {lim}).",
    )


def assert_region_allowed(
    scroll: str,
    z_max_voxel: float,
    *,
    halo_voxels: float = 0.0,
    registration_margin: float = 0.0,
    chunk_size_z: int = 0,
    z_scale_to_l0: float = 1.0,
    strict_unknown: bool = False,
) -> FirewallCheckResult:
    """Raise ``FirewallViolation`` if the requested region intersects a reserved zone."""
    res = check_region_allowed(
        scroll,
        z_max_voxel,
        halo_voxels=halo_voxels,
        registration_margin=registration_margin,
        chunk_size_z=chunk_size_z,
        z_scale_to_l0=z_scale_to_l0,
        strict_unknown=strict_unknown,
    )
    if not res.allowed:
        raise FirewallViolation(res.reason)
    return res
