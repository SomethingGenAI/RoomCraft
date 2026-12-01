# Depth Anything V2 Small (ONNX)

Relative depth model used in the browser to hide new furniture behind objects in room photos that
are not in the plan (`web/src/pages/furnish/photo/depth*.ts`). It runs locally with ONNX Runtime
Web; photos are never uploaded.

- Model: [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) Small
- File: the ONNX Community quantized export,
  [onnx-community/depth-anything-v2-small @ 34f40a4](https://huggingface.co/onnx-community/depth-anything-v2-small/tree/34f40a4),
  copied unchanged from the team's earlier prototype
- License: Apache 2.0 (`LICENSE`). The Base and Large variants are non-commercial and must not be used.
- SHA-256: `fcf51f1b230362b28690bb9d1809bf0431f29cad20534e3f589bd7285547f20d`
- Input `pixel_values` [1, 3, H, W], H and W multiples of 14, ImageNet mean/std normalisation;
  output `predicted_depth` [1, H, W], relative inverse depth (larger is nearer, unknown scale and offset).
