# STTN ONNX artifacts from VideoWipe

Source: https://github.com/KKenny0/videowipe/releases/tag/v0.1.0

Six files (three ONNX graphs and three external-data files) are downloaded without modifying their contents. `backend/model_files.py` pins their SHA-256 digests from the GitHub release metadata and verifies all files before session creation. The original PyTorch checkpoint `detext_trial.pth` has SHA-256 `c8408c9dd1300bd7000ea3a81b8236db89d9c0f185837781e38283c1e464675b`, identical to the STTN_AUTO checkpoint used in earlier local tests.

VideoWipe repository: https://github.com/KKenny0/videowipe

Repository license: GPL-3.0, copy included in `LICENSE-VIDEOWIPE.txt`. Attribution: KKenny0 / VideoWipe, with ancestors STTN and Video-Auto-Wipe credited upstream. The upstream repository license is not treated here as independent verification of the original training/checkpoint commercial rights. Review code/artifact licensing before redistributing or integrating into a shipped product.

`backend/sttn_onnx.py` is a local configurable ONNX adapter. It implements the temporal neighbor/reference scheme with an added reference-count cap, scene separation, and the app's user-controlled ROI/context crop. It does not install or execute VideoWipe's full auto-detection/UI pipeline. Its output can differ from upstream CLI due to these choices. The ONNX graph input remains float32 at 640×120; image inputs are not blanked/masked, and only the ROI is composited into the final frame.

No PyTorch dependency is required. Runtime device/provider decisions are explicit, runtime fallback is disabled, and `device=cuda` requires CUDA for all three sessions. CPU fallback at session construction is allowed only for Auto.

## STTN_DET masked PyTorch adapter

`backend/sttn_det.py` follows the masked inference in https://github.com/YaoFANGUK/video-subtitle-remover/blob/main/backend/inpaint/sttn_det_inpaint.py: normalize RGB to [-1,1], binary mask before encoder, masked transformer, neighbor/reference selection, uint8 prediction and 50/50 overlap accumulation. `backend/vendor/yao_inpaint_tools.py` contains the upstream mask-band helper, under the upstream Apache-2.0 license (`LICENSE-YAO-STTN.txt`).

`backend/vendor/sttn_network.py` is the same masked STTN network used in the earlier local test, derived from https://github.com/researchmm/STTN, with `torch.nn.utils.spectral_norm` replacing the local helper import. Original license is MIT (`LICENSE-STTN.txt`). Paper authors: Yanhong Zeng, Jianlong Fu, Hongyang Chao, ECCV 2020. This is the masked network/checkpoint, distinct from STTN_AUTO.

Checkpoint `models/sttn-masked/sttn.pth` (66,252,587 bytes) has SHA-256 `25b0c2c30042d82efd1893bd42ec726764262d94115393a1718f8d65d2a7817b`. It is the exact local weight used for `source_STTN_15s.mp4`. An official researchmm download URL is provided in `download_masked.py`; no separate commercial-weight grant is inferred here from a repository license.

Adaptations to Yao's call wrapper: accept masks per frame as well as the original window scheme; use the union only for band placement; preserve native-resolution pixels outside the actual per-frame mask on composition; clamp bands to short input images. There is no Qt configuration object, OCR UI, torchvision or matplotlib dependency in the inference adapter. Torch is loaded on demand. OCR/color-mask creation is an app layer outside the STTN model. The earlier favorite clip used 3 horizontal tiles and arithmetic averaging; this adapter instead follows Yao's full-width bands and 50/50 overlap blend, per the user's updated request.


## Yao STTN_AUTO PyTorch option

`backend/vendor/yao_auto_network.py` is the AUTO network from YaoFANGUK/video-subtitle-remover (`backend/inpaint/sttn/auto_sttn.py`), with the spectral-norm import replaced by PyTorch's helper. Attribution and upstream Apache-2.0 copy are included in LICENSE-YAO-STTN.txt; STTN ancestry is credited above. `backend/sttn_yao.py` adapts the previously tested local AutoEngine: unmasked RGB, native640×120, sequential50/50 blending; optional manual context, capped references and streaming scene-cut batching are app extensions. It does not install the full Yao GUI/pipeline.

`models/sttn-yao-auto/infer_model.pth` SHA-256 `c8408c9dd1300bd7000ea3a81b8236db89d9c0f185837781e38283c1e464675b` is the original local AUTO weight. `download_yao_auto.py` can obtain the identical bytes from VideoWipe's v0.1.0 `detext_trial.pth` asset and requires this digest. It is not a newly trained checkpoint. No additional grant for training data/checkpoint commercial use is inferred from the code license.


## Locally converted VideoWipe ONNX FP16

`models/sttn-videowipe-fp16/` contains locally derived FP16 graphs of the pinned VideoWipe v0.1.0 encoder/transformer/decoder release. Original FP32 source files are preserved. `backend/onnx_fp16.py` records source SHA-256, target SHA-256, recipe, converter versions and operator block list in manifest.json. These artifacts are a precision conversion of the same weights, not a new checkpoint. Existing VideoWipe/STTN attribution and licensing provenance above also applies to the derived bundle.
