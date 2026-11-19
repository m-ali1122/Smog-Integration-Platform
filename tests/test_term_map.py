"""term_map.csv IRIs must exist in the cached authority lookups; a planted fake IRI must fail."""
import subprocess, sys
from pathlib import Path
ONT = Path(__file__).resolve().parents[1] / "ontology"

def _run(*a):
    return subprocess.run([sys.executable, "check_term_map.py", *a], cwd=ONT, capture_output=True, text=True).stdout

def test_all_mapped_iris_verified():
    assert "fail 0" in _run()

def test_fake_iri_fires():
    out = _run("neg")
    assert "FAIL NEGCTRL" in out and "fail 1" in out
