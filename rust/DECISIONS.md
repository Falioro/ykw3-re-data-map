# Architecture Decisions — `ykw3` (Pure Rust Mirror)

- **ADR-001 (Binary shape):** Single unified CLI binary `ykw3` inside `rust/` with one subcommand per Python tool.
- **ADR-002 (Python coexistence):** `tools/*.py` and `tests/*.py` remain 100% untouched. Zero Python runtime dependency.
- **ADR-003 (Full scope):** All 19 Python modules ported, including pure-Rust FIPS 197 + RFC 3610 AES-128-CCM (`yw_save.rs`), multi-ROM SHA-256 comparator (`rom_diff.rs`), selective IVFC Level-3 RomFS extractor (`romfs.rs`), and native TCP GDB RSP client (`azahar_gdb.rs`).
- **ADR-004 (Parity):** Exact byte, stdout, JSON, and exit-code parity verified via automated Rust-vs-Python differential tests on synthetic fixtures (no ROMs required).
- **ADR-005 (Dependencies & CI):** Minimal crates only (`clap`, `crc32fast`, `encoding_rs`, `serde_json`, `sha2`). CI job `rust` runs on Ubuntu + Windows (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`).
- **ADR-006 / ADR-007 (Hygiene):** `.gitignore` ignores `rust/target/`. Zero ROMs, `.code` binaries, saves, or keys ever stored (`LEGAL.md`).
