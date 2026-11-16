"""Single source of truth for paths (CENTRAL.md §4)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"
CORPUS_RAW = CORPUS / "raw"
CORPUS_PDFS = CORPUS / "pdfs"
CORPUS_TEXT = CORPUS / "text"
SCORING = CORPUS / "scoring"
ONTOLOGY = ROOT / "ontology"
EXTRACTION = ROOT / "extraction"
KG = ROOT / "kg"
CAUSAL = ROOT / "causal"
DATA = ROOT / "data"
DATA_RAW, DATA_CACHE, DATA_DERIVED = DATA / "raw", DATA / "cache", DATA / "derived"
NEWS = ROOT / "news"
FORECAST = ROOT / "forecast"
BENCHMARKS = ROOT / "benchmarks"
DOCS = ROOT / "docs"
PROGRESS = DOCS / "progress"
VENDOR = ROOT / "vendor"

# Read-only sibling projects (CENTRAL.md §1.4: never modify, never import in place)
DESKTOP = Path.home() / "Desktop"
NAAAS_NEWS = DESKTOP / "NAaaS" / "scrapped_data" / "Scrapped News"
DENGUE_KG = DESKTOP / "Dengue-only_knowledge-graph"
CHIP_PITCH = DESKTOP / "CHIP_pitch"
CHIP_FULL = DESKTOP / "CHIP_full"

USER_AGENT = "smog-kg-research/0.1"
