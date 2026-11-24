"""Descarga los CSV de PokéAPI fijados a un commit (POKEAPI_REF) a data/raw/<ref>/.

Los archivos ya descargados no se vuelven a pedir. Se escribe un manifest.json con tamaño y
SHA-256 de cada archivo para poder verificar qué versión exacta de los datos se cargó.

Uso: python -m ingestion.download
"""

import hashlib
import json
from datetime import UTC, datetime

import httpx

from ingestion.config import CSV_BASE_URL, POKEAPI_REF, RAW_DIR
from ingestion.tables import TABLES


def download_all() -> dict[str, dict]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict] = {}
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        for name in sorted({spec.csv for spec in TABLES}):
            path = RAW_DIR / f"{name}.csv"
            if not path.exists():
                url = CSV_BASE_URL.format(ref=POKEAPI_REF, name=name)
                resp = client.get(url)
                resp.raise_for_status()
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(resp.content)
                tmp.replace(path)  # escritura atómica: nunca queda un CSV a medias
                print(f"  descargado {name}.csv ({len(resp.content):,} bytes)")
            data = path.read_bytes()
            manifest[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    (RAW_DIR / "manifest.json").write_text(
        json.dumps(
            {"pokeapi_ref": POKEAPI_REF, "generated_at": datetime.now(UTC).isoformat(),
             "files": manifest},
            indent=2,
        ),
        encoding="utf-8",
    )
    return manifest


if __name__ == "__main__":
    print(f"PokeAPI ref {POKEAPI_REF} -> {RAW_DIR}")
    files = download_all()
    print(f"{len(files)} archivos listos")
