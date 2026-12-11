"""The Rust toolchain in force at the repository the stack was built from,
with what runs the SPU beside it.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
from . import admin_config, python_spu, shell


def toolchain(cfg, spu=None):
    """The Rust toolchain in force at the repository, not the ambient one,
    and what runs the SPU.

    **`rustc --version` answers differently depending on where it is run.**
    `rust-toolchain.toml` overrides per directory, so a driver launched
    outside the repository reports the box's default compiler while the
    binaries were built with the pin. That is not hypothetical: of the three
    olympus arms of 2026-08-27, all running one installed binary set at
    `experiment-a9634c0`, two recorded `1.95.0-nightly` and the Ada arm
    recorded `1.97.1`. One build, two claimed compilers, the difference
    being the launch directory.

    Read with `cwd` at the repository so the pin applies, and the active
    toolchain recorded beside it so an override is visible rather than
    silent.

    **The SPU's runtime rides beside it**, under `spu`, for the SPU the caller
    resolved once for every collector: a binary is the `rustc` above's, and a
    Python SPU is its interpreter's version and the lock's sha256, without
    which a run served by `python-spu` would record the compiler of every
    organ but the one that decodes.
    """
    repo = cfg.get("repo")
    if not repo:
        # **Not `.`, which is the defect this reader exists to end.** The
        # matrix driver reads only `trace` and `declaration` from its config,
        # so a config omitting `repo` is valid today and a fallback to the
        # launch directory would read the ambient compiler again with nothing
        # saying the pin was not applied.
        return {"unreadable": "the config names no repo, so the pin's"
                              " directory is unknown"}
    version = shell.sh(["rustc", "--version"], cwd=repo)
    if version.returncode != 0:
        return {"unreadable": f"rustc exit {version.returncode} at {repo}: "
                              f"{version.stderr.strip()[:200]}"}
    active = shell.sh(["rustup", "show", "active-toolchain"], cwd=repo)
    out = {"rustc": version.stdout.strip()}
    # The toolchain marker is the part that distinguishes a pin in force from
    # a box default, so its absence is named rather than left as a bare null.
    #
    # **The note rides the entry rather than a key beside it.** An earlier
    # form wrote `active_toolchain_unreadable` at the top level, which
    # `is_reading` does not look at - so a half-failed toolchain passed as a
    # reading and broke the one-failure-key invariant that test rests on. It
    # was latent only because this reader is not read twice; the moment it is,
    # a `rustup` that fails once and succeeds once reports the toolchain as
    # having changed mid-run.
    if active.returncode == 0 and active.stdout.strip():
        out["active_toolchain"] = active.stdout.strip().splitlines()[0]
    else:
        # Named for the condition rather than templated over it: a clean exit
        # with nothing on either stream would read as `rustup exit 0:`, a
        # failure record naming no failure, which is the silent absence the
        # rest of this act removes.
        if active.returncode == 127:
            # **Absent is a reading, not a failure.** A distro `rust` with no
            # rustup is an ordinary box, stable across both reads, and the
            # `rustc` string above is still the comparison's meat. Marking it
            # unreadable made the whole toolchain permanently incomparable on
            # such a box and threw the good half away - defect 3 of #379.
            out["active_toolchain"] = {"absent": "no rustup on this box"}
        elif active.returncode == 0:
            out["active_toolchain"] = {
                "unreadable": "rustup exited cleanly and said nothing"}
        else:
            said = active.stderr.strip()[:200]
            out["active_toolchain"] = {"unreadable":
                f"rustup exit {active.returncode}" + (f": {said}" if said else "")}
    out["spu"] = python_spu._spu_runtime(cfg, (spu if spu is not None else admin_config._resolve_spu(cfg))[0])
    return out
