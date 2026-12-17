"""Mandatory G13 3D-Ink / Grand Prize Data Firewall test suite."""
from __future__ import annotations

import pytest

from sheetlock2d.firewall import (
    G13_VOLUME_Z,
    G13_Z_LIMIT,
    FirewallViolation,
    assert_region_allowed,
    canonicalize_scroll_id,
    check_region_allowed,
)


def test_all_13_protected_scrolls_exact_boundary():
    assert len(G13_VOLUME_Z) == 13
    for scroll, z_total in G13_VOLUME_Z.items():
        limit = (z_total * 2) // 3
        assert G13_Z_LIMIT[scroll] == limit
        # Boundary - 1 allowed
        res_ok = assert_region_allowed(scroll, limit - 1)
        assert res_ok.allowed is True
        # Exact boundary rejected
        with pytest.raises(FirewallViolation):
            assert_region_allowed(scroll, limit)
        # Boundary + 1 rejected
        with pytest.raises(FirewallViolation):
            assert_region_allowed(scroll, limit + 1)


def test_halo_and_resampling_and_chunk_boundary_rejection():
    scroll = "PHerc0800"
    limit = G13_Z_LIMIT[scroll]
    # Base coordinate below limit, but halo crosses limit -> MUST REJECT
    with pytest.raises(FirewallViolation):
        assert_region_allowed(scroll, limit - 20, halo_voxels=25)
    # Resampled L1 scale (2x to L0) crosses limit -> MUST REJECT
    with pytest.raises(FirewallViolation):
        assert_region_allowed(scroll, (limit // 2) + 5, z_scale_to_l0=2.0)
    # Chunk boundary rounding (128-vox chunks) crosses limit -> MUST REJECT
    chunk_start = (limit // 128) * 128
    with pytest.raises(FirewallViolation):
        assert_region_allowed(scroll, chunk_start + 1, chunk_size_z=128)
    # Strictly inside previous chunk -> ALLOWED
    assert assert_region_allowed(scroll, chunk_start - 1, chunk_size_z=128).allowed is True


def test_aliases_sealed_f4_and_unknown_quarantine():
    assert canonicalize_scroll_id("pherc_800") == "PHerc0800"
    assert canonicalize_scroll_id("PHERC 0800") == "PHerc0800"
    with pytest.raises(FirewallViolation):
        assert_region_allowed("pherc_800", G13_Z_LIMIT["PHerc0800"])

    for alias in ("F4", "fragment4", "Fragment_4", "PHercF4"):
        with pytest.raises(FirewallViolation):
            assert_region_allowed(alias, 10)

    # Unprotected classic scrolls allowed by default, quarantined in strict_unknown mode
    assert check_region_allowed("PHercParis4", 12000).allowed is True
    assert check_region_allowed("PHercUnknown999", 100, strict_unknown=True).allowed is False
    with pytest.raises(FirewallViolation):
        assert_region_allowed("", 10)
