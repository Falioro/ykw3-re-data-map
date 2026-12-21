# Migration Map — `ykw3-re-data-map` → `ykw3`

| Wave | Python Tool | Rust Module | Subcommand | Status | Parity & Tests |
|---|---|---|---|---|---|
| 1 | `tools/l5cc.py` | `src/l5cc.rs` | `ykw3 l5cc` | done | used by `arc0` & `xq` parity |
| 1 | `tools/lzss.py` | `src/lzss.rs` | `ykw3 lzss` | done | `parity_lzss_romfs_rom_diff` (exact stdout + exit) |
| 1 | `tools/cfgbin.py` | `src/cfgbin.rs` | `ykw3 cfgbin` | done | `parity_cfgbin_arc0_xq_save_crank_yokai_validate` |
| 1 | `tools/rng.py` | `src/rng.rs` | `ykw3 rng` | done | compiled, clippy clean |
| 1 | `tools/yw_save.py` | `src/yw_save.rs` | `ykw3 save` | done | 1 unit (AES-128-CCM) + `parity_cfgbin_arc0_xq_save_crank_yokai_validate` |
| 1 | `tools/arc0_extract.py` | `src/arc0.rs` | `ykw3 arc0` | done | `parity_cfgbin_arc0_xq_save_crank_yokai_validate` |
| 1 | `tools/romfs_extract.py` | `src/romfs.rs` | `ykw3 romfs` | done | `parity_lzss_romfs_rom_diff` (list + extract) |
| 1 | `tools/rom_diff.py` | `src/rom_diff.rs` | `ykw3 rom-diff` | done | `parity_lzss_romfs_rom_diff` (inspect + compare) |
| 1 | `tools/xq.py` | `src/xq.rs` | `ykw3 xq` | done | `parity_cfgbin_arc0_xq_save_crank_yokai_validate` |
| 2 | `tools/capsule.py` | `src/capsule.rs` | `ykw3 capsule` | done | used by `crank_predict` parity |
| 2 | `tools/crank_predict.py` | `src/crank_predict.rs` | `ykw3 crank-predict` | done | `parity_cfgbin_arc0_xq_save_crank_yokai_validate` (`predict` + `from-save`) |
| 2 | `tools/yokai.py` | `src/yokai.rs` | `ykw3 yokai` | done | `parity_cfgbin_arc0_xq_save_crank_yokai_validate` (`exp` + `stats`) |
| 2 | `tools/items_shops.py` | `src/items_shops.rs` | `ykw3 items-shops` | done | compiled, clippy clean |
| 2 | `tools/battle_calc.py` | `src/battle_calc.rs` | `ykw3 battle-calc` | done | 1 unit test (damage/hit clamp) |
| 2 | `tools/busters_t.py` | `src/busters_t.rs` | `ykw3 busters-t` | done | compiled, clippy clean |
| 2 | `tools/minigames.py` | `src/minigames.rs` | `ykw3 minigames` | done | compiled, clippy clean |
| 2 | `tools/world_events.py` | `src/world_events.rs` | `ykw3 world-events` | done | compiled, clippy clean |
| 2 | `tools/validate.py` | `src/validate.rs` | `ykw3 validate` | done | `parity_cfgbin_arc0_xq_save_crank_yokai_validate` |
| 3 | `tools/azahar_gdb.py` | `src/azahar_gdb.rs` | `ykw3 azahar-gdb` | done | 1 mock TCP RSP loopback unit test |

**Verification summary:**
- `cargo fmt --check` — pass
- `cargo clippy --all-targets -- -D warnings` — pass (0 warnings)
- `cargo test` — `3` unit tests + `2` multi-tool differential parity suites passed (`0` failed)
- `YKW3_RELEASE_CHECK=1 python -m unittest discover -s tests` — `44` tests OK (`12` skipped, `tools/` and `tests/` untouched)
