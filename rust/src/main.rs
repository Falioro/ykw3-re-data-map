use std::path::PathBuf;
use std::process::ExitCode;

use clap::{Parser, Subcommand};

#[derive(Parser)]
#[command(
    name = "ykw3",
    version,
    about = "Pure-Rust CLI mirror of ykw3-re-data-map tools (Yo-kai Watch 3, Nintendo 3DS)"
)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Decompress an L5CC chunk (methods 0-4)
    L5cc {
        input: PathBuf,
        #[arg(short, long)]
        output: Option<PathBuf>,
    },
    /// Verify NCCH crypto, ExeFS SHA-256, and extract/decompress `.code`
    Lzss {
        rom: PathBuf,
        #[arg(short, long)]
        output: Option<PathBuf>,
        #[arg(long = "compressed-out")]
        compressed_out: Option<PathBuf>,
    },
    /// Sniff and inspect a Level-5 T2b `.cfg.bin` file
    Cfgbin {
        path: PathBuf,
        #[arg(long)]
        tags: bool,
        #[arg(long, default_value_t = 0)]
        dump: usize,
    },
    /// Run reference PRNG (`lcg`, `xorshift`, or `mt19937`)
    Rng {
        kind: String,
        #[arg(long, default_value = "0")]
        seed: String,
        #[arg(long, default_value_t = 10)]
        count: usize,
    },
    /// Inspect or decrypt `head.yw` and `game%d.yw` saves (YWCipher + AES-128-CCM)
    Save {
        #[command(subcommand)]
        action: SaveCmd,
    },
    /// List, verify, index, or extract files from an ARC0 archive
    Arc0 {
        #[arg(long)]
        archive: PathBuf,
        #[arg(long)]
        name: Option<String>,
        #[arg(long, default_value = "extracted")]
        out: PathBuf,
        #[arg(long = "preserve-path")]
        preserve_path: bool,
        #[arg(long)]
        list: bool,
        #[arg(long)]
        grep: Option<String>,
        #[arg(long = "write-index")]
        write_index: Option<PathBuf>,
    },
    /// List or selectively extract files from IVFC Level-3 RomFS
    Romfs {
        rom: PathBuf,
        #[arg(long, default_value = "work")]
        out: PathBuf,
        #[arg(long = "pattern")]
        patterns: Vec<String>,
        #[arg(long)]
        list: bool,
        #[arg(long = "preserve-path")]
        preserve_path: bool,
        #[arg(long)]
        overwrite: bool,
    },
    /// Inspect or compare decrypted YKW3 `.3ds` ROMs
    RomDiff {
        #[command(subcommand)]
        action: RomDiffCmd,
    },
    /// Inspect Level-5 `XQ32` scripts and `XPCK` archives
    Xq { path: PathBuf },
    /// Count Crank-a-kai machine & prize config tags
    Capsule {
        #[arg(long)]
        machine_cfg: Option<PathBuf>,
        #[arg(long)]
        prize_cfg: Option<PathBuf>,
    },
    /// Crank-a-kai predictor (`list-coins`, `predict`, `from-save`)
    CrankPredict {
        #[command(subcommand)]
        action: CrankCmd,
    },
    /// Yo-kai stats, EXP curve, and catalog inspector
    Yokai {
        #[command(subcommand)]
        action: YokaiCmd,
    },
    /// Items, fusions, shops & medallium summary
    ItemsShops {
        #[arg(long)]
        dir: PathBuf,
    },
    /// Compute 3x3 battle damage or hit-chance clamping
    BattleCalc {
        #[arg(long)]
        base: f64,
        #[arg(long, default_value_t = 1.0)]
        elem: f64,
        #[arg(long)]
        guard: bool,
        #[arg(long)]
        crit: bool,
        #[arg(long, default_value_t = 100)]
        variance: i32,
    },
    /// Busters T summary inspector
    BustersT {
        #[arg(long)]
        dir: PathBuf,
    },
    /// Minigames, QR codes & passwords summary inspector
    Minigames {
        #[arg(long)]
        dir: PathBuf,
    },
    /// World, weather, quests, creatures & trophies summary inspector
    WorldEvents {
        #[arg(long)]
        dir: PathBuf,
    },
    /// Validate extracted `.cfg.bin` tables against `data/tables.json`
    Validate {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        spec: Option<PathBuf>,
        #[arg(long)]
        phase: Option<i64>,
        #[arg(long, default_value = "en")]
        lang: String,
        #[arg(long)]
        strict: bool,
    },
    /// Native TCP GDB RSP client for Azahar (`-g 24689`)
    AzaharGdb {
        #[arg(long, default_value = "127.0.0.1")]
        host: String,
        #[arg(long, default_value_t = 24689)]
        port: u16,
        #[command(subcommand)]
        action: GdbCmd,
    },
}

