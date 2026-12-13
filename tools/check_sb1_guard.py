"""Check a ChangePhase guard experiment against a passing retail SB1 relink.

    .pyenv/python.exe tools/check_sb1_guard.py build/gate-LABEL-sb1-blupi-us --early-demo
    .pyenv/python.exe tools/check_sb1_guard.py build/gate-LABEL-sb1-blupi-us --object scratch/.../event.obj

The candidate must preserve the baseline's relocation records, addends and all
other event functions. This diagnostic never replaces or writes a certificate.
"""
import argparse
import json
from pathlib import Path
import tempfile

import pefile

import cmpfunc
import equivalence
import equivalence_target
import relink
import targets


def require(condition, message):
    if not condition:
        raise ValueError(message)


def functions(coff):
    items = list(coff.functions())
    by_name = {f.name: f for f in items}
    require(len(by_name) == len(items), "ambiguous function names")
    return by_name


def sites(coff, function):
    return [(r.offset - function.start, r.typ, coff.sym_by_index[r.symbol_index].name)
            for r in function.relocs]


def call_target(image, address):
    raw = image.get_data(address, 5)
    require(len(raw) == 5 and raw[0] == 0xe8, "expected direct call")
    return address + 5 + int.from_bytes(raw[1:], "little", signed=True)


def early_demo(source):
    """Keep the original file encoding and mixed line endings in the candidate."""
    first = b"if ((m_phase == WM_PHASE_PLAY || phase != WM_PHASE_PLAY) &&"
    last = b"phase != WM_PHASE_GAMEWRITE &&"
    require(source.count(first) == 1, "expected the retail music guard")
    start = source.index(first)
    stop = source.index(b"m_pSound->StopMusic();", start)
    lines = source[start:stop].splitlines(keepends=True)
    require(lines[6].strip() == last and lines[7].strip() == b"!m_bDemoPlay)",
            "expected the trailing demo check")
    lines[6] = lines[6].replace(b" &&", b")")
    lines.insert(1, lines.pop(7).replace(b")", b" &&"))
    return source[:start] + b"".join(lines) + source[stop:]


