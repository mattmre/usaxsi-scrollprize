"""Drop-in command-line interface for VC3D `.tifxyz` bridging, Coons hole repair, and certification."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from scipy.ndimage import label

from sheetlock2d import __version__
from sheetlock2d.anchors import coons_patch_4border, measure_boundary_seam_error
from sheetlock2d.firewall import G13_VOLUME_Z
from sheetlock2d.io import FirewallZarrVolume, TifxyzSurface, read_tifxyz, write_tifxyz
from sheetlock2d.provenance import PINNED_UPSTREAM, runtime_provenance, write_json_atomic
from sheetlock2d.risk import compute_auroc, rank_patches_safest_first
from sheetlock2d.solver import SheetLockConfig, bridge_two_edges, bridge_wide_corridor
from sheetlock2d.wsm import load_atlas_surface_model


def repair_closed_holes_coons(surface: TifxyzSurface, *, max_hole_cells: int = 2500) -> tuple[TifxyzSurface, dict]:
    """Repair fully-bounded interior holes in a `.tifxyz` grid via exact 4-border float64 Coons patches.

    Development tests showed analytic Coons strictly outperforms CT-driven 4-edge solving on fully bounded
    holes of legacy 20-vox-stride `.tifxyz` meshes while guaranteeing 0.000 vox boundary seams.
    """
    valid = surface.mask.copy()
    x = surface.x.copy()
    y = surface.y.copy()
    z = surface.z.copy()
    H, W = valid.shape
    inv = ~valid
    labeled, n_comp = label(inv)

    repaired_holes: list[dict] = []
    for cid in range(1, n_comp + 1):
        ys, xs = np.where(labeled == cid)
        if ys.size == 0 or ys.size > max_hole_cells:
            continue
        r0, r1 = int(ys.min()), int(ys.max())
        c0, c1 = int(xs.min()), int(xs.max())
        # Must be strictly interior so all 4 bounding rings exist
        if r0 <= 0 or r1 >= H - 1 or c0 <= 0 or c1 >= W - 1:
            continue
        # Check complete valid border around bounding box [r0-1 .. r1+1, c0-1 .. c1+1]
        rr0, rr1, cc0, cc1 = r0 - 1, r1 + 1, c0 - 1, c1 + 1
        top_ok = valid[rr0, cc0 : cc1 + 1].all()
        bot_ok = valid[rr1, cc0 : cc1 + 1].all()
        lef_ok = valid[rr0 : rr1 + 1, cc0].all()
        rig_ok = valid[rr0 : rr1 + 1, cc1].all()
        if not (top_ok and bot_ok and lef_ok and rig_ok):
            continue

        zyx = np.stack([z, y, x], axis=-1)
        left_e = zyx[rr0 : rr1 + 1, cc0, :]
        right_e = zyx[rr0 : rr1 + 1, cc1, :]
        top_e = zyx[rr0, cc0 : cc1 + 1, :]
        bot_e = zyx[rr1, cc0 : cc1 + 1, :]
        patch = coons_patch_4border(left_e, right_e, top_e, bot_e)
        seam = measure_boundary_seam_error(patch, left_e, right_e, top_zyx=top_e, bottom_zyx=bot_e)

        sub_missing = ~valid[rr0 : rr1 + 1, cc0 : cc1 + 1]
        z_sub = z[rr0 : rr1 + 1, cc0 : cc1 + 1]
        y_sub = y[rr0 : rr1 + 1, cc0 : cc1 + 1]
        x_sub = x[rr0 : rr1 + 1, cc0 : cc1 + 1]
        z_sub[sub_missing] = patch[..., 0][sub_missing]
        y_sub[sub_missing] = patch[..., 1][sub_missing]
        x_sub[sub_missing] = patch[..., 2][sub_missing]
        valid[rr0 : rr1 + 1, cc0 : cc1 + 1] |= sub_missing
        repaired_holes.append(
            {
                "bbox_rc": [rr0, rr1, cc0, cc1],
                "filled_cells": int(sub_missing.sum()),
                "seam_error_vox": round(seam, 6),
            }
        )

    out_surf = TifxyzSurface(x=x, y=y, z=z, mask=valid, meta=dict(surface.meta))
    report = {
        "total_holes_repaired": len(repaired_holes),
        "total_cells_filled": int(sum(h["filled_cells"] for h in repaired_holes)),
        "max_seam_error_vox": max((h["seam_error_vox"] for h in repaired_holes), default=0.0),
        "holes": repaired_holes,
    }
    return out_surf, report


def _cmd_info(_args: argparse.Namespace) -> int:
    cfg = SheetLockConfig()
    payload = {
        "package": "sheetlock2d",
        "version": __version__,
        "frozen_config_sha256": cfg.sha256(),
        "g13_protected_scrolls": sorted(G13_VOLUME_Z.keys()),
        "pinned_upstream": PINNED_UPSTREAM,
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_repair_holes(args: argparse.Namespace) -> int:
    surf = read_tifxyz(args.in_tifxyz)
    repaired, report = repair_closed_holes_coons(surf, max_hole_cells=args.max_hole_cells)
    out_path = write_tifxyz(repaired, args.out_tifxyz, overwrite=args.overwrite)
    report["input"] = str(args.in_tifxyz)
    report["output"] = str(out_path)
    if args.report:
        write_json_atomic(args.report, report)
    print(json.dumps(report, indent=2))
    return 0


def _cmd_bridge_tifxyz(args: argparse.Namespace) -> int:
    surf = read_tifxyz(args.in_tifxyz)
    r0, r1, c0, c1 = args.roi
    H, W = surf.shape
    if not (0 <= r0 < r1 < H and 0 <= c0 < c1 < W):
        raise ValueError(f"ROI {(r0, r1, c0, c1)} out of bounds for surface shape {(H, W)}")

    zyx = surf.zyx()
    left_zyx = zyx[r0 : r1 + 1, c0, :]
    right_zyx = zyx[r0 : r1 + 1, c1, :]
    if not (surf.mask[r0 : r1 + 1, c0].all() and surf.mask[r0 : r1 + 1, c1].all()):
        raise ValueError("Left and right ROI boundary columns must be 100% valid anchor vertices.")

    nv = c1 - c0 + 1
    vol = FirewallZarrVolume(args.volume, scroll=args.scroll, strict_unknown=args.strict_firewall)
    model, device = load_atlas_surface_model(
        args.ckpt, device=args.device, villa_root=args.villa_root, verify_hash=not args.no_verify_hash
    )
    cfg = SheetLockConfig()

    span_vox = float(np.linalg.norm(right_zyx[len(left_zyx) // 2] - left_zyx[len(left_zyx) // 2]))
    use_mc = bool(args.multicube) or span_vox > 160.0
    if use_mc:
        pred_zyx, seam = bridge_wide_corridor(
            left_zyx, right_zyx, vol, model, device, nv=nv, voxel_um=args.voxel_um, cfg=cfg
        )
        accepted = True
        risk_payload: dict = {"mode": "multicube_corridor", "span_vox": round(span_vox, 2)}
    else:
        res = bridge_two_edges(
            left_zyx,
            right_zyx,
            vol,
            model,
            device,
            nv=nv,
            voxel_um=args.voxel_um,
            max_risk=args.abstain_above,
            cfg=cfg,
        )
        arm_map = {
            "hybrid": res.sheetlock_hybrid_zyx,
            "subvoxel": res.sheetlock_subvoxel_zyx,
            "decoder_pinned": res.decoder_pinned_zyx,
        }
        pred_zyx = arm_map[args.mode]
        seam = measure_boundary_seam_error(pred_zyx, left_zyx, right_zyx)
        accepted = res.risk.accepted
        risk_payload = {
            "mode": args.mode,
            "span_vox": round(span_vox, 2),
            "risk_score": round(res.risk.risk_score, 4),
            "graph_dec_disagree_p90": round(res.risk.graph_dec_disagree_p90, 4),
            "abstain_above": args.abstain_above,
            "accepted": accepted,
            "dw_left_vox": round(res.dw_left_vox, 3),
            "dw_right_vox": round(res.dw_right_vox, 3),
        }

    out_x, out_y, out_z = surf.x.copy(), surf.y.copy(), surf.z.copy()
    out_mask = surf.mask.copy()
    if accepted:
        out_z[r0 : r1 + 1, c0 : c1 + 1] = pred_zyx[..., 0]
        out_y[r0 : r1 + 1, c0 : c1 + 1] = pred_zyx[..., 1]
        out_x[r0 : r1 + 1, c0 : c1 + 1] = pred_zyx[..., 2]
        out_mask[r0 : r1 + 1, c0 : c1 + 1] = True

    out_surf = TifxyzSurface(x=out_x, y=out_y, z=out_z, mask=out_mask, meta=dict(surf.meta))
    out_dir = write_tifxyz(out_surf, args.out_tifxyz, overwrite=args.overwrite)
    receipt = {
        "provenance": runtime_provenance({"frozen_config_sha256": cfg.sha256()}),
        "input": str(args.in_tifxyz),
        "output": str(out_dir),
        "scroll": args.scroll,
        "voxel_um": args.voxel_um,
        "roi_r0_r1_c0_c1": list(args.roi),
        "seam_error_vox": round(seam, 6),
        "bridge": risk_payload,
    }
    if args.report:
        write_json_atomic(args.report, receipt)
    print(json.dumps(receipt, indent=2))
    return 0


def _cmd_certify(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.receipt).read_text(encoding="utf-8"))
    patches = data.get("patches", [])
    if not patches:
        raise ValueError(f"No 'patches' list found in {args.receipt}")
    key = args.risk_key
    ranked = rank_patches_safest_first(patches, score_key=key, id_key="id")
    n = len(ranked)

    arm = args.arm
    labels = [bool(p["methods"][arm]["ew8"]) for p in ranked if arm in p.get("methods", {})]
    scores = [float(p[key]) for p in ranked if arm in p.get("methods", {})]
    auroc = compute_auroc(labels, scores) if labels else float("nan")

    cuts = {}
    for frac in args.keep_fracs:
        k = max(1, int(round(frac * n)))
        kept = ranked[:k]
        ms = [p["methods"][arm] for p in kept if arm in p.get("methods", {})]
        cuts[f"keep_{int(round(frac * 100))}pct"] = {
            "kept_n": len(kept),
            "tau_max_risk": round(float(kept[-1][key]), 4),
            "mae": round(float(np.mean([m["mae_n"] for m in ms])), 3) if ms else None,
            "ew8_count": int(sum(bool(m["ew8"]) for m in ms)) if ms else None,
            "ew8_rate": round(float(np.mean([bool(m["ew8"]) for m in ms])), 4) if ms else None,
        }

    out = {"receipt": str(args.receipt), "arm": arm, "risk_key": key, "n_patches": n, "auroc_ew8": round(auroc, 4), "cuts": cuts}
    print(json.dumps(out, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sheetlock2d", description="Boundary-pinned sub-voxel 2D bridger & safety certificate for VC3D .tifxyz surfaces.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Print package version, frozen config SHA-256, and pinned upstream provenance.")
    p_info.set_defaults(func=_cmd_info)

    p_rep = sub.add_parser("repair-holes", help="Repair fully-bounded 4-edge interior holes in a .tifxyz surface via exact Coons interpolation.")
    p_rep.add_argument("in_tifxyz", help="Input VC3D .tifxyz directory")
    p_rep.add_argument("out_tifxyz", help="Output VC3D .tifxyz directory")
    p_rep.add_argument("--max-hole-cells", type=int, default=2500)
    p_rep.add_argument("--report", type=str, default=None, help="Optional JSON receipt output path")
    p_rep.add_argument("--overwrite", action="store_true")
    p_rep.set_defaults(func=_cmd_repair_holes)

    p_br = sub.add_parser("bridge-tifxyz", help="Bridge a 2-edge ROI in a VC3D .tifxyz surface using frozen AtlasSurfaceModel + SheetLock-2D.")
    p_br.add_argument("--in-tifxyz", required=True, help="Input VC3D .tifxyz directory")
    p_br.add_argument("--out-tifxyz", required=True, help="Output VC3D .tifxyz directory")
    p_br.add_argument("--volume", required=True, help="Local path or HTTP URL to OME-Zarr volume")
    p_br.add_argument("--scroll", required=True, help="Scroll ID for mandatory G13 firewall enforcement (e.g. PHercParis4)")
    p_br.add_argument("--roi", nargs=4, type=int, required=True, metavar=("R0", "R1", "C0", "C1"), help="Grid ROI [r0..r1, c0..c1] to bridge between columns c0 and c1")
    p_br.add_argument("--voxel-um", type=float, default=9.36, help="Native CT voxel size in microns (default 9.36)")
    p_br.add_argument("--mode", choices=("hybrid", "subvoxel", "decoder_pinned"), default="hybrid")
    p_br.add_argument("--abstain-above", type=float, default=None, help="Optional max disagreement risk threshold (e.g. 0.777)")
    p_br.add_argument("--multicube", action="store_true", help="Force 2-cube overlapping corridor mode for wide >160 vox gaps")
    p_br.add_argument("--ckpt", type=str, default=None, help="Local path to atlas_joint_192_v4_step9000.pt (auto-downloads if omitted)")
    p_br.add_argument("--villa-root", type=str, default=None, help="Path to pinned ScrollPrize/villa checkout")
    p_br.add_argument("--device", type=str, default=None, help="cpu or cuda")
    p_br.add_argument("--no-verify-hash", action="store_true", help="Skip checkpoint SHA-256 verification")
    p_br.add_argument("--strict-firewall", action="store_true", help="Reject unknown scroll IDs")
    p_br.add_argument("--report", type=str, default=None)
    p_br.add_argument("--overwrite", action="store_true")
    p_br.set_defaults(func=_cmd_bridge_tifxyz)

    p_cert = sub.add_parser("certify", help="Evaluate ascending single-feature disagreement certificate on a JSON benchmark receipt.")
    p_cert.add_argument("receipt", help="Path to JSON benchmark receipt containing 'patches'")
    p_cert.add_argument("--arm", type=str, default="sheetlock_2d_hybrid_subvoxel")
    p_cert.add_argument("--risk-key", type=str, default="risk_single")
    p_cert.add_argument("--keep-fracs", nargs="+", type=float, default=[1.0, 0.85, 0.75])
    p_cert.set_defaults(func=_cmd_certify)

    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
