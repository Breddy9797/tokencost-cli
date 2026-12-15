"""tokencost-cli: Offline token counter and LLM cost budget analyzer."""

from .estimator import MODEL_PROFILES, FileEstimate, ModelProfile, estimate_directory, estimate_tokens

__all__ = ["MODEL_PROFILES", "FileEstimate", "ModelProfile", "estimate_directory", "estimate_tokens"]
__version__ = "0.1.0"
