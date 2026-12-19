"""Make sure the nine Olist CSVs are available. Prints the directory, for CI to export as OLIST_DIR."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from delivery_promise.pipeline import F, data_dir  # noqa: E402

d = data_dir()
if all((d / f).exists() for f in F.values()):
    print(d); sys.exit(0)
import kagglehub  # noqa: E402  public dataset; set KAGGLE_USERNAME / KAGGLE_KEY if anonymous download is refused

path = Path(kagglehub.dataset_download("olistbr/brazilian-ecommerce"))
missing = [f for f in F.values() if not (path / f).exists()]
if missing:
    sys.exit(f"download incomplete, missing {missing}")
print(path)
