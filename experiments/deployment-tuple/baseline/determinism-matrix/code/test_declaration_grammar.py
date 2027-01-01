"""The grammar a declaration is read in. Admin's toml crate reads TOML 1.1
and is the authority on what a declaration says. This harness reads with
Python's tomllib and holds no narrower rule of its own: from Python 3.15
that reads 1.1 too, and before it reads 1.0, so there a declaration in
syntax only 1.1 has is refused by name (WeaverTools #66).

Run with `python3 test_declaration_grammar.py` or under pytest.
"""
import os
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "cross-precision-repro"))

import confirm_cells as base  # noqa: E402
from determinism_matrix import with_declared_seed  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
# The fixture is weaver-analysis's, and since the suite split of 2026-09-30
# that crate is its own repository beside this one rather than a member of
# this tree. The sibling is the suite workshop's layout; WEAVER_ANALYSIS_DIR
# names it where the checkouts sit elsewhere.
ANALYSIS = os.environ.get("WEAVER_ANALYSIS_DIR",
                          os.path.join(REPO, "..", "WeaverAnalysis"))
DERIVED = os.path.join(ANALYSIS, "tests", "fixtures", "derived-surrogate.toml")

# A declaration only TOML 1.1 reads: its inline tables span lines, and each
# ends with a comma.
MULTILINE_INLINE = """session = "s-karl-1"

[spu-instruction.decoder]
model-binding = {
  artifact = "/models/a.gguf", # its comment stays
}
tunable-values = {
  seed = 451234785645,
}
"""
NO_TOML = "session = \n"


def python_reads_1_1():
    try:
        tomllib.loads("a = {\n}")
    except tomllib.TOMLDecodeError:
        return False
    return True


def refusal(act):
    """What `act` refuses with, or None where it does not refuse."""
    try:
        act()
    except ValueError as e:
        return str(e)
    return None


def test_the_declaration_weaver_analysis_writes_is_read_here():
    # The one declaration the suite writes by serializer, pinned byte for
    # byte by weaver-analysis's driver and parsed by weaver-types's config
    # tests, read here by tomllib too. Perturbation: cut the file inside a
    # string and this refuses.
    # The fixture carries one character outside the Basic Multilingual Plane,
    # so tomllib is shown decoding it. weaver-analysis's derive wrote
    # it in the identity block until the identity ruling removed that block
    # from diagnostic declarations (WeaverAnalysis #29), and now writes it in
    # the model binding's artifact. Either place is accepted, so this test
    # holds on both sides of that change.
    with open(DERIVED, "rb") as fh:
        document = tomllib.load(fh)
    decoder = document["spu-instruction"]["decoder"]
    if "identity" in decoder:
        text = decoder["identity"][0]["content"][0]["text"]
        assert text.startswith("You are Karl \U0001F600"), text
    else:
        artifact = decoder["model-binding"]["artifact"]
        assert artifact.endswith("q8_0 \U0001F600.gguf"), artifact


def test_a_toml_1_1_declaration_is_read_where_python_reads_1_1():
    # Admin's parser takes this text, so the harness takes it wherever its
    # Python can, and rewrites it with every other byte kept. Where Python
    # cannot, the refusal says that the version is the cause. Perturbation:
    # refuse what 1.0 lacks whatever Python reads, and 3.15 fails here; drop
    # the version from the refusal, and 3.14 does.
    said = refusal(lambda: base.declaration_seed(MULTILINE_INLINE))
    if not python_reads_1_1():
        assert said and "is not a TOML document this Python reads" in said and "TOML 1.1" in said, said
        return
    assert said is None, said
    assert base.declaration_seed(MULTILINE_INLINE) == 451234785645
    assert with_declared_seed(MULTILINE_INLINE, 7) == MULTILINE_INLINE.replace("451234785645", "7")
    assert base.with_artifact(MULTILINE_INLINE, "/b.gguf") == MULTILINE_INLINE.replace("/models/a.gguf", "/b.gguf")


def test_a_text_that_is_no_toml_is_refused_by_name():
    # On every Python, and at preflight with the file's name. Perturbation:
    # let tomllib's own error through and the message loses the document.
    said = refusal(lambda: base.declaration_seed(NO_TOML))
    assert said and said.startswith("the declaration is not a TOML document this Python reads"), said
    with tempfile.TemporaryDirectory() as tmp:
        decl = os.path.join(tmp, "karl.toml")
        with open(decl, "w") as fh:
            fh.write(NO_TOML)
        cfg = dict(declaration=decl, admin_bin="/bin/true", repo=tmp)
        said = refusal(lambda: base.run_files(cfg, rewrites=False))
        assert said and "is not a TOML document this Python reads" in said and decl in said, said


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
