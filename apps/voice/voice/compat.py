"""Lets the Parler library (written for transformers 4.46) run on a current transformers.

The old version has known security holes, so the owner chose a current one (7 December 2026).
Each fill-in below puts back a small helper that transformers has since removed, or accepts a
new argument, with the same meaning as before. Call fill_in() before using parler_tts.
"""

from typing import Any


def _isin(elements: Any, test_elements: Any) -> Any:
    """torch.isin, as the removed transformers.pytorch_utils.isin_mps_friendly gave it."""
    import torch

    if not isinstance(test_elements, torch.Tensor):
        test_elements = torch.tensor(test_elements, device=elements.device)
    return torch.isin(elements, test_elements)


def _takes_new_arguments(old: Any) -> Any:
    """transformers now passes arguments that Parler's own methods do not know: drop them."""

    def method(self: Any, *_: Any, **__: Any) -> Any:
        return old(self)

    return method


def link_shared(model: Any) -> None:
    """The text encoder's words table is shared with its encoder in the checkpoint. The new
    loader leaves the encoder's copy empty, so link it again, as the old loader did."""
    encoder = model.text_encoder
    if encoder.encoder.embed_tokens.weight.is_meta:
        encoder.encoder.set_input_embeddings(encoder.shared)


def fill_in() -> None:
    import transformers.pytorch_utils as utils

    if not hasattr(utils, "isin_mps_friendly"):
        setattr(utils, "isin_mps_friendly", _isin)  # noqa: B010

    # Parler reads the remembered keys and values as two lists; the new cache keeps them per layer.
    from transformers.cache_utils import Cache

    if not hasattr(Cache, "key_cache"):
        keys = property(lambda self: [layer.keys for layer in self.layers])
        setattr(Cache, "key_cache", keys)  # noqa: B010
        values = property(lambda self: [layer.values for layer in self.layers])
        setattr(Cache, "value_cache", values)  # noqa: B010

    import parler_tts

    # Old configs had this setting by default (off); the new base config no longer does.
    for config in (parler_tts.ParlerTTSConfig, parler_tts.ParlerTTSDecoderConfig):
        if not hasattr(config, "tie_encoder_decoder"):
            config.tie_encoder_decoder = False

    from transformers.generation.utils import GenerationMixin

    for name in ("ParlerTTSForConditionalGeneration", "ParlerTTSForCausalLM"):
        model = getattr(parler_tts, name, None)
        if model is None:
            continue
        if "tie_weights" in vars(model):
            model.tie_weights = _takes_new_arguments(vars(model)["tie_weights"])
        # Models no longer get generation by default; Parler was written when they did.
        if not issubclass(model, GenerationMixin):
            model.__bases__ = (*model.__bases__, GenerationMixin)
