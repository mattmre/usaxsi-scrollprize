# Third-Party Notices & Pinned Upstream Provenance

`usaxsi-scrollprize` builds on and evaluates against the following open-source projects, pretrained weights, and public research datasets. No upstream weights or raw EduceLab CT volumes are redistributed in this repository; users fetch them directly from their canonical upstream repositories under each upstream license. Licenses were checked on the source pages on December 17, 2026.

| Resource | Upstream Author / Org | Source URL | Pinned Revision | Weight / Artifact SHA-256 | License / Terms |
|---|---|---|---|---|---|
| **Vesuvius Challenge & EduceLab-Scrolls Data** | Scroll Prize, Inc. & EduceLab (Parsons, Parker, Chapman, Hayashida, Seales 2023) | https://scrollprize.org/data · https://arxiv.org/abs/2304.02084 | Open Data Catalog (Dec 2026) | — | CC BY-NC 4.0 / Vesuvius Challenge Data Terms |
| **`ScrollPrize/villa` (`VC3D`, `vesuvius`, `koine_machines`)** | Vesuvius Challenge Team | https://github.com/ScrollPrize/villa | `e1fc3e4328d60b4e46c02f604e4ad1378db816dd` / `47a9c37f6f8e99afdab47bb46ad425aa726f5dc0` | — | MIT |
| **`FoldBridgeCore.hpp` (C++20)** | Vesuvius Challenge Team (`ScrollPrize/villa`) | https://github.com/ScrollPrize/villa | `400ed8b72d6e7c418981f3f0d6b523ce5d193724` | `8b96b64a26a7d818bcd38ace9c873723b5bdda0088a25fd27c75ee8426885330` | MIT (villa repository) |
| **`Qualzz20/ATLAS-15k`** | Qualzz20 / Vesuvius Community | https://huggingface.co/datasets/Qualzz20/ATLAS-15k | `fabd0c5496d5584a5f4c5783ee60d471198e182f` | — | MIT (we used only patches outside the reserved regions) |
| **`scrollprize/winding_surface_model`** | Vesuvius Challenge Team | https://huggingface.co/scrollprize/winding_surface_model | `dcd02fe36a8dcc9bdda35c8b0b70106681e73992` | `812916b7b79d3755b71c7185bc6e80f5b454dcc01baed17cad4da55a0db8afb9` (`atlas_joint_192_v4_step9000.pt`) | **No license declared** on the model page; clarification needed from the publisher |
| **`scrollprize/surface_m7_nnunet`** | Vesuvius Challenge Team | https://huggingface.co/scrollprize/surface_m7_nnunet | `cd83ccf7e1d58b70bd9074a9a7e158cd2c894f20` | `5358b697...` (`plans.json`) · `17465b77...` (`checkpoint_best.pth`) | Apache-2.0 |
| **`domenicor046/reader-v4`** | Domenico Russo (`DomRusso2`) | https://huggingface.co/domenicor046/reader-v4 · https://github.com/DomRusso2/reader-v4 | `56c942feb458384fc0c7848934f67f3c6d393aaf` | `d3bf96b9...` (`reader-v4.pth`) | MIT |
| **`domenicor046/reader-v3`** | Domenico Russo (`DomRusso2`) | https://huggingface.co/domenicor046/reader-v3 · https://github.com/DomRusso2/reader-v3 | `aee1d64bced4eb35546348f3d276b9e2a0b99c46` | `ea405417...` (`reader-v3.pth`) | MIT |
| **`scrollprize/ink_3d_dino_guided`** | Vesuvius Challenge Team | https://huggingface.co/scrollprize/ink_3d_dino_guided | `73a79525466037432191284dfa237baf830c49ec` † | — | MIT |
| **`scrollprize/ink_9um` & `dinovol`** | Vesuvius Challenge Team | https://huggingface.co/scrollprize/ink_9um · https://github.com/ScrollPrize/villa/tree/main/dinovol | `ink_9um`: `7109667e2607db1b90c37c8b09cb876ea7fe7bb1` † | — | MIT |
| **`zhojyu/nedo` (Neural Deformable Optimizer)** | Jingyu Zhou, Chenyang Zhou, Junjie Cao, Miles Macklin, Anka He Chen | https://github.com/zhojyu/nedo · https://zhoujingyu.com/nedo/ | `50b39c715a5ccbe2599a58eaea6a425e58de780c` | — | Apache-2.0 |

† Current revision on December 17, 2026. We have not confirmed that our benchmarks used exactly this revision.

**Requested credits**

- `surface_m7_nnunet`: its model card asks users to credit the authors of the first-place solution to the Kaggle Vesuvius Surface Detection competition, on which it is based.
- `ink_3d_dino_guided`: Angelotti et al., [arXiv:2606.29085](https://arxiv.org/abs/2606.29085).

**Figures:** images in [`visuals/`](visuals/) and the package galleries that show CT data remain under the CC BY-NC 4.0 data terms.

**`packages/vc3d-review-rc/`** is released under the MIT License by USA Nexus Super Intelligence (USAXSI); see [`packages/vc3d-review-rc/LICENSE`](packages/vc3d-review-rc/LICENSE).

## Reserved regions

The 2027 Grand Prize and 3D Ink Detection Prize reserve the last third of the z-range, `[floor(2Z/3), Z)`, of 13 scrolls: `PHerc0125`, `PHerc0191`, `PHerc0211`, `PHerc0257`, `PHerc0268`, `PHerc0358`, `PHerc0800`, `PHerc0813`, `PHerc0826`, `PHerc1203`, `PHerc1218`, `PHerc1447` and `PHerc1545`. Fragment 4 (`F4`) is also sealed. The [prize rules](https://scrollprize.org/prizes) bar training on these regions but allow running models on them.

- **Training:** the weights these tools use are the published upstream weights. We did not train, fine-tune or calibrate them on any data.
- **Figures and benchmark tables:** these use only non-reserved data.
- **Evaluation on reserved regions:** we ran `rectocube3d` on reserved parts of `PHerc0813`, `PHerc0800` and `PHerc1203` (40 probe cubes and 131 render cubes) to look for legible letters. We found none, and used nothing from these runs for training or tuning.
- **What the code checks:** `sheetlock2d bridge-tifxyz` refuses known reserved regions and `F4`. It cannot recognise a scroll name it does not know unless you pass `--strict-firewall`. **`rectocube3d` has no such check**, so you must choose an allowed z-range yourself.