def check(folder, candidate):
    def read(name):
        return json.loads((folder / name).read_bytes())

    build = read("build.json")
    target = targets.load(build["target"])
    require(target.name.startswith("sb1/") and target.status in ("primary", "active")
            and "_DEMO=1" not in target.defines, "retail SB1 required")
    target.check_exe()
    gate = read("gate.json")
    require(gate["status"] == "PASS" and gate["equivalence"]["ChangePhase"]["status"] == "EQUIVALENT",
            "expected a passing baseline with certified ChangePhase")
    image = pefile.PE(str(target.exe), fast_load=True)
    exe = folder / targets.build_spec(target.name).image_name
    require(read("layout.json")["candidate_sha256"] == equivalence.digest(exe), "stale relink")
    linked = pefile.PE(str(exe), fast_load=True)

    def unit(source):
        record = build["objects"][source]
        path = Path(record["path"])
        require(equivalence.digest(path) == record["sha256"], f"stale {source} object")
        return cmpfunc.Coff(path)

    manifest = target.manifest()
    entries = (manifest["equivalent_functions"] if target.primary
               else equivalence_target.declarations(target, manifest))
    entry, = [e for e in entries if e["name"] == "ChangePhase"]
    symbol, start = entry["symbol"], int(entry["rva"], 0)
    before = unit("src/event.cpp")
    if candidate is None:
        import fnprobe
        out = targets.ROOT / "build" / "guard-probe" / target.slug
        out.mkdir(parents=True, exist_ok=True)
        # A previous probe's local headers would shadow the production headers.
        with tempfile.TemporaryDirectory(dir=out) as isolated:
            path = Path(isolated) / "event.cpp"
            path.write_bytes(early_demo((targets.ROOT / "src/event.cpp").read_bytes()))
            previous = fnprobe.TARGET
            try:
                fnprobe.TARGET = target
                candidate = fnprobe.compile_unit("src/event.cpp", path, out)
            finally:
                fnprobe.TARGET = previous
    after = cmpfunc.Coff(candidate)
    old, new = functions(before), functions(after)
    certificate = json.loads((targets.ROOT / entry["certificate"]).read_bytes())
    require(certificate["oracle_sha256"] == target.sha256 and
            certificate["payload_sha256"] == equivalence.payload_hash(before, old[symbol]),
            "baseline does not match the current certificate")
    require(old.keys() == new.keys(), "event function set changed")
    for name in old:
        require(sites(before, old[name]) == sites(after, new[name]), f"{name} relocation changed")
        if name != symbol:
            require(old[name].data == new[name].data, f"{name} bytes changed")
    f = new[symbol]
    require(len(f.data) == len(old[symbol].data) == 6928, "ChangePhase extent changed")
    require(old[symbol].data[:0xc5] == f.data[:0xc5] and old[symbol].data[0x110:] == f.data[0x110:],
            "change outside the music guard")
    require(not any(0xc5 - 3 <= off < 0x110 for off, _, _ in sites(after, f)), "relocated guard")
    raw = image.get_data(start, len(f.data))
    # The US standalone declaration predates the secondary CFG checks.
    if target.primary:
        entry = dict(entry, code_end="0x1b07", regions=[["0xc5", "0x110"], ["0x5f0", "0x5fc"]])
    _, checks = equivalence_target.sb1_structure(f, raw, after, entry, start, image.OPTIONAL_HEADER.ImageBase)

    # Check the only live SB1 getter for which cmpfunc lacks a STRICT caller.
    # Both original calls and the actual linked calls must reach the owner.
    accepted = {a["symbol"]: int(str(a["rva"]), 0) for a in manifest["accepted_functions"]}
    owner = "?GetEnable@CSound@@QAEHXZ"
    symbols = relink.read_map(exe.with_suffix(".map"))

    def linked_rva(name):
        item, = [s for s in symbols if s["name"] == name]
        return item["va"] - linked.OPTIONAL_HEADER.ImageBase

    body = functions(unit("src/sound.cpp"))[owner]
    require(not body.relocs and len(body.data) == 16 and
            image.get_data(accepted[owner], 16) == body.data == linked.get_data(linked_rva(owner), 16),
            "sound getter body changed")
    pixmap = functions(unit("src/pixmap.cpp"))
    load = "?LoadImages@CDecor@@QAEHXZ"
    block = unit("src/decblock.cpp")
    for coff, caller, rva, getter in (
            (after, f, start, "?GetTrueColorBack@CPixmap@@QAEHXZ"),
            (block, functions(block)[load], accepted[load], "?GetTrueColorDecor@CPixmap@@QAEHXZ")):
        off, = [k for k, typ, name in sites(coff, caller) if typ == 0x14 and name == getter]
        require(caller.data[off-1:off+4] == b"\xe8\0\0\0\0", "unexpected call addend")
        require(not pixmap[getter].relocs and pixmap[getter].data == body.data, "getter body differs")
        require(call_target(image, rva + off - 1) == accepted[owner], "original getter target differs")
        require(call_target(linked, linked_rva(caller.name) + off - 1) == linked_rva(getter)
                == linked_rva(owner), "linked getter target differs")
    return (f"{target.name}  {len(old)-1} peers unchanged, {len(f.relocs)} relocation records unchanged, "
            f"{checks['differing_bytes']} differing bytes outside relocations, "
            f"both color calls reach shared getter at original RVA {accepted[owner]:#x}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relink_dir", type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--object", type=Path, dest="candidate")
    choice.add_argument("--early-demo", action="store_true", help="compile the earlier demo playback test")
    args = parser.parse_args()
    try:
        print(check(args.relink_dir, args.candidate))
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
