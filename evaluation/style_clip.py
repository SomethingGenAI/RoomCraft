"""Independent, local CLIP inference for evaluation only; never a product ranking provider."""

from __future__ import annotations

import hashlib
import io
import json
import math
import platform
import warnings
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, model_validator

from roomcraft_schema.common import StrictModel

from .prepare_data import write_immutable

ROOT = Path(__file__).resolve().parents[1]
MODEL_SPEC = ROOT / "evaluation/data/clip-model.json"
RECIPE = "clip-eval-v1-exif-rgb-pinned-center-crop-raw-text-no-truncation"
Digest = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
ASSETS = {
    "config.json",
    "model.safetensors",
    "preprocessor_config.json",
    "merges.txt",
    "vocab.json",
    "tokenizer.json",
    "special_tokens_map.json",
    "tokenizer_config.json",
    "README.md",
}


def digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical_hash(value: dict) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


class ClipSpec(StrictModel):
    repository: str = Field(pattern=r"^[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+$")
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    license: Literal["mit"]
    dimensions: Literal[512]
    language: Literal["en"]
    files: dict[str, Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]]

    @model_validator(mode="after")
    def _assets(self) -> ClipSpec:
        if set(self.files) != ASSETS:
            raise ValueError("CLIP bundle must contain exactly the pinned safe assets")
        return self


class ClipSpace(StrictModel):
    repository: str
    revision: str
    bundle_hash: Digest
    recipe: Literal[RECIPE] = RECIPE
    dimensions: Literal[512] = 512
    device: Literal["cpu"] = "cpu"
    dtype: Literal["float32"] = "float32"
    attention: Literal["eager"] = "eager"
    threads: Literal[1] = 1
    runtime: dict[str, str]


class ClipVector(StrictModel):
    space: ClipSpace
    kind: Literal["image", "text"]
    source_hash: Digest
    values: list[Annotated[float, Field(allow_inf_nan=False)]] = Field(
        min_length=512, max_length=512
    )

    @model_validator(mode="after")
    def _normalized(self) -> ClipVector:
        if not math.isclose(math.fsum(x * x for x in self.values), 1, abs_tol=1e-5):
            raise ValueError("CLIP vectors must be unit-normalized")
        return self


def unit(values: list[float]) -> list[float]:
    if len(values) != 512 or any(not math.isfinite(x) for x in values):
        raise ValueError("invalid CLIP inference output")
    norm = math.sqrt(math.fsum(x * x for x in values))
    if not math.isfinite(norm) or norm == 0:
        raise ValueError("zero or nonfinite CLIP vector")
    return [x / norm for x in values]


def cosine(text: ClipVector, image: ClipVector) -> float:
    """Raw cosine, not scaled logits, softmax, or CLIPScore's positive rescaling."""
    text = ClipVector.model_validate(text.model_dump())
    image = ClipVector.model_validate(image.model_dump())
    if text.kind != "text" or image.kind != "image" or text.space != image.space:
        raise ValueError("cosine needs matching local CLIP text/image provenance")
    return max(
        -1.0, min(1.0, math.fsum(a * b for a, b in zip(text.values, image.values, strict=True)))
    )


def load_spec() -> ClipSpec:
    return ClipSpec.model_validate_json(MODEL_SPEC.read_text())


def verify_bundle(directory: Path, spec: ClipSpec) -> str:
    """Check weights, tokenizer and preprocessing before loading any model code."""
    for name, expected in spec.files.items():
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"missing or linked CLIP asset: {name}")
        with path.open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"CLIP asset hash mismatch: {name}")
    return canonical_hash(spec.model_dump())


def download_bundle(directory: Path) -> str:
    """Explicit one-time network acquisition; inference itself is always offline."""
    from huggingface_hub import snapshot_download

    spec = load_spec()
    snapshot_download(
        repo_id=spec.repository,
        revision=spec.revision,
        local_dir=directory,
        allow_patterns=sorted(spec.files),
        max_workers=2,
    )
    return verify_bundle(directory, spec)


