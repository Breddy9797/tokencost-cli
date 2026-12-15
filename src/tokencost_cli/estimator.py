"""Offline token estimation and model cost calculation engine."""

from __future__ import annotations

import math
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional


@dataclass(frozen=True)
class ModelProfile:
    """Pricing and context window metadata for an LLM."""

    name: str
    context_window: int
    input_cost_per_1m: float
    output_cost_per_1m: float


MODEL_PROFILES: Dict[str, ModelProfile] = {
    "gpt-6.3-astra": ModelProfile(
        name="gpt-6.3-astra",
        context_window=256_000,
        input_cost_per_1m=5.00,
        output_cost_per_1m=15.00,
    ),
    "gpt-6-luna": ModelProfile(
        name="gpt-6-luna",
        context_window=128_000,
        input_cost_per_1m=0.40,
        output_cost_per_1m=1.60,
    ),
    "gpt-4o": ModelProfile(
        name="gpt-4o",
        context_window=128_000,
        input_cost_per_1m=2.50,
        output_cost_per_1m=10.00,
    ),
    "gpt-4o-mini": ModelProfile(
        name="gpt-4o-mini",
        context_window=128_000,
        input_cost_per_1m=0.15,
        output_cost_per_1m=0.60,
    ),
    "o3-mini": ModelProfile(
        name="o3-mini",
        context_window=200_000,
        input_cost_per_1m=1.10,
        output_cost_per_1m=4.40,
    ),
}

DEFAULT_IGNORE_DIRS = frozenset(
    {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build"}
)
DEFAULT_EXTENSIONS = frozenset(
    {".py", ".js", ".ts", ".md", ".txt", ".json", ".yaml", ".yml", ".prompt"}
)

_TOKEN_CHUNK_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)


@dataclass(frozen=True)
class FileEstimate:
    """Token and cost estimate for a single file."""

    file_path: str
    characters: int
    estimated_tokens: int
    input_cost_usd: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def estimate_tokens(text: str) -> int:
    """Estimate BPE-like token count offline without external tokenizer binaries.

    Uses a calibrated heuristic combining word/punctuation chunks and character length.
    """
    if not text:
        return 0
    chunks = _TOKEN_CHUNK_RE.findall(text)
    char_estimate = math.ceil(len(text) / 4.0)
    chunk_estimate = math.ceil(len(chunks) * 1.15)
    return max(1, round((char_estimate + chunk_estimate) / 2.0))


def calculate_cost_usd(
    input_tokens: int,
    output_tokens: int,
    model: str,
) -> float:
    """Calculate estimated USD cost for input and output tokens."""
    if model not in MODEL_PROFILES:
        supported = ", ".join(sorted(MODEL_PROFILES))
        raise ValueError(f"Unknown model '{model}'. Supported models: {supported}")
    profile = MODEL_PROFILES[model]
    in_cost = (input_tokens / 1_000_000) * profile.input_cost_per_1m
    out_cost = (output_tokens / 1_000_000) * profile.output_cost_per_1m
    return round(in_cost + out_cost, 6)


def iter_files(
    root: Path,
    extensions: Iterable[str] = DEFAULT_EXTENSIONS,
    ignore_dirs: Iterable[str] = DEFAULT_IGNORE_DIRS,
) -> Iterable[Path]:
    """Yield source and prompt files under root."""
    ext_set = {e.lower() for e in extensions}
    skip_set = set(ignore_dirs)
    if root.is_file():
        yield root
        return
    for current_root, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip_set]
        for filename in sorted(files):
            p = Path(current_root) / filename
            if p.suffix.lower() in ext_set:
                yield p


def estimate_directory(
    root: Path,
    model: str = "gpt-6.3-astra",
    max_context_ratio: Optional[float] = None,
) -> dict[str, object]:
    """Analyze all matching files under root and compute total tokens and cost."""
    if model not in MODEL_PROFILES:
        supported = ", ".join(sorted(MODEL_PROFILES))
        raise ValueError(f"Unknown model '{model}'. Supported models: {supported}")

    profile = MODEL_PROFILES[model]
    estimates: List[FileEstimate] = []
    total_tokens = 0
    total_chars = 0

    for file_path in iter_files(root):
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        tokens = estimate_tokens(content)
        cost = calculate_cost_usd(tokens, 0, model)
        estimates.append(
            FileEstimate(
                file_path=str(file_path),
                characters=len(content),
                estimated_tokens=tokens,
                input_cost_usd=cost,
            )
        )
        total_tokens += tokens
        total_chars += len(content)

    estimates.sort(key=lambda item: item.estimated_tokens, reverse=True)
    context_usage = round(total_tokens / profile.context_window, 4)
    exceeds_budget = (
        max_context_ratio is not None and context_usage > max_context_ratio
    )

    return {
        "model": model,
        "context_window": profile.context_window,
        "file_count": len(estimates),
        "total_characters": total_chars,
        "total_tokens": total_tokens,
        "context_utilization": context_usage,
        "estimated_input_cost_usd": calculate_cost_usd(total_tokens, 0, model),
        "exceeds_budget": exceeds_budget,
        "files": [e.to_dict() for e in estimates],
    }
