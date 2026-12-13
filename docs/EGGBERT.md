# Speedy Eggbert 1: version 1.1 of Speedy Blupi

Speedy Eggbert (eGames, 1999-06-24, `assets/eggbert/Game/egames.exe`) is version 1.1 of Speedy
Blupi (Epsitec, 1998-10-14, version 1.0). This file records how the two differ, how the
reconstruction builds both, and what it means for the port. Static reads only (2026-10-22).

## Toolchain

- [EVIDENCE] Linked with **VC5 RTM's LINK 5.00.7022**. A probe program linked with each installed
  linker gives the same fingerprint as `egames.exe` only with RTM's:

  | Linker | Version field | Rich header | Separate `.idata` |
  |---|---|---|---|
  | RTM 5.00.7022 | 5.00 | no | yes |
  | SP2 5.02.7132 | 5.02 | no | yes |
  | SP3 5.10.7303 | 5.10 | yes | no |
  | `egames.exe` | 5.00 | no | yes |
  | `BLUPI.EXE` (1.0) | 5.10 | yes | no |

- [EVIDENCE] The reproducing build uses SP3 by default and VC5 RTM for the complete
  `src/blupi.cpp` and `src/event.cpp` translation units. In the initial 2026-12-13
  English control, moving all game sources to RTM lost 13 STRICT bodies, including
  `Display` and `DrawButtons`.
  Changing only the application compiler kept all peers and gained `WindowProc`.
  The compiler switch changes three bytes in the application function payloads.
- [EVIDENCE] The earlier report that all tested compilers gave `8d 49 00` was incorrect.
  At `WindowProc+0x42d`, just after the return and before the first switch table, RTM
  emits `90 8b ff`, matching the original. SP2, SP3 and the tested NT5 compilers give
  `8d 49 00`. SP3 with `/G4`, `/G5`, `/GB` or `/Zp2` retains those three differences.
  The first table starts at +0x430 with either encoding. The unchanged comparator
  verifies all 1,360 bytes and 94 relocations, including the static instance handle.
- [EVIDENCE] In `DrawButtons`, indexing the copied title by
  `line2 - m_filenameBuffer[i]` directly restores all 30 bytes that changed under RTM.
  The named length remains necessary with Blupi's SP3 build. RTM also matches the
  three bytes at `TreatEventBase+0x1abd` before the table at +0x1ac0. The remaining
  eight differing bytes are in the rank-zero toggle and the later window handle load.
- [HYPOTHESIS] The application and event sources may have been recompiled with RTM
  alongside older objects. The exact build history is open.
- [EVIDENCE] The target-scoped EQUIVALENT tier (`tools/equivalence_target.py`, certificates in
  `evidence/equivalence/sb1-*`; `scratch/w-sb1equiv/REPORT.md`) now covers SB1's secondary targets:
  `ChangePhase` and `TreatEventBase` on all eight (14,000 bytes each).
  Eggbert 1's `DoInit` is STRICT with all 235 relocations verified. SB1's
  pinned primary checker and certificates are unchanged; EQUIVALENT never counts as STRICT.
- [EVIDENCE] This linker places uninitialised data straddling the end of `.data`'s raw bytes
  (`g_CDPath`). `tools/cmpfunc.py` now accepts that (all zero either way); the certificates were
  re-certified, and only the comparator hash changed.
- [EVIDENCE] It also keeps a different body for identical-code folding: `CJauge::~CJauge` in
  place of `CMenu::~CMenu`. These are per-target expectations in `targets.json`.

## What version 1.1 changes

- [EVIDENCE] **No gameplay code changed.** Every function of `decmove`, `decblupi`, `decblock`,
  `decdesign` and `decor` is identical, so 1.1 contains no gameplay bug fixes. The levels, demos and
  sounds in the data are identical too.
- [EVIDENCE] **No CD requirement** (`_EGAMES`):
  - `ReadConfig` takes the current directory when `config.def` has no `CD-Rom=` line, and does not
    check for a CD drive; 1.1's `config.def` has no such line.
  - `CheckWorld1` always passes.
- [EVIDENCE] **Quitting**: `ChangePhase` closes the program on `WM_PHASE_BYE`, the goodbye screen,
  where 1.0 does on `WM_PHASE_DOQUIT`; 1.1 shows no goodbye screen.
- [EVIDENCE] **A background image that fails to load** logs `[Cache error]` and
  clears the wait cursor in both versions. Version 1.1 returns to the title,
  while 1.0 retries through the insert-CD screen.
- [EVIDENCE] **"Version 1.1"** on the title screen.
- [EVIDENCE] **Presentation and localisation**:
  - the title image (`INIT.BLP`);
  - one button colour (`BUTTON00.BLP`: the sixth button red instead of green);
  - four accent glyphs in the font (`TEXT.BLP`: acute, grave, `^`, `~` of the third font);
  - the German, Spanish, Italian and Portuguese builds compose `Á Ç ã õ` (and `ì`, except
    Portuguese), and Spanish draws `¡` narrower;
  - the names in the string table.