class VectorCache:
    """Image vectors only. Exact bytes, bundle, recipe and runtime form the cache key."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def path(self, space: ClipSpace, image_hash: str) -> Path:
        key = canonical_hash({"space": space.model_dump(), "image": image_hash})
        return self.directory / (key.removeprefix("sha256:") + ".json")

    def get(self, space: ClipSpace, image_hash: str) -> ClipVector | None:
        path = self.path(space, image_hash)
        if not path.exists():
            return None
        vector = ClipVector.model_validate_json(path.read_text())
        if vector.kind != "image" or vector.space != space or vector.source_hash != image_hash:
            raise ValueError("CLIP cache provenance mismatch")
        return vector

    def put(self, vector: ClipVector) -> None:
        vector = ClipVector.model_validate(vector.model_dump())
        if vector.kind != "image":
            raise ValueError("do not persist user style text in the image cache")
        existing = self.get(vector.space, vector.source_hash)
        if existing is not None:
            if existing != vector:
                raise ValueError("conflicting CLIP image cache entry")
            return
        write_immutable(self.path(vector.space, vector.source_hash), vector.model_dump_json())


class LocalClip:
    def __init__(self, directory: Path, cache: VectorCache) -> None:
        # Optional dependencies stay outside the production import graph/default install.
        import torch
        from transformers import CLIPImageProcessor, CLIPModel, CLIPTokenizerFast

        spec = load_spec()
        bundle_hash = verify_bundle(directory, spec)
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        self.model = CLIPModel.from_pretrained(
            directory,
            local_files_only=True,
            use_safetensors=True,
            attn_implementation="eager",
        ).to(device="cpu", dtype=torch.float32)
        self.model.eval()
        self.tokenizer = CLIPTokenizerFast.from_pretrained(directory, local_files_only=True)
        self.processor = CLIPImageProcessor.from_pretrained(directory, local_files_only=True)
        if self.model.config.projection_dim != spec.dimensions:
            raise ValueError("unexpected CLIP projection dimensions")
        self.space = ClipSpace(
            repository=spec.repository,
            revision=spec.revision,
            bundle_hash=bundle_hash,
            runtime={
                **{
                    name: version(name)
                    for name in (
                        "transformers",
                        "torch",
                        "pillow",
                        "tokenizers",
                        "safetensors",
                        "numpy",
                    )
                },
                "python": platform.python_version(),
                "platform": platform.platform(),
            },
        )
        self.cache = cache

    def text(self, value: str) -> ClipVector:
        import torch

        if not value.strip():
            raise ValueError("style text must not be blank")
        tokens = self.tokenizer(value, return_tensors="pt", truncation=False)
        if tokens["input_ids"].shape[-1] > self.model.config.text_config.max_position_embeddings:
            raise ValueError("style text exceeds CLIP's 77-token limit; no truncation was applied")
        with torch.inference_mode():
            raw = self.model.get_text_features(**tokens)[0].tolist()
        return ClipVector(
            space=self.space, kind="text", source_hash=digest(value.encode()), values=unit(raw)
        )

    def image(self, path: Path, expected_hash: str) -> ClipVector:
        if path.stat().st_size > 12 * 1024 * 1024:
            raise ValueError("catalogue image exceeds 12 MiB evaluation limit")
        data = path.read_bytes()
        if digest(data) != expected_hash:
            raise ValueError("catalogue image bytes do not match the comparison snapshot")
        cached = self.cache.get(self.space, expected_hash)
        if cached is not None:
            return cached
        import torch
        from PIL import Image, ImageOps

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data)) as source:
                    if (
                        source.width * source.height > 40_000_000
                        or getattr(source, "n_frames", 1) != 1
                    ):
                        raise ValueError("image must be one frame with at most 40 million pixels")
                    picture = ImageOps.exif_transpose(source).convert("RGB")
                    pixels = self.processor(images=picture, return_tensors="pt")
        except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
            raise ValueError("image exceeds safe decoded size") from exc
        with torch.inference_mode():
            raw = self.model.get_image_features(**pixels)[0].tolist()
        vector = ClipVector(
            space=self.space, kind="image", source_hash=expected_hash, values=unit(raw)
        )
        self.cache.put(vector)
        return vector
