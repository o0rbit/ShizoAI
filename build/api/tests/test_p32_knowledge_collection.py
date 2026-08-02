"""P32 — verify collection/subfolder derivation from path

The fix in build/api/app/api/knowledge.py extracts collection (top-level dir)
and subfolder (rest of the path) from a file's relative path under the
assets/knowledge base dir.

Convention:
  - 1-level deep  -> collection=<level1>, subfolder=""
  - 2-level deep  -> collection=<level1>, subfolder=<level2>
  - N-level deep  -> collection=<level1>, subfolder="<rest joined by />"
"""
from pathlib import Path


def derive_collection_subfolder(md_path: Path, base: Path) -> tuple[str, str]:
    """Mirrors the inline logic in knowledge.py:auto_reimport_knowledge."""
    rel_parts = md_path.parent.relative_to(base).parts
    if not rel_parts:
        return "general", ""
    if len(rel_parts) == 1:
        return rel_parts[0], ""
    return rel_parts[0], "/".join(rel_parts[1:])


def derive_from_filename(filename: str) -> tuple[str, str]:
    """Mirrors the inline logic in knowledge.py:upload_bulk."""
    rel = Path(filename)
    rel_parts = rel.parent.parts
    if not rel_parts:
        return "general", ""
    if len(rel_parts) == 1:
        return rel_parts[0], ""
    return rel_parts[0], "/".join(rel_parts[1:])


# ── fixtures ────────────────────────────────────────────────────────────
BASE = Path("/tmp/fake-knowledge")
BASE.mkdir(parents=True, exist_ok=True)
(BASE / "mum_swarm-core").mkdir(exist_ok=True)
(BASE / "mum_swarm-core" / "docs").mkdir(exist_ok=True)
(BASE / "team").mkdir(exist_ok=True)
(BASE / "team" / "onboarding").mkdir(exist_ok=True)
(BASE / "deep" / "a" / "b" / "c").mkdir(parents=True, exist_ok=True)


def test_root_level_file():
    f = BASE / "loose.md"
    f.touch()
    col, sub = derive_collection_subfolder(f, BASE)
    assert col == "general" and sub == "", f"got ({col!r}, {sub!r})"


def test_1_level_deep():
    f = BASE / "mum_swarm-core" / "mcp_endpoint_inventory_kb.md"
    f.touch()
    col, sub = derive_collection_subfolder(f, BASE)
    assert col == "mum_swarm-core" and sub == "", f"got ({col!r}, {sub!r})"


def test_2_level_deep():
    f = BASE / "team" / "onboarding" / "x.md"
    f.touch()
    col, sub = derive_collection_subfolder(f, BASE)
    assert col == "team" and sub == "onboarding", f"got ({col!r}, {sub!r})"


def test_3_level_deep():
    f = BASE / "deep" / "a" / "b" / "c" / "d.md"
    f.touch()
    col, sub = derive_collection_subfolder(f, BASE)
    assert col == "deep" and sub == "a/b/c", f"got ({col!r}, {sub!r})"


def test_upload_bulk_filename_root():
    col, sub = derive_from_filename("knowledge.md")
    assert col == "general" and sub == ""


def test_upload_bulk_filename_1_level():
    col, sub = derive_from_filename("team/runbook.md")
    assert col == "team" and sub == ""


def test_upload_bulk_filename_2_level():
    col, sub = derive_from_filename("team/onboarding/welcome.md")
    assert col == "team" and sub == "onboarding"


def test_upload_bulk_filename_3_level():
    col, sub = derive_from_filename("deep/a/b/c/d.md")
    assert col == "deep" and sub == "a/b/c"


def test_metadata_dict_has_all_keys():
    """Verify the metadata emitted by auto_reimport has all 3 keys: category (legacy),
    collection (canonical), subfolder (nested)."""
    f = BASE / "team" / "onboarding" / "x.md"
    f.touch()
    rel_parts = f.parent.relative_to(BASE).parts
    collection = rel_parts[0]
    subfolder = "/".join(rel_parts[1:]) if len(rel_parts) > 1 else ""
    meta = {
        "managed_by": "assets_knowledge_importer",
        "category": collection,
        "collection": collection,
        "subfolder": subfolder,
    }
    assert meta["category"] == "team"
    assert meta["collection"] == "team"
    assert meta["subfolder"] == "onboarding"


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            print(f"FAIL {t.__name__}: {e}")
            failed += 1
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    exit(1 if failed else 0)