- [EVIDENCE] Branches inherited from the Speedy Eggbert 2 and Planet Blupi sources are not in 1.1,
  and were removed: the "Eggbert" window title (1.1's is "Blupi"), an epsitec line, disabled
  movies, and a Planet Blupi user folder.

## Matching

[EVIDENCE] 2026-12-13. Each language has 406 STRICT and 6 FOLDED records covering
**127,296 / 141,328** bytes, plus 2 EQUIVALENT functions (14,000 B). The last 32 bytes
are DirectX import thunks and alignment. See [STATUS.md](STATUS.md).

The original inventory lacked `WindowProc` even in the US build, where the complete
function is STRICT. `derive_target.py` now locates its 1,069-byte executable prefix
uniquely in each Eggbert original using the US image, masking addresses for identification
only. The aligned gap between `FlushGame` and `FinishObjects` is exactly 1,360 bytes.
Both switch instructions reference the expected tables, all nine destinations have the
same offsets within the function and the index table and trailing padding match. This
locates the entry at RVA `0x15f0` independently of the callback pointer in `DoInit`.
The shared Eggbert inventory records it. The RTM object also matches the three padding bytes.

With the original inventory, the sole unresolved relocation in `DoInit` was the callback
at offset `0x48`. With the entry restored, the unchanged comparator verifies the full
2,816-byte function at RVA `0x1ed0`. The secondary checker also requires a STRICT result
and rechecks all 235 sites. The 32-byte `CJauge::CJauge` at RVA `0x1ed40` already had one
raw-exact hit and a verified reference from STRICT `CDecor::CDecor` in each language.
Its absence from the primary CSV prevented automatic translation of its acceptance
record. Each target now records that constructor directly.

### Retail inventory audit (2026-12-13)

[EVIDENCE] The shared inventory now accounts for all 408 physical game function
slots in each of the six originals. The four import thunks and their padding occupy
the last 32 bytes. `tools/derive_target.py` checks unique signatures in both images
for `TimerStep`, the `CButton` and `CJauge` constructors and the two DirectPlay
callbacks. It also checks the jump from the movie destructor to `termAVI`.
These functions already passed the object comparison. The new entries add no
coverage and leave the US-to-Eggbert address map unchanged.

[EVIDENCE] Three US body lengths were wrong for Eggbert. Disassembly through
the last return before the next anchor gives these sizes in every language.
The comparator includes alignment in the slot size.

| Function | Eggbert RVA | Body bytes | Slot bytes |
|---|---:|---:|---:|
| ReadConfig | `0x1030` | 656 | 656 |
| CheckWorld1 | `0x19270` | 6 | 16 |
| ChangePhase | `0x19280` | 6,925 | 6,928 |

[EVIDENCE] The shared empty destructor at `0x1ed60` lies between the gauge
constructor and `CJauge::Create`. The menu constructor at `0x1ef60` is immediately
followed by `CMenu::Delete`. With that ownership corrected, `--order oracle`,
`--order eggbert-jauge-before-menu` and the standalone build all put gauge first.
In six relinks this makes RTM LINK keep the shared getter in the gauge unit.
It shifts 37 other functions forward by 16 bytes. The original keeps the network
copy at `0x20be0`. The default comparison order now explicitly puts menu first
to preserve the previous image and getter placement. Neither order reproduces
the complete original layout.

[NEGATIVE] An English test with external linkage on both callback declarations
and definitions restored callback order. With gauge first, all four functions
then landed 16 bytes late. Putting CRT libraries first shortened the text section
by 16 bytes and displaced more functions in both linkage tests. No callback or
library changes were adopted.

| Target | Strict bytes | Notes |
|---|---|---|
| `sb1/eggbert/en` | 127,296 / 141,328 | `_EGAMES` |
| `sb1/eggbert/de` | 127,296 / 141,328 | also `LANGUAGE_DE` (help layout), `LANGUAGE_ACCENTS` |
| `sb1/eggbert/es` | 127,296 / 141,328 | `LANGUAGE_ACCENTS`, `LANGUAGE_ES` (width of `¡`) |
| `sb1/eggbert/fr` | 127,296 / 141,328 | strings only |
| `sb1/eggbert/it` | 127,296 / 141,328 | `LANGUAGE_ACCENTS` |
| `sb1/eggbert/pt` | 127,296 / 141,328 | `LANGUAGE_ACCENTS`, `LANGUAGE_PT` (no `ì`) |

- [EVIDENCE] A negative control fails as it should: Spanish without its defines mismatches in
  `GetCharWidth` and `DrawChar`.
- [EVIDENCE] `ChangePhase`'s 1.1 changes (`scratch/w-eggcp/REPORT.md`): after a background-load or a
  mission-read failure, version 1.1 logs `[Cache error]`, waits for the mouse and returns to the title
  (`WM_PHASE_INIT`) instead of retrying via the disc screen, as Speedy Eggbert 2 does. With them, the
  function's differences fell from 4,374 to 279 bytes in all six languages. The
  subsequent page-selection fix below reduced this to 32. The relinked `.text` has the original's size. The
  return-TRUE body at 0x19270 is now owned by `CEvent::CheckWorld1` (event.cpp's region) with
  `CPixmap::Flush` FOLDED into it; coverage is unchanged.
- [EVIDENCE] `tools/relink.py --target` relinks every 1.1 target with its own linker, order and generated
  resource script (`src/res/sb1-*.rc`, `tools/make_rc.py --target`; `scratch/w-sb1relink/REPORT.md`): no
  unresolved or duplicate symbols. Eggbert 1's `.rsrc` matches except for 71 timestamp fields.
  German and French Speedy Blupi have byte-exact `.rsrc` sections.
  [OPEN] Full `.text`/`.data` image equality.

## Event code in all six languages (2026-12-13)

[EVIDENCE] In both the provider and session lists, `ChangePhase` sets the page
offset to zero and selects the first entry with `m_fileIndex = m_filePageOffset`.
With the earlier literal-zero selection the two statements produce the same stores,
but 247 bytes differ later in the function. Updating either list alone leaves all
247 differences. Updating both matches those bytes in every language and leaves
the four Blupi verifier reports unchanged, including the demo.

[EVIDENCE] The revised proofs cover just the same regions as retail Blupi 1.
`ChangePhase` has 32 differing bytes in the music and WriteInfo tests and 230
verified relocations. `TreatEventBase` has eight differing bytes and 273 verified
relocations. Both remain EQUIVALENT. The earlier 23 additional scheduling regions
and three-byte padding allowance have been removed from the Eggbert declarations.
The regression-gate relinks now place 393 of 412 uniquely mapped accepted functions
at their original RVAs. See [STATUS.md](STATUS.md) for whole-image differences.

## What it means for the port

- **Gameplay:** nothing to change. The port runs 1.1's data with the same game code.
- **Quitting:** with Eggbert data the port closes where 1.1 does. A `WM_PHASE_BYE` message
  becomes `WM_PHASE_DOQUIT` (`games/sb1/game/main.cpp`).
- **CD and paths:** the port's own `main.cpp` and file system replace them for both editions.
- **Presentation and languages:** from the data (title, font, buttons) and the language packs
  (strings and `[chars]`).
- [EVIDENCE] **The version label** is `VERSION_TEXT` (`src/def.h`): "Version 1.1" under `_EGAMES`,
  otherwise "Version 1.0". Every target's preprocessed source is unchanged, and so are all nine
  reports and the relinked image. The port defines it as the recognised edition's label
  (`port/games/sb1/game/port_switches.h`, `language.cpp`), so Eggbert's title screen says
  "Version 1.1" (screenshot, 2026-10-22; the Eggbert golden trace changed in those frames only,
  `port/docs/ORACLE.md`).
- [EVIDENCE] **The Spanish `¡`:** the port compiles `text.cpp` with `LANGUAGE_ES` set, so glyph 5
  has 1.1's Spanish width (5 instead of 10) in every language. Glyph 5 is drawn only for `¡`, and
  only the Spanish pack has `¡`, so no other language's text changes (`ctest -R text`).
- **A background image that fails to load** behaves as in 1.0 in both editions (the port compiles
  `_EGAMES` as 0): it logs, waits for a click and shows the insert-CD screen. Only a damaged game
  folder reaches it.
- The port's own release numbers (1.0.0, 1.1.0, ...) are unrelated to the game's 1.0 and 1.1.

## Shared getter owner (2026-10-24)

[EVIDENCE] In all six Speedy Eggbert 1 originals the 16-byte body at `0x20be0` (identical bytes to
`CJauge::GetHide` and `CNetwork::GetNbSessions`) lies in CNetwork's source-order slot between `EnumSessions`
(`0x20b30`) and `GetSessionName` (`0x20bf0`); jauge.cpp has no free slot between `SetType` and `SetHide`. The
shared inventory (`oracle/sb1-eggbert-en/tu_map.csv`) now credits it to network.cpp: `GetNbSessions` STRICT,
`GetHide` FOLDED into it, in all six targets (`targets.json` overrides). Every other function record, the
primary report and the primary relink (`557ca92e…`) are unchanged; the 18 Eggbert 1 certificates were re-issued
after their proofs re-passed and differ only in the pinned inventory hash (`scratch/w-egginv/REPORT.md`). This
also removes the GetHide/GetNbSessions owner cycle the verifier showed with external network callbacks.