#[derive(Subcommand)]
enum SaveCmd {
    Inspect {
        head: PathBuf,
        game: Option<PathBuf>,
        #[arg(long)]
        json: bool,
    },
    Decrypt {
        #[arg(long)]
        head: PathBuf,
        #[arg(long)]
        game: Option<PathBuf>,
        #[arg(short, long)]
        output: PathBuf,
    },
}

#[derive(Subcommand)]
enum RomDiffCmd {
    Inspect {
        rom: PathBuf,
        #[arg(long)]
        json: bool,
    },
    Compare {
        base: PathBuf,
        others: Vec<PathBuf>,
        #[arg(long = "no-redact")]
        no_redact: bool,
        #[arg(long = "json-out")]
        json_out: Option<PathBuf>,
    },
}

#[derive(Subcommand)]
enum CrankCmd {
    ListCoins {
        #[arg(long = "machine-cfg")]
        machine_cfg: PathBuf,
        #[arg(long)]
        json: bool,
    },
    Predict {
        #[arg(long = "prize-cfg")]
        prize_cfg: PathBuf,
        #[arg(long = "pool-id")]
        pool_id: String,
        #[arg(long)]
        seed: Option<String>,
        #[arg(long, num_args = 4)]
        state: Option<Vec<String>>,
        #[arg(long, default_value_t = 10)]
        steps: usize,
        #[arg(long)]
        json: bool,
    },
    FromSave {
        #[arg(long)]
        head: PathBuf,
        #[arg(long)]
        game: PathBuf,
        #[arg(long)]
        json: bool,
    },
}

#[derive(Subcommand)]
enum YokaiCmd {
    Summary {
        #[arg(long)]
        dir: PathBuf,
    },
    Catalog {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long, default_value = "en")]
        lang: String,
        #[arg(long, default_value_t = 0)]
        limit: usize,
        #[arg(long, default_value = "json")]
        format: String,
    },
    Exp {
        #[arg(long)]
        level: i32,
        #[arg(long, default_value_t = 0)]
        curve: usize,
    },
    Stats {
        #[arg(long)]
        base1: i32,
        #[arg(long)]
        base99: i32,
        #[arg(long)]
        level: i32,
        #[arg(long, default_value_t = 0)]
        iv1: i32,
        #[arg(long, default_value_t = 0)]
        iv2: i32,
        #[arg(long, default_value_t = 0)]
        flat: i32,
    },
}

#[derive(Subcommand)]
enum GdbCmd {
    ReadPrng,
    ReadMem { address: String, size: String },
}

