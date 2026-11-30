"""term_map.csv IRIs must exist in the cached authority lookups; a planted fake IRI must fail."""
import subprocess, sys
from pathlib import Path
import pytest
ONT = Path(__file__).resolve().parents[1] / "ontology"

# The authority lookups live in ontology/cache/ (not in git; rebuilt by scripts/35_ols_lookup.py).
pytestmark = pytest.mark.skipif(not (ONT / "cache" / "cf-standard-name-table.xml").exists(),
                                reason="ontology/cache/ not present (not in git)")

def _run(*a):
    return subprocess.run([sys.executable, "check_term_map.py", *a], cwd=ONT, capture_output=True, text=True).stdout

def test_all_mapped_iris_verified():
    assert "fail 0" in _run()

def test_fake_iri_fires():
    out = _run("neg")
    assert "FAIL NEGCTRL" in out and "fail 1" in out
