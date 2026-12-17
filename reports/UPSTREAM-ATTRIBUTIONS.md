# Thanks and Upstream Attributions

This repository builds on work by the Vesuvius Challenge organizers, EduceLab and open-source contributors. Full revisions and license terms are in [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).

## 1. Challenge Organizers & Core Scientific Infrastructure

- **Vesuvius Challenge (Scroll Prize, Inc.)** — [scrollprize.org](https://scrollprize.org/) · [Prizes](https://scrollprize.org/prizes) · [Open Data Browser](https://scrollprize.org/data)
  - Thank you for the open scans, data catalogue, tools and prizes.
- **EduceLab-Scrolls (University of Kentucky)** — Stephen Parsons, C. Seth Parker, Christy Chapman, Mami Hayashida, and W. Brent Seales (2023), [*EduceLab-Scrolls: Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT*](https://arxiv.org/abs/2304.02084).
  - Source of the Herculaneum micro-CT volumes (`PHerc0332`, `PHerc1667`, `PHercParis4`, `PHerc0841`, `PHerc0343`, `PHerc0211`, `PHerc1447`, `PHerc0358`, `PHerc0483A`, and Fragments F1/F3) under CC BY-NC 4.0.
- **`ScrollPrize/villa` (`VC3D`, `FoldBridgeCore`, `vesuvius`, `koine_machines`)** — [github.com/ScrollPrize/villa](https://github.com/ScrollPrize/villa) (MIT)
  - Pinned revisions `e1fc3e43` / `47a9c37f` (runtime & VC3D) and `400ed8b7` (`FoldBridgeCore.hpp`, compiled C++20 reference baseline for `sheetlock2d`).

## 2. Open-Source Community Datasets & Pretrained Models

- **`Qualzz20/ATLAS-15k`** — [huggingface.co/datasets/Qualzz20/ATLAS-15k](https://huggingface.co/datasets/Qualzz20/ATLAS-15k) (revision `fabd0c54`, MIT)
  - Provided the 28-scroll surface geometry patches used to benchmark `sheetlock2d` and multi-cube corridors at least 250 vox away from our tuning patches.
- **`scrollprize/winding_surface_model` (`AtlasSurfaceModel`)** — [huggingface.co/scrollprize/winding_surface_model](https://huggingface.co/scrollprize/winding_surface_model) (revision `dcd02fe3`, `atlas_joint_192_v4_step9000.pt`; no license declared on the model page as of December 17, 2026)
  - Frozen neural surface fields (`band_p`, `normal_zyx`, 32-D `embedding`, `phase`) post-processed by `sheetlock2d` with zero weight retraining.
- **`scrollprize/surface_m7_nnunet`** — [huggingface.co/scrollprize/surface_m7_nnunet](https://huggingface.co/scrollprize/surface_m7_nnunet) (revision `cd83ccf7`, Apache-2.0)
  - Midplane surface probability model that `rectocube3d` uses to find sheets. It builds on the first-place solution to the Kaggle Vesuvius Surface Detection competition; thanks to its authors.
- **Domenico Russo (`domenicor046` / `DomRusso2`) — `reader-v3` & `reader-v4`**
  - [huggingface.co/domenicor046/reader-v4](https://huggingface.co/domenicor046/reader-v4) (`56c942fe`, MIT) · [github.com/DomRusso2/reader-v4](https://github.com/DomRusso2/reader-v4)
  - [huggingface.co/domenicor046/reader-v3](https://huggingface.co/domenicor046/reader-v3) (`aee1d64b`, MIT) · [github.com/DomRusso2/reader-v3](https://github.com/DomRusso2/reader-v3)
  - Open-source MIT ink readers forming the 2-way TTA ensemble inside `rectocube3d` (`0.45 * v4 + 0.55 * v3`).
- **`scrollprize/ink_3d_dino_guided`, `scrollprize/ink_9um` & `dinovol`**
  - [huggingface.co/scrollprize/ink_3d_dino_guided](https://huggingface.co/scrollprize/ink_3d_dino_guided) · [huggingface.co/scrollprize/ink_9um](https://huggingface.co/scrollprize/ink_9um) · [github.com/ScrollPrize/villa/tree/main/dinovol](https://github.com/ScrollPrize/villa/tree/main/dinovol)
  - Public 3D and 2D ink models, used as baselines. `ink_3d_dino_guided` and `ink_9um` are MIT-licensed; for the former, see Angelotti et al., [arXiv:2606.29085](https://arxiv.org/abs/2606.29085).

## 3. External Academic & Systems References

- **Neural Deformable Optimizer (`zhojyu/nedo`)** — Jingyu Zhou, Chenyang Zhou, Junjie Cao, Miles Macklin, and Anka He Chen · [github.com/zhojyu/nedo](https://github.com/zhojyu/nedo) (`50b39c71`, Apache-2.0) · [Project Page](https://zhoujingyu.com/nedo/)
  - Compared on December 11 with classical PCG on inverse papyrus surface deformation and exposed fragments F1/F3.
- **Vesuvius Papyrology Team, Annotation Team & Community Contributors**
  - Thanks to the labelers, VC3D segmenters, umbilicus mappers and papyrologists whose ink labels and segments make evaluation possible.
