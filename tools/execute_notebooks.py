"""Execute every analytics notebook from a clean Python kernel and persist outputs."""
from pathlib import Path
import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

root = Path(__file__).resolve().parents[1]
files = sorted((root / "notebooks").glob("*.ipynb"))
print(f"Executing {len(files)} notebooks")
for path in files:
    print(f"RUN  {path.name}", flush=True)
    notebook = nbformat.read(path, as_version=4)
    executor = ExecutePreprocessor(timeout=300, kernel_name="python3", allow_errors=False)
    executor.preprocess(notebook, {"metadata": {"path": str(root)}})
    nbformat.write(notebook, path)
    print(f"PASS {path.name}", flush=True)
