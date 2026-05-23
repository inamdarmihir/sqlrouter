from pathlib import Path

import pandas as pd

from app.cache.result_store import ResultStore


def test_save_load_preview_and_create_dir(tmp_path: Path):
    store = ResultStore(str(tmp_path / 'results'))
    df = pd.DataFrame([{'a': 1}, {'a': 2}, {'a': 3}])
    pointer = store.save('cache_1', df)
    assert (tmp_path / 'results').exists()

    loaded = store.load(pointer)
    assert len(loaded) == 3

    preview = store.preview(pointer, rows=2)
    assert len(preview) == 2
