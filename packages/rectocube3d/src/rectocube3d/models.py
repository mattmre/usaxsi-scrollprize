"""Permissive-license (Apache-2.0 / MIT) pinned model loaders for RectoCube-3D.

All weights are pinned in `weights.lock.json` by immutable Hugging Face commit revision,
exact byte size, and SHA-256 digest verified BEFORE checkpoint deserialization:
  - `scrollprize/surface_m7_nnunet` (Apache-2.0)
  - `domenicor046/reader-v4` (MIT)
  - `domenicor046/reader-v3` (MIT)
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from huggingface_hub import hf_hub_download

WEIGHTS_LOCK_PATH = Path(__file__).with_name("weights.lock.json")


def load_weights_lock(lock_path: Optional[Path] = None) -> Dict[str, Any]:
    path = lock_path or WEIGHTS_LOCK_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def weights_lock_sha256(lock_path: Optional[Path] = None) -> str:
    path = lock_path or WEIGHTS_LOCK_PATH
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_file_streaming(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            buf = fh.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def verify_and_fetch_pinned(
    model_key: str,
    filename: str,
    lock: Optional[Dict[str, Any]] = None,
    local_files_only: bool = False,
) -> Path:
    """Download a pinned model file at its immutable revision and verify size + SHA-256 before loading."""
    lock_data = lock or load_weights_lock()
    spec = lock_data["models"][model_key]
    fspec = spec["files"][filename]
    local_p = Path(
        hf_hub_download(
            repo_id=spec["repo_id"],
            filename=filename,
            revision=spec["revision"],
            local_files_only=local_files_only,
        )
    )
    actual_size = local_p.stat().st_size
    exp_size = fspec.get("size")
    if exp_size is not None and actual_size != int(exp_size):
        raise RuntimeError(
            f"Weight size mismatch for {model_key}/{filename}: expected {exp_size} bytes, got {actual_size}"
        )
    exp_sha = fspec.get("sha256")
    if not isinstance(exp_sha, str) or len(exp_sha) != 64:
        raise RuntimeError(
            f"Refusing unpinned weight {model_key}/{filename}: weights.lock.json must specify a 64-char sha256"
        )
    actual_sha = sha256_file_streaming(local_p)
    if actual_sha != exp_sha:
        raise RuntimeError(
            f"Weight SHA-256 mismatch for {model_key}/{filename}: expected {exp_sha}, got {actual_sha}"
        )
    return local_p


def resolve_precision(precision: str, device: torch.device) -> Tuple[bool, str]:
    """Return (use_bf16, effective_label). BF16 is strictly gated on SM >= 8.0."""
    if device.type != "cuda":
        return False, "fp32"
    major = torch.cuda.get_device_capability(device)[0]
    if precision == "bf16":
        if major < 8:
            raise RuntimeError(f"Requested bf16 on SM {major}.x GPU; requires SM >= 8.0")
        return True, "bf16"
    if precision == "fp32":
        return False, "fp32"
    if precision == "fp16":
        return False, "fp16_m7_fp32_koine"
    return (major >= 8), ("bf16" if major >= 8 else "fp16_m7_fp32_koine")


def load_surface_m7(device: torch.device, local_files_only: bool = False):
    from pydoc import locate

    plans_p = verify_and_fetch_pinned("surface_m7_nnunet", "plans.json", local_files_only=local_files_only)
    ckpt_p = verify_and_fetch_pinned(
        "surface_m7_nnunet", "fold_0/checkpoint_best.pth", local_files_only=local_files_only
    )
    plans = json.loads(plans_p.read_text(encoding="utf-8"))
    cfg = plans["configurations"]["3d_fullres"]
    arch_cfg = cfg["architecture"]
    net_cls = locate(arch_cfg["network_class_name"])
    if net_cls is None:
        raise ImportError(
            f"Could not locate m7 architecture class '{arch_cfg['network_class_name']}'. "
            "Install `dynamic-network-architectures`."
        )
    kw = dict(arch_cfg["arch_kwargs"])
    for k in arch_cfg.get("_kw_requires_import", []):
        if k in kw and isinstance(kw[k], str):
            kw[k] = locate(kw[k])
    net = net_cls(input_channels=1, num_classes=2, **kw)
    ck = torch.load(ckpt_p, map_location="cpu", weights_only=False)
    sd = {
        k.replace("_orig_mod.", "").replace("module.", ""): v
        for k, v in (ck.get("network_weights") or ck.get("model") or ck).items()
    }
    net.load_state_dict(sd, strict=True)
    return net.to(device).eval(), tuple(int(x) for x in cfg["patch_size"])


def run_m7_cube(
    net: nn.Module,
    cube_256: np.ndarray,
    patch_sz: Tuple[int, int, int],
    device: torch.device,
    use_bf16: bool,
    precision_label: str = "auto",
) -> torch.Tensor:
    """Run surface_m7_nnunet across a 3D crop and return GPU-resident probability tensor."""
    arr = torch.from_numpy(cube_256.astype(np.float32)).to(device)
    nz = arr[arr > 0]
    if nz.numel() < 100:
        return torch.zeros_like(arr)
    norm = (arr - nz.mean()) / nz.std().clamp_min(1e-4)
    D, H, W = norm.shape
    pd, ph, pw = patch_sz
    if D < pd or H < ph or W < pw:
        raise ValueError(f"Cube shape {(D, H, W)} smaller than m7 patch_size {(pd, ph, pw)}")
    w1d = torch.from_numpy(np.maximum(np.hanning(pd + 2)[1:-1], 0.05).astype(np.float32)).to(device)
    win = w1d[:, None, None] * w1d[None, :, None] * w1d[None, None, :]
    acc = torch.zeros((D, H, W), dtype=torch.float32, device=device)
    cnt = torch.zeros((D, H, W), dtype=torch.float32, device=device)
    coords = [(z0, y0, x0) for z0 in (0, D - pd) for y0 in (0, H - ph) for x0 in (0, W - pw)]
    bs = 4 if use_bf16 else 1
    use_amp = (device.type == "cuda") and (precision_label != "fp32")
    amp_dtype = torch.bfloat16 if use_bf16 else torch.float16
    for i in range(0, len(coords), bs):
        sub_c = coords[i : i + bs]
        bx = torch.stack([norm[z0 : z0 + pd, y0 : y0 + ph, x0 : x0 + pw] for z0, y0, x0 in sub_c], dim=0).unsqueeze(1)
        with torch.no_grad(), torch.amp.autocast("cuda", dtype=amp_dtype, enabled=use_amp):
            out = net(bx)
            if isinstance(out, (list, tuple)):
                out = out[0]
            pr = torch.softmax(out.float(), dim=1)[:, 1]
        for j, (z0, y0, x0) in enumerate(sub_c):
            acc[z0 : z0 + pd, y0 : y0 + ph, x0 : x0 + pw] += pr[j] * win
            cnt[z0 : z0 + pd, y0 : y0 + ph, x0 : x0 + pw] += win
    return acc / cnt.clamp_min(1e-6)


def load_koine(model_key: str, filename: str, device: torch.device, local_files_only: bool = False) -> nn.Module:
    from koine_machines.models.make_model import make_model

    cp = verify_and_fetch_pinned(model_key, filename, local_files_only=local_files_only)
    ck = torch.load(cp, map_location="cpu", weights_only=False)
    m = make_model(ck["config"])
    sd = {k.replace("_orig_mod.", ""): v for k, v in (ck.get("ema_model") or ck.get("model")).items()}
    missing, unexpected = m.load_state_dict(sd, strict=False)
    if missing:
        raise RuntimeError(f"Incompatible checkpoint for {model_key}/{filename}: missing keys {missing[:5]}")
    if unexpected:
        # Only allow benign non-model metadata keys if any; fail on unexpected weight tensors
        bad_unexp = [k for k in unexpected if not k.startswith("criterion.")]
        if bad_unexp:
            raise RuntimeError(f"Unexpected weights in {model_key}/{filename}: {bad_unexp[:5]}")
    return m.to(device).eval()


class KoineEnsembleRunner:
    """Runs matched 2-way 90-deg TTA reader-v4 + reader-v3 ensemble on rectified slabs."""

    def __init__(
        self,
        device: torch.device,
        use_bf16: bool,
        v4_weight: float = 0.45,
        v3_weight: float = 0.55,
        local_files_only: bool = False,
    ):
        self.device = device
        self.use_bf16 = use_bf16
        self.v4_weight = v4_weight
        self.v3_weight = v3_weight
        self.m_v4 = load_koine("reader_v4", "reader-v4.pth", device, local_files_only=local_files_only)
        self.m_v3 = load_koine("reader_v3", "reader-v3.pth", device, local_files_only=local_files_only)
        self.batch_sz = 16 if use_bf16 else 4

    def _infer_one(self, net: nn.Module, slabs_t: torch.Tensor) -> torch.Tensor:
        out_all = []
        with torch.no_grad():
            for i in range(0, slabs_t.shape[0], self.batch_sz):
                x = slabs_t[i : i + self.batch_sz].unsqueeze(1)
                if self.use_bf16 and self.device.type == "cuda":
                    with torch.amp.autocast("cuda", dtype=torch.bfloat16):
                        o = net(x)
                else:
                    o = net(x)
                if isinstance(o, dict):
                    o = next(iter(o.values()))
                if isinstance(o, (list, tuple)):
                    o = o[0]
                if o.ndim == 5:
                    o = o[:, 0, o.shape[2] // 2]
                elif o.ndim == 4:
                    o = o[:, 0]
                out_all.append(torch.sigmoid(torch.nan_to_num(o.float(), nan=-10.0, posinf=10.0, neginf=-10.0)))
        return torch.cat(out_all, dim=0)

    def __call__(self, slabs_pos: torch.Tensor) -> torch.Tensor:
        slabs_90 = torch.rot90(slabs_pos, 1, dims=(2, 3))
        p4 = 0.5 * (
            self._infer_one(self.m_v4, slabs_pos)
            + torch.rot90(self._infer_one(self.m_v4, slabs_90), 3, dims=(1, 2))
        )
        p3 = 0.5 * (
            self._infer_one(self.m_v3, slabs_pos)
            + torch.rot90(self._infer_one(self.m_v3, slabs_90), 3, dims=(1, 2))
        )
        return self.v4_weight * p4 + self.v3_weight * p3
