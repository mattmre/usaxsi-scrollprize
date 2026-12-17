"""Streaming z-ROI & crop-local CLI for RectoCube-3D (`rectocube3d infer-zroi`)."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import time
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np


MAX_PLAUSIBLE_Z = 100000
MAX_PYRAMID_LEVEL = 8
MIN_CROP_VOX = 192


def compute_tile_starts(length: int, crop: int, stride: int) -> List[int]:
    if length <= 0:
        raise ValueError(f"length must be > 0, got {length}")
    if crop <= 0 or stride <= 0 or stride > crop:
        raise ValueError(f"Invalid crop={crop}, stride={stride}")
    if length <= crop:
        return [0]
    starts = list(range(0, length - crop + 1, stride))
    if starts[-1] + crop < length:
        starts.append(length - crop)
    return starts


def validate_crop_physical_limit(crop_vox: int, voxel_size_um: float, limit_mm: float = 2.50) -> float:
    """Enforce the 3D Ink Prize hard inference crop support limit (<= 2.5 mm) and finite positive spacing."""
    if not isinstance(crop_vox, int) or crop_vox <= 0:
        raise ValueError(f"crop must be a positive integer, got {crop_vox!r}")
    if not (math.isfinite(float(voxel_size_um)) and float(voxel_size_um) > 0.0):
        raise ValueError(f"voxel_um must be finite and > 0, got {voxel_size_um!r}")
    side_mm = float(crop_vox) * float(voxel_size_um) / 1000.0
    if side_mm > limit_mm + 1e-6:
        raise ValueError(
            f"Crop support {crop_vox} vox * {voxel_size_um:.3f} um = {side_mm:.3f} mm "
            f"EXCEEDS 3D Ink Prize limit {limit_mm:.2f} mm!"
        )
    return side_mm


def validate_cli_args(args: argparse.Namespace) -> float:
    """Validate ALL CLI invariants up front (including in --dry-run!)."""
    if args.level < 0 or args.level > MAX_PYRAMID_LEVEL:
        raise ValueError(f"--level must be in [0, {MAX_PYRAMID_LEVEL}], got {args.level}")
    if args.crop < MIN_CROP_VOX:
        raise ValueError(f"--crop must be >= {MIN_CROP_VOX} (surface_m7 patch size), got {args.crop}")
    if args.stride <= 0 or args.stride > args.crop:
        raise ValueError(f"Invalid --stride {args.stride} for --crop {args.crop}")
    if args.z_start is not None and (args.z_start < 0 or args.z_start >= MAX_PLAUSIBLE_Z):
        raise ValueError(f"--z-start must be in [0, {MAX_PLAUSIBLE_Z}), got {args.z_start}")
    if args.z_stop is not None and (args.z_stop <= 0 or args.z_stop > MAX_PLAUSIBLE_Z):
        raise ValueError(f"--z-stop must be in (0, {MAX_PLAUSIBLE_Z}], got {args.z_stop}")
    if args.z_start is not None and args.z_stop is not None and args.z_stop <= args.z_start:
        raise ValueError(f"--z-stop ({args.z_stop}) must be > --z-start ({args.z_start})")
    if args.y_block <= 0 or args.y_block % 64 != 0:
        raise ValueError(f"--y-block must be a positive multiple of 64, got {args.y_block}")
    if not (math.isfinite(args.heartbeat_sec) and args.heartbeat_sec > 0):
        raise ValueError(f"--heartbeat-sec must be finite and > 0, got {args.heartbeat_sec}")
    return validate_crop_physical_limit(args.crop, args.voxel_um)


def resolve_effective_voxel_um(user_voxel_um: float, zattrs_voxel_um: Optional[float], crop_vox: int) -> Tuple[float, float]:
    """Cross-check user spacing against authoritative OME-Zarr multiscale metadata."""
    if zattrs_voxel_um is not None:
        if user_voxel_um < zattrs_voxel_um * 0.99:
            raise ValueError(
                f"--voxel-um ({user_voxel_um:.4f}) understates OME-Zarr .zattrs multiscale spacing "
                f"({zattrs_voxel_um:.4f}); refusing to risk exceeding 2.5 mm physical crop limit"
            )
        eff = max(float(user_voxel_um), float(zattrs_voxel_um))
    else:
        eff = float(user_voxel_um)
    return eff, validate_crop_physical_limit(crop_vox, eff)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="rectocube3d",
        description="RectoCube-3D: Crop-local (<=2.5 mm) 3D ink detection without global segmentation",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    inf = sub.add_parser("infer-zroi", help="Run deterministic streaming 3D ink inference on a z-ROI or full volume")
    inf.add_argument("--input", required=True, help="OME-Zarr URL or local path")
    inf.add_argument("--level", type=int, default=0, help="Multiscale Zarr level (default: 0)")
    inf.add_argument("--voxel-um", type=float, default=9.362, help="Isotropic voxel size in microns (default: 9.362)")
    inf.add_argument("--z-start", type=int, default=None, help="Inclusive start z slice (omit for full volume)")
    inf.add_argument("--z-stop", type=int, default=None, help="Exclusive stop z slice (omit for full volume)")
    inf.add_argument("--umbilicus", default=None, help="Exception-1 umbilicus JSON/CSV/TXT URL or path")
    inf.add_argument("--crop", type=int, default=256, help="3D cube side in voxels (must satisfy <= 2.5 mm)")
    inf.add_argument("--stride", type=int, default=192, help="Overlap stride in voxels (Exception-2 Hann^3 blend)")
    inf.add_argument("--y-block", type=int, default=512, help="Bounded Y-stripe accumulator height (multiple of 64)")
    inf.add_argument("--output", required=True, help="Output directory (writes ink.ome.zarr + blocks.jsonl)")
    inf.add_argument("--device", default="cuda:0", help="Torch device (default: cuda:0)")
    inf.add_argument("--precision", choices=("auto", "bf16", "fp16", "fp32"), default="auto")
    inf.add_argument("--heartbeat-sec", type=float, default=25.0, help="Heartbeat print interval in seconds")
    inf.add_argument("--resume", action="store_true", help="Resume from verified on-disk OME-Zarr block hashes")
    inf.add_argument("--local-files-only", action="store_true", help="Use cached HF weights strictly offline")
    inf.add_argument("--dry-run", action="store_true", help="Validate arguments, physical <=2.5mm limit, and exit")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "infer-zroi":
        from rectocube3d.models import weights_lock_sha256
        from rectocube3d.peeling import RectoCubeConfig

        cfg = RectoCubeConfig()
        side_mm = validate_cli_args(args)
        eff_voxel_um = float(args.voxel_um)
        dry_vol_shape = None
        if not (args.input.startswith("http://") or args.input.startswith("https://")) and Path(args.input).exists():
            from rectocube3d.io import RetrySafeZarr3D

            vol_chk = RetrySafeZarr3D(args.input, level=args.level)
            dry_vol_shape = list(vol_chk.shape)
            eff_voxel_um, side_mm = resolve_effective_voxel_um(args.voxel_um, vol_chk.voxel_um_from_zattrs, args.crop)
            if args.crop > min(vol_chk.shape):
                raise ValueError(f"crop={args.crop} exceeds volume dimension {vol_chk.shape}")
            if args.z_start is not None and args.z_start >= vol_chk.shape[0]:
                raise ValueError(f"--z-start ({args.z_start}) >= volume Z ({vol_chk.shape[0]})")
            if args.z_stop is not None and args.z_stop > vol_chk.shape[0]:
                raise ValueError(f"--z-stop ({args.z_stop}) > volume Z ({vol_chk.shape[0]})")

        plan = {
            "version": "0.1.0rc2",
            "input": args.input,
            "level": args.level,
            "voxel_um": eff_voxel_um,
            "crop_vox": args.crop,
            "crop_mm": round(side_mm, 4),
            "stride_vox": args.stride,
            "y_block": args.y_block,
            "z_range": [args.z_start, args.z_stop],
            "polarity_frozen": "toward_umbilicus",
            "umbilicus": args.umbilicus or "volume_center_fallback",
            "precision": args.precision,
            "engine_config": dataclasses.asdict(cfg),
            "weights_lock_sha256": weights_lock_sha256(),
        }
        if dry_vol_shape is not None:
            plan["volume_shape"] = dry_vol_shape
        plan["config_sha256"] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
        if args.dry_run:
            print(json.dumps(plan, indent=2))
            return 0

        import torch
        from rectocube3d.engine import infer_single_cube
        from rectocube3d.io import RetrySafeZarr3D, UmbilicusAxis
        from rectocube3d.models import KoineEnsembleRunner, load_surface_m7, resolve_precision, run_m7_cube
        from rectocube3d.streaming import stream_zroi_rolling

        out_dir = Path(args.output)
        out_dir.mkdir(parents=True, exist_ok=True)
        device = torch.device(args.device if torch.cuda.is_available() else "cpu")
        use_bf16, prec_lbl = resolve_precision(args.precision, device)
        vol = RetrySafeZarr3D(args.input, level=args.level)
        eff_voxel_um, side_mm = resolve_effective_voxel_um(args.voxel_um, vol.voxel_um_from_zattrs, args.crop)
        Z, Y, X = vol.shape
        if args.crop > min(Z, Y, X):
            raise ValueError(f"crop={args.crop} exceeds volume dimension {vol.shape}")
        if args.z_start is not None and args.z_start >= Z:
            raise ValueError(f"--z-start ({args.z_start}) >= volume Z ({Z})")
        if args.z_stop is not None and args.z_stop > Z:
            raise ValueError(f"--z-stop ({args.z_stop}) > volume Z ({Z})")
        umb = (
            UmbilicusAxis.from_url_or_path(args.umbilicus)
            if args.umbilicus
            else UmbilicusAxis.from_volume_center_fallback(vol.shape)
        )
        m7_net, m7_patch = load_surface_m7(device, local_files_only=args.local_files_only)
        koine = KoineEnsembleRunner(device, use_bf16=use_bf16, local_files_only=args.local_files_only)

        runtime_plan = {
            **plan,
            "voxel_um": eff_voxel_um,
            "crop_mm": round(side_mm, 4),
            "volume_shape": list(vol.shape),
            "zattrs_voxel_um": vol.voxel_um_from_zattrs,
            "umbilicus_is_fallback": umb.is_fallback,
            "umbilicus_sha256": umb.digest_sha256(),
            "precision_effective": prec_lbl,
        }
        runtime_plan.pop("config_sha256", None)
        runtime_config_sha = hashlib.sha256(json.dumps(runtime_plan, sort_keys=True).encode()).hexdigest()
        runtime_plan["config_sha256"] = runtime_config_sha

        t0 = time.time()
        state = {"done": 0, "last_hb": t0}

        def _cube_fn(oz: int, oy: int, ox: int):
            cube = vol.read_cube(oz, oy, ox, args.crop, args.crop, args.crop)
            if float((cube > 0).mean()) < 0.05:
                zeros = np.zeros_like(cube, dtype=np.float32)
                return zeros, zeros
            umb_xy, _ = umb.axis_xy_at_z(oz + args.crop / 2.0)
            pm7 = run_m7_cube(m7_net, cube, m7_patch, device, use_bf16, precision_label=prec_lbl)
            ink, wt, _ = infer_single_cube(
                cube, pm7, umb_xy, np.array([oz, oy, ox], np.float32), koine, device, cfg
            )
            state["done"] += 1
            now = time.time()
            if now - state["last_hb"] >= args.heartbeat_sec:
                mvox_s = (state["done"] * (args.crop ** 3) / 1e6) / max(now - t0, 1e-3)
                print(
                    f"[rectocube3d] cubes={state['done']} | {mvox_s:.2f} Mvox/s | failed_chunks={vol.failed_chunks} | sparse_404={vol.sparse_missing_chunks}",
                    flush=True,
                )
                state["last_hb"] = now
            return ink, wt

        summary = stream_zroi_rolling(
            vol.shape,
            _cube_fn,
            out_dir,
            crop=args.crop,
            stride=args.stride,
            z_chunk=64,
            xy_chunk=64,
            y_block=args.y_block,
            voxel_um=eff_voxel_um,
            z_start=args.z_start,
            z_stop=args.z_stop,
            resume=args.resume,
            config_sha256=runtime_config_sha,
        )
        summary["umbilicus_is_fallback"] = umb.is_fallback
        summary["umbilicus_max_extrap_vox"] = round(float(umb.max_extrap_vox), 3)
        summary["umbilicus_extrap_queries"] = int(umb.extrap_queries)
        summary["sparse_missing_chunks"] = int(vol.sparse_missing_chunks)
        summary["failed_chunks"] = int(vol.failed_chunks)
        summary["config_sha256"] = runtime_config_sha
        (out_dir / "run_plan.json").write_text(json.dumps(runtime_plan, indent=2), encoding="utf-8")
        (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2), flush=True)
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
