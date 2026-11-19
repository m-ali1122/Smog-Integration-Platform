# vendor/dengue_kg origin
- Source: ~/Desktop/Dengue-only_knowledge-graph/scripts/validate_extraction.py (copied 2026-11-05, read-only reference copy, not imported).
- Licence: project-internal (same owner).
- Reused ideas: page-windowed verbatim quote search, NFKC + whitespace normalisation, bounded "..." elision, per-file OK/FAIL report.
- NOT reused as-is: its `norm()` deletes every hyphen/dash from both sides, which would let a lost minus sign
  pass (CENTRAL.md section 4: "Numbers with minus signs must survive parsing"). scripts/31_check_claims.py
  re-implements normalisation: dashes unified to "-" but kept; only line-break hyphenation is tolerated
  (both readings tried); a quote that begins with a digit may not match text preceded by a sign minus.
- Patched: nothing (file is an unmodified reference copy).
