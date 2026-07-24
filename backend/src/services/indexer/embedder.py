"""CLAP audio embedding using laion-clap with HTSAT-tiny fusion model (630k+audioset)."""

import numpy as np
from pathlib import Path

_model = None


def _load_model():
    global _model
    if _model is not None:
        return _model

    import warnings
    warnings.filterwarnings("ignore")
    import laion_clap

    print("Loading CLAP model: HTSAT-tiny fusion (630k+audioset)...")
    _model = laion_clap.CLAP_Module(enable_fusion=True, amodel="HTSAT-tiny")
    _model.load_ckpt(model_id=3, verbose=False)
    print("CLAP model loaded.")
    return _model


def embed_audio_batch(ogg_paths: list[str | Path], batch_size: int = 32) -> np.ndarray:
    """Embed multiple audio files. Returns (N, 512) numpy array, L2-normalized."""
    model = _load_model()
    file_list = [str(p) for p in ogg_paths]
    all_embeddings = []

    for i in range(0, len(file_list), batch_size):
        batch = file_list[i : i + batch_size]
        embeds = model.get_audio_embedding_from_filelist(batch, use_tensor=False)
        all_embeddings.append(embeds)
        print(f"  Embedded {min(i + batch_size, len(file_list))}/{len(file_list)}")

    return np.concatenate(all_embeddings, axis=0)


def embed_text(query: str) -> np.ndarray:
    """Embed a text query. Returns (512,) numpy array, L2-normalized."""
    model = _load_model()
    embed = model.get_text_embedding([query], use_tensor=False)
    return embed[0]
