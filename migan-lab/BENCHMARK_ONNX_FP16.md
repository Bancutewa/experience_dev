# VideoWipe ONNX FP16 vs FP32

Same source (2).mp4 interval3–9s,1280×720,30FPS,180frames. ROI40/592/1200/62; context40/112/40/66 → crop0/480/1280/240; reference_count2,stride10,neighbors±5,batch50,scene threshold25,feather0,CRF18/fast,CUDA RTX3060. Warm-up preview before each case; measured clips are sequential. FPS is frames/total task seconds, including load/encode. Model sessions remain warm after preview.

| Variant | Total s | FPS | Peak app+FFmpeg RAM GiB | Whole-device peak VRAM GiB |
|---|---:|---:|---:|---:|
| ONNX FP32 | 15.95 | 11.29 | 2.09 | 7.09 |
| ONNX FP16 | 10.41 | 17.29 | 2.10 | 5.10 |

Whole-device GPU/VRAM includes other applications and CUDA contexts. RAM is the backend/child-process working set, including retained runtime allocations. These are one-run samples, not per-model allocation guarantees. Reports include GPU mean/peak and all settings. The raw graphs shrink from about67MB total (including external data) to34.1MB. FP16 conversion uses onnxconverter-common1.16.0 defaults: unsupported operators such as Resize remain FP32 with inserted casts; IO is float16 for all3graphs. It is not INT8 quantization or a newly trained model.

Measured encoded-output difference in ROI: see quality.json. This compares FP16 with FP32, not with a clean ground truth. Visually checked source3s,5.97s,8.63s: subtitles removed in both with similar reconstructed background. No claim that FP16 improves visual quality. More motion, scene cuts and text styles may behave differently.

Artifacts: fp32.mp4,fp16.mp4,comparison JSON,compare_fp32_fp16.png,CUDA smoke results and conversion manifest in models/sttn-videowipe-fp16/manifest.json. Full videos also appear in app history for A/B comparison.
