"""Pinned upstream revisions, weight SHA-256 verification, and receipt provenance."""
from __future__ import annotations

import hashlib
import json
import platform
import time
from pathlib import Path
from typing import Any

PINNED_UPSTREAM: dict[str, dict[str, str]] = {
    "villa": {
        "repo": "https://github.com/ScrollPrize/villa.git",
        "commit": "e1fc3e4328d60b4e46c02f604e4ad1378db816dd",
    },
    "foldbridge": {
        "repo": "https://github.com/ScrollPrize/villa.git",
        "commit": "400ed8b72d6e7c418981f3f0d6b523ce5d193724",
        "header_path": "volume-cartographer/core/include/vc/core/util/FoldBridgeCore.hpp",
        "header_sha256": "8b96b64a26a7d818bcd38ace9c873723b5bdda0088a25fd27c75ee8426885330",
    },
    "atlas_15k": {
        "hf_repo": "Qualzz20/ATLAS-15k",
        "revision": "fabd0c5496d5584a5f4c5783ee60d471198e182f",
    },
    "winding_surface_model": {
        "hf_repo": "scrollprize/winding_surface_model",
        "revision": "dcd02fe36a8dcc9bdda35c8b0b70106681e73992",
        "filename": "atlas_joint_192_v4_step9000.pt",
        "sha256": "812916b7b79d3755b71c7185bc6e80f5b454dcc01baed17cad4da55a0db8afb9",
    },
}


def sha256_file(path: str | Path, chunk_bytes: int = 1 << 20) -> str:
    """Stream-compute hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while True:
            buf = f.read(chunk_bytes)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def verify_sha256(path: str | Path, expected: str) -> str:
    """Verify a file's SHA-256 digest matches ``expected`` (raises ValueError on mismatch)."""
    actual = sha256_file(path)
    if actual.lower() != expected.lower():
        raise ValueError(
            f"SHA-256 mismatch for {path}: expected {expected}, got {actual}"
        )
    return actual


def write_sha256sums(directory: str | Path, out_file: str | Path | None = None) -> Path:
    """Write deterministic ``SHA256SUMS`` covering every file under ``directory``."""
    root = Path(directory)
    target = Path(out_file) if out_file is not None else (root / "SHA256SUMS")
    lines: list[str] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.resolve() == target.resolve():
            continue
        rel = p.relative_to(root).as_posix()
        lines.append(f"{sha256_file(p)}  {rel}")
    target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return target


def runtime_provenance(extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Capture machine, Python, PyTorch, and pinned upstream metadata for receipts."""
    info: dict[str, Any] = {
        "utc_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "pinned_upstream": PINNED_UPSTREAM,
    }
    try:
        import torch

        info["torch"] = torch.__version__
        info["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            info["gpu_name"] = torch.cuda.get_device_name(0)
    except Exception:
        info["torch"] = None
    if extra:
        info.update(extra)
    return info


def write_json_atomic(path: str | Path, payload: dict[str, Any]) -> Path:
    """Atomically write pretty-printed JSON."""
    dst = Path(path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(dst)
    return dst