fn main() -> ExitCode {
    let cli = Cli::parse();
    let code = match cli.command {
        Commands::L5cc { input, output } => ykw3::l5cc::run_cli(&input, output.as_deref()),
        Commands::Lzss {
            rom,
            output,
            compressed_out,
        } => ykw3::lzss::run_cli(&rom, output.as_deref(), compressed_out.as_deref()),
        Commands::Cfgbin { path, tags, dump } => ykw3::cfgbin::run_cli(&path, tags, dump),
        Commands::Rng { kind, seed, count } => match ykw3::yw_save::parse_u32_auto(&seed) {
            Ok(s) => ykw3::rng::run_cli(&kind, s, count),
            Err(e) => {
                eprintln!("error: {e}");
                2
            }
        },
        Commands::Save { action } => match action {
            SaveCmd::Inspect { head, game, json } => {
                ykw3::yw_save::run_cli_inspect(&head, game.as_deref(), json)
            }
            SaveCmd::Decrypt { head, game, output } => {
                ykw3::yw_save::run_cli_decrypt(&head, game.as_deref(), &output)
            }
        },
        Commands::Arc0 {
            archive,
            name,
            out,
            preserve_path,
            list,
            grep,
            write_index,
        } => ykw3::arc0::run_cli(
            &archive,
            name.as_deref(),
            &out,
            preserve_path,
            list,
            grep.as_deref(),
            write_index.as_deref(),
        ),
        Commands::Romfs {
            rom,
            out,
            patterns,
            list,
            preserve_path,
            overwrite,
        } => ykw3::romfs::run_cli(&rom, &out, &patterns, list, preserve_path, overwrite),
        Commands::RomDiff { action } => match action {
            RomDiffCmd::Inspect { rom, json } => ykw3::rom_diff::run_cli_inspect(&rom, json),
            RomDiffCmd::Compare {
                base,
                others,
                no_redact,
                json_out,
            } => ykw3::rom_diff::run_cli_compare(&base, &others, no_redact, json_out.as_deref()),
        },
        Commands::Xq { path } => ykw3::xq::run_cli(&path),
        Commands::Capsule {
            machine_cfg,
            prize_cfg,
        } => ykw3::capsule::run_cli(machine_cfg.as_deref(), prize_cfg.as_deref()),
        Commands::CrankPredict { action } => match action {
            CrankCmd::ListCoins { machine_cfg, json } => {
                ykw3::crank_predict::run_cli_list_coins(&machine_cfg, json)
            }
            CrankCmd::Predict {
                prize_cfg,
                pool_id,
                seed,
                state,
                steps,
                json,
            } => ykw3::crank_predict::run_cli_predict(
                &prize_cfg,
                &pool_id,
                seed.as_deref(),
                state.as_deref(),
                steps,
                json,
            ),
            CrankCmd::FromSave { head, game, json } => {
                ykw3::crank_predict::run_cli_from_save(&head, &game, json)
            }
        },
        Commands::Yokai { action } => match action {
            YokaiCmd::Summary { dir } => ykw3::yokai::run_cli_summary(&dir),
            YokaiCmd::Catalog {
                dir,
                lang,
                limit,
                format,
            } => ykw3::yokai::run_cli_catalog(&dir, &lang, limit, &format),
            YokaiCmd::Exp { level, curve } => match ykw3::yokai::exp_to_next_level(level, curve) {
                Ok(v) => {
                    println!("{v}");
                    0
                }
                Err(e) => {
                    eprintln!("error: {e}");
                    1
                }
            },
            YokaiCmd::Stats {
                base1,
                base99,
                level,
                iv1,
                iv2,
                flat,
            } => match ykw3::yokai::compute_stat_exact(base1, base99, level, iv1, iv2, flat) {
                Ok(v) => {
                    println!("{v}");
                    0
                }
                Err(e) => {
                    eprintln!("error: {e}");
                    1
                }
            },
        },
        Commands::ItemsShops { dir } => ykw3::items_shops::run_cli_summary(&dir),
        Commands::BattleCalc {
            base,
            elem,
            guard,
            crit,
            variance,
        } => match ykw3::battle_calc::apply_damage_modifiers(base, elem, guard, crit, variance) {
            Ok(v) => {
                println!("{v}");
                0
            }
            Err(e) => {
                eprintln!("error: {e}");
                1
            }
        },
        Commands::BustersT { dir } => ykw3::busters_t::run_cli_summary(&dir),
        Commands::Minigames { dir } => ykw3::minigames::run_cli_summary(&dir),
        Commands::WorldEvents { dir } => ykw3::world_events::run_cli_summary(&dir),
        Commands::Validate {
            dir,
            spec,
            phase,
            lang,
            strict,
        } => ykw3::validate::run_cli(&dir, spec.as_deref(), phase, &lang, strict),
        Commands::AzaharGdb { host, port, action } => match action {
            GdbCmd::ReadPrng => ykw3::azahar_gdb::run_cli_read_prng(&host, port),
            GdbCmd::ReadMem { address, size } => {
                ykw3::azahar_gdb::run_cli_read_mem(&host, port, &address, &size)
            }
        },
    };
    ExitCode::from(code as u8)
}
