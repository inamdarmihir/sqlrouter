from pathlib import Path
import pandas as pd


class ResultStore:
    def __init__(self, base_path: str = './storage/results') -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def save(self, cache_id: str, df: pd.DataFrame) -> str:
        parquet_path = self.base_path / f'{cache_id}.parquet'
        try:
            df.to_parquet(parquet_path, index=False)
            return str(parquet_path)
        except Exception:
            json_path = self.base_path / f'{cache_id}.json'
            df.to_json(json_path, orient='records')
            return str(json_path)

    def load(self, pointer: str) -> pd.DataFrame:
        path = Path(pointer)
        if path.suffix == '.parquet':
            return pd.read_parquet(path)
        return pd.read_json(path)

    def preview(self, pointer: str, rows: int = 20) -> list[dict]:
        return self.load(pointer).head(rows).to_dict(orient='records')
