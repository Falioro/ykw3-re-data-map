//! Differential parity tests comparing pure-Rust `ykw3` against `tools/*.py`
//! on synthetic temporary fixtures (no ROMs, saves, or game assets required).

use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicUsize, Ordering};

use sha2::{Digest, Sha256};

static COUNTER: AtomicUsize = AtomicUsize::new(0);

struct TempDir(PathBuf);

impl TempDir {
    fn new(prefix: &str) -> Self {
        let id = COUNTER.fetch_add(1, Ordering::Relaxed);
        let dir =
            std::env::temp_dir().join(format!("ykw3_parity_{prefix}_{}_{id}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        Self(dir)
    }
    fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn repo_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .to_path_buf()
}

fn python_exe() -> &'static str {
    for cand in ["python", "python3"] {
        if Command::new(cand).arg("--version").output().is_ok() {
            return cand;
        }
    }
    panic!("python not found in PATH");
}

fn run_rs(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_ykw3"))
        .args(args)
        .output()
        .unwrap()
}

fn run_py(script: &str, args: &[&str]) -> Output {
    Command::new(python_exe())
        .env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8")
        .arg(repo_root().join("tools").join(script))
        .args(args)
        .output()
        .unwrap()
}

fn norm(b: &[u8]) -> String {
    String::from_utf8_lossy(b).replace("\r\n", "\n")
}

fn assert_parity(name: &str, py: &Output, rs: &Output) {
    assert_eq!(
        rs.status.code(),
        py.status.code(),
        "[{name}] exit code mismatch\npy stderr: {}\nrs stderr: {}",
        norm(&py.stderr),
        norm(&rs.stderr)
    );
    assert_eq!(
        norm(&rs.stdout),
        norm(&py.stdout),
        "[{name}] stdout mismatch\n--- PY ---\n{}\n--- RS ---\n{}",
        norm(&py.stdout),
        norm(&rs.stdout)
    );
}

fn l5_raw(data: &[u8]) -> Vec<u8> {
    let mut out = ((data.len() as u32) << 3).to_le_bytes().to_vec();
    out.extend_from_slice(data);
    out
}

/// Builds a valid YKW3 T2b CfgBin (encoding flag at `buf[-0x0A]`).
fn build_t2b(nodes: &[(&str, Vec<(u8, u32)>)], strings: &[u8], utf8: bool) -> Vec<u8> {
    let mut body = Vec::new();
    let mut unique_names: Vec<&str> = Vec::new();
    for (name, fields) in nodes {
        if !unique_names.contains(name) {
            unique_names.push(name);
        }
        body.extend_from_slice(&crc32fast::hash(name.as_bytes()).to_le_bytes());
        let n = fields.len();
        let type_bytes = (1 + n.div_ceil(4)).div_ceil(4) * 4;
        let mut desc = vec![0xFFu8; type_bytes];
        desc[0] = n as u8;
        for (i, &(ft, _)) in fields.iter().enumerate() {
            let bi = 1 + i / 4;
            let sh = (i % 4) * 2;
            desc[bi] &= !(3 << sh);
            desc[bi] |= (ft & 3) << sh;
        }
        body.extend_from_slice(&desc);
        for &(_, v) in fields {
            body.extend_from_slice(&v.to_le_bytes());
        }
    }
    let mut buf = Vec::new();
    let str_off = 0x10 + body.len();
    buf.extend_from_slice(&(nodes.len() as u32).to_le_bytes());
    buf.extend_from_slice(&(str_off as u32).to_le_bytes());
    buf.extend_from_slice(&(strings.len() as u32).to_le_bytes());
    let str_cnt = strings.iter().filter(|&&b| b == 0).count() as u32;
    buf.extend_from_slice(&str_cnt.to_le_bytes());
    buf.extend_from_slice(&body);
    buf.extend_from_slice(strings);
    while !buf.len().is_multiple_of(16) {
        buf.push(0);
    }
    let mut key_strs = Vec::new();
    let mut key_recs = Vec::new();
    for name in &unique_names {
        let rel = key_strs.len() as u32;
        key_strs.extend_from_slice(name.as_bytes());
        key_strs.push(0);
        key_recs.extend_from_slice(&crc32fast::hash(name.as_bytes()).to_le_bytes());
        key_recs.extend_from_slice(&rel.to_le_bytes());
    }
    let k_str_off = 0x10 + key_recs.len();
    let k_len = k_str_off + key_strs.len();
    buf.extend_from_slice(&(k_len as u32).to_le_bytes());
    buf.extend_from_slice(&(unique_names.len() as u32).to_le_bytes());
    buf.extend_from_slice(&(k_str_off as u32).to_le_bytes());
    buf.extend_from_slice(&(key_strs.len() as u32).to_le_bytes());
    buf.extend_from_slice(&key_recs);
    buf.extend_from_slice(&key_strs);
    while buf.len() < 0x10 {
        buf.push(0);
    }
    let mut footer = [0u8; 0x10];
    footer[0..4].copy_from_slice(&ykw3::cfgbin::FOOTER_MAGIC.to_le_bytes());
    if utf8 {
        footer[6] = 1; // buf[len - 0x0A]
    }
    buf.extend_from_slice(&footer);
    buf
}

fn make_synth_ykw3_rom(product_code: &str, code_raw: &[u8]) -> Vec<u8> {
    let p0 = 0x4000usize;
    let exefs_off = p0 + 0x1000;
    let romfs_off = exefs_off + 0x2000;
    let level3_off = romfs_off + 0x1000;
    let total = level3_off + 0x2000;
    let mut rom = vec![0u8; total];

    // NCSD header
    rom[0x100..0x104].copy_from_slice(b"NCSD");
    rom[0x120..0x124].copy_from_slice(&((p0 / 0x200) as u32).to_le_bytes());
    rom[0x124..0x128].copy_from_slice(&(((total - p0) / 0x200) as u32).to_le_bytes());

    // NCCH header
    rom[p0 + 0x100..p0 + 0x104].copy_from_slice(b"NCCH");
    let pc_bytes = product_code.as_bytes();
    rom[p0 + 0x150..p0 + 0x150 + pc_bytes.len()].copy_from_slice(pc_bytes);
    rom[p0 + 0x180..p0 + 0x184].copy_from_slice(&0x400u32.to_le_bytes()); // exheader size
    rom[p0 + 0x18F] = 0x04; // NoCrypto
    rom[p0 + 0x1A0..p0 + 0x1A4].copy_from_slice(&(((exefs_off - p0) / 0x200) as u32).to_le_bytes());
    rom[p0 + 0x1A4..p0 + 0x1A8].copy_from_slice(&0x10u32.to_le_bytes());
    rom[p0 + 0x1B0..p0 + 0x1B4].copy_from_slice(&(((romfs_off - p0) / 0x200) as u32).to_le_bytes());
    rom[p0 + 0x1B4..p0 + 0x1B8].copy_from_slice(&0x18u32.to_le_bytes());

    // ExHeader (uncompressed code, 1 page = 0x1000)
    let exh = p0 + 0x200;
    rom[exh..exh + 4].copy_from_slice(b"YKW3");
    rom[exh + 0x0D] = 0; // CompressExefsCode = false
    rom[exh + 0x10..exh + 0x14].copy_from_slice(&0x0010_0000u32.to_le_bytes());
    rom[exh + 0x14..exh + 0x18].copy_from_slice(&1u32.to_le_bytes());
    rom[exh + 0x18..exh + 0x1C].copy_from_slice(&0x1000u32.to_le_bytes());
    rom[exh + 0x20..exh + 0x24].copy_from_slice(&0x0010_1000u32.to_le_bytes());
    rom[exh + 0x30..exh + 0x34].copy_from_slice(&0x0010_1000u32.to_le_bytes());

    // ExeFS entry 0 = ".code" + SHA-256
    rom[exefs_off..exefs_off + 5].copy_from_slice(b".code");
    rom[exefs_off + 8..exefs_off + 12].copy_from_slice(&0u32.to_le_bytes());
    rom[exefs_off + 12..exefs_off + 16].copy_from_slice(&(code_raw.len() as u32).to_le_bytes());
    let sha = Sha256::digest(code_raw);
    rom[exefs_off + 0x200 - 32..exefs_off + 0x200].copy_from_slice(&sha);
    rom[exefs_off + 0x200..exefs_off + 0x200 + code_raw.len()].copy_from_slice(code_raw);

    // IVFC header
    rom[romfs_off..romfs_off + 4].copy_from_slice(b"IVFC");
    rom[romfs_off + 8..romfs_off + 12].copy_from_slice(&0x20u32.to_le_bytes()); // master hash size
    rom[romfs_off + 0x0C + 2 * 0x18 + 16..romfs_off + 0x0C + 2 * 0x18 + 20]
        .copy_from_slice(&12u32.to_le_bytes()); // block size = 4096

    // RomFS Level 3 header with 1 root file "hello.fa"
    let dents_off = 0x40u32;
    let fents_off = 0x80u32;
    let data_off = 0x100u32;
    rom[level3_off..level3_off + 4].copy_from_slice(&0x28u32.to_le_bytes());
    rom[level3_off + 0x0C..level3_off + 0x10].copy_from_slice(&dents_off.to_le_bytes());
    rom[level3_off + 0x10..level3_off + 0x14].copy_from_slice(&0x18u32.to_le_bytes());
    rom[level3_off + 0x1C..level3_off + 0x20].copy_from_slice(&fents_off.to_le_bytes());
    rom[level3_off + 0x20..level3_off + 0x24].copy_from_slice(&0x30u32.to_le_bytes());
    rom[level3_off + 0x24..level3_off + 0x28].copy_from_slice(&data_off.to_le_bytes());

    // Root dir entry
    let d0 = level3_off + dents_off as usize;
    rom[d0 + 4..d0 + 8].copy_from_slice(&0xFFFF_FFFFu32.to_le_bytes());
    rom[d0 + 8..d0 + 12].copy_from_slice(&0xFFFF_FFFFu32.to_le_bytes());
    rom[d0 + 12..d0 + 16].copy_from_slice(&0u32.to_le_bytes()); // first_file = 0

    // File entry "hello.fa"
    let f0 = level3_off + fents_off as usize;
    let fname: Vec<u16> = "hello.fa".encode_utf16().collect();
    let fdata = b"ROMFS_OK!";
    rom[f0 + 4..f0 + 8].copy_from_slice(&0xFFFF_FFFFu32.to_le_bytes());
    rom[f0 + 16..f0 + 24].copy_from_slice(&(fdata.len() as u64).to_le_bytes());
    rom[f0 + 28..f0 + 32].copy_from_slice(&((fname.len() * 2) as u32).to_le_bytes());
    for (i, ch) in fname.iter().enumerate() {
        rom[f0 + 0x20 + i * 2..f0 + 0x22 + i * 2].copy_from_slice(&ch.to_le_bytes());
    }
    rom[level3_off + data_off as usize..level3_off + data_off as usize + fdata.len()]
        .copy_from_slice(fdata);
    rom
}

#[test]
fn parity_lzss_romfs_rom_diff() {
    let td = TempDir::new("rom");
    let mut code = vec![0x11u8; 0x1000];
    let mut code2 = code.clone();
    code2[0x10] = 0x99;
    code[0] = 0x01;

    let rom_a = td.path().join("a.3ds");
    let rom_b = td.path().join("b.3ds");
    fs::write(&rom_a, make_synth_ykw3_rom("CTR-P-ALZP", &code)).unwrap();
    fs::write(&rom_b, make_synth_ykw3_rom("CTR-P-ALZF", &code2)).unwrap();

    assert_parity(
        "lzss",
        &run_py("lzss.py", &[rom_a.to_str().unwrap()]),
        &run_rs(&["lzss", rom_a.to_str().unwrap()]),
    );
    assert_parity(
        "romfs_list",
        &run_py("romfs_extract.py", &[rom_a.to_str().unwrap(), "--list"]),
        &run_rs(&["romfs", rom_a.to_str().unwrap(), "--list"]),
    );
    let out_dir = td.path().join("ext");
    assert_parity(
        "romfs_extract",
        &run_py(
            "romfs_extract.py",
            &[
                rom_a.to_str().unwrap(),
                "--out",
                out_dir.to_str().unwrap(),
                "--overwrite",
            ],
        ),
        &run_rs(&[
            "romfs",
            rom_a.to_str().unwrap(),
            "--out",
            out_dir.to_str().unwrap(),
            "--overwrite",
        ]),
    );
    assert_eq!(fs::read(out_dir.join("hello.fa")).unwrap(), b"ROMFS_OK!");

    assert_parity(
        "rom_diff_inspect",
        &run_py("rom_diff.py", &["inspect", rom_a.to_str().unwrap()]),
        &run_rs(&["rom-diff", "inspect", rom_a.to_str().unwrap()]),
    );
    let cmp_py = run_py(
        "rom_diff.py",
        &["compare", rom_a.to_str().unwrap(), rom_b.to_str().unwrap()],
    );
    let cmp_rs = run_rs(&[
        "rom-diff",
        "compare",
        rom_a.to_str().unwrap(),
        rom_b.to_str().unwrap(),
    ]);
    assert_eq!(cmp_rs.status.code(), Some(0));
    assert_eq!(cmp_py.status.code(), Some(0));
    assert!(norm(&cmp_rs.stdout).contains("code_diff=2 B (2 ranges)"));
}

#[test]
fn parity_cfgbin_arc0_xq_save_crank_yokai_validate() {
    let td = TempDir::new("core");
    let cfg = build_t2b(&[("SAMPLE_NODE", vec![(1, 42), (0, 0)])], b"hello\0", true);
    let cfg_path = td.path().join("sample.cfg.bin");
    fs::write(&cfg_path, &cfg).unwrap();
    assert_parity(
        "cfgbin",
        &run_py("cfgbin.py", &[cfg_path.to_str().unwrap(), "--dump", "5"]),
        &run_rs(&["cfgbin", cfg_path.to_str().unwrap(), "--dump", "5"]),
    );
    assert_parity(
        "cfgbin_tags",
        &run_py("cfgbin.py", &[cfg_path.to_str().unwrap(), "--tags"]),
        &run_rs(&["cfgbin", cfg_path.to_str().unwrap(), "--tags"]),
    );

    // ARC0 (YKW3 requires dirs_off < dir_hashes_off < entries_off)
    let dname = b"data/";
    let fname = b"a.bin";
    let mut names = Vec::new();
    names.extend_from_slice(dname);
    names.push(0);
    let f_off = names.len();
    names.extend_from_slice(fname);
    names.push(0);
    let mut dirs = Vec::new();
    dirs.extend_from_slice(&crc32fast::hash(dname).to_le_bytes());
    dirs.extend_from_slice(&0u16.to_le_bytes());
    dirs.extend_from_slice(&0u16.to_le_bytes());
    dirs.extend_from_slice(&0u16.to_le_bytes());
    dirs.extend_from_slice(&1u16.to_le_bytes());
    dirs.extend_from_slice(&0u32.to_le_bytes());
    dirs.extend_from_slice(&0u32.to_le_bytes());
    let dhashes = crc32fast::hash(dname).to_le_bytes().to_vec();
    let mut entries = Vec::new();
    entries.extend_from_slice(&crc32fast::hash(fname).to_le_bytes());
    entries.extend_from_slice(&(f_off as u32).to_le_bytes());
    entries.extend_from_slice(&0u32.to_le_bytes());
    entries.extend_from_slice(&(cfg.len() as u32).to_le_bytes());
    let ld = l5_raw(&dirs);
    let ldh = l5_raw(&dhashes);
    let le = l5_raw(&entries);
    let ln = l5_raw(&names);
    let d_off = 0x48usize;
    let dh_off = d_off + ld.len();
    let e_off = dh_off + ldh.len();
    let n_off = e_off + le.len();
    let data_off = n_off + ln.len();
    let mut arc = vec![0u8; 0x48];
    arc[0..4].copy_from_slice(b"ARC0");
    for (i, v) in [d_off, dh_off, e_off, n_off, data_off, 1, 1]
        .iter()
        .enumerate()
    {
        arc[4 + i * 4..8 + i * 4].copy_from_slice(&(*v as u32).to_le_bytes());
    }
    arc.extend_from_slice(&ld);
    arc.extend_from_slice(&ldh);
    arc.extend_from_slice(&le);
    arc.extend_from_slice(&ln);
    arc.extend_from_slice(&cfg);
    let arc_path = td.path().join("test.fa");
    fs::write(&arc_path, &arc).unwrap();
    assert_parity(
        "arc0_list",
        &run_py(
            "arc0_extract.py",
            &["--archive", arc_path.to_str().unwrap(), "--list"],
        ),
        &run_rs(&["arc0", "--archive", arc_path.to_str().unwrap(), "--list"]),
    );

    // XQ32
    let mut xq = vec![0u8; 32];
    let push = |b: &mut Vec<u8>, raw: &[u8]| -> u16 {
        while !b.len().is_multiple_of(4) {
            b.push(0);
        }
        let w = (b.len() / 4) as u16;
        b.extend_from_slice(&l5_raw(raw));
        w
    };
    let fo = push(&mut xq, &[0u8; 24]);
    let jo = push(&mut xq, &[]);
    let io = push(&mut xq, &[0u8; 12]);
    let ao = push(&mut xq, &[0u8; 8]);
    let so = push(&mut xq, b"main\0");
    xq[0..4].copy_from_slice(b"XQ32");
    for (i, v) in [1u16, fo, jo, 0, io, 1, ao, 1, 2, so].iter().enumerate() {
        xq[4 + i * 2..6 + i * 2].copy_from_slice(&v.to_le_bytes());
    }
    let xq_path = td.path().join("test.xq");
    fs::write(&xq_path, &xq).unwrap();
    assert_parity(
        "xq",
        &run_py("xq.py", &[xq_path.to_str().unwrap()]),
        &run_rs(&["xq", xq_path.to_str().unwrap()]),
    );

    // save inspect (head.yw + AES-128-CCM game1.yw)
    let mut head_plain = vec![0u8; 0x100];
    head_plain[0x10..0x14].copy_from_slice(&1u32.to_le_bytes());
    head_plain[0x20..0x24].copy_from_slice(b"Nate");
    head_plain[0x38..0x3E].copy_from_slice(b"Hailey");
    let head_enc = ykw3::yw_save::encrypt_head_yw(&head_plain, 0x1234);
    let key = ykw3::yw_save::derive_game_yw_key(&head_plain).unwrap();
    let nonce = [7u8; 12];
    let mut game_plain = Vec::new();
    game_plain.extend_from_slice(&0xFFFEu32.to_le_bytes());
    game_plain.extend_from_slice(&(0x02u32 | (4u32 << 8)).to_le_bytes());
    game_plain.extend_from_slice(&[1, 2, 3, 4]);
    game_plain.extend_from_slice(&0xFEFFu32.to_le_bytes());
    let inner_enc = ykw3::yw_save::encrypt_head_yw(&game_plain, 0x5678);
    let (mac, ct) = ykw3::yw_save::aes128_ccm_encrypt(&key, &nonce, &inner_enc);
    let mut game_buf = Vec::new();
    game_buf.extend_from_slice(&nonce);
    game_buf.extend_from_slice(&[0u8; 4]);
    game_buf.extend_from_slice(&mac);
    game_buf.extend_from_slice(&ct);
    let head_path = td.path().join("head.yw");
    let game_path = td.path().join("game1.yw");
    fs::write(&head_path, &head_enc).unwrap();
    fs::write(&game_path, &game_buf).unwrap();
    assert_parity(
        "save_inspect",
        &run_py(
            "yw_save.py",
            &[
                "inspect",
                head_path.to_str().unwrap(),
                game_path.to_str().unwrap(),
            ],
        ),
        &run_rs(&[
            "save",
            "inspect",
            head_path.to_str().unwrap(),
            game_path.to_str().unwrap(),
        ]),
    );

    // crank-predict predict + from-save
    let prize_cfg = build_t2b(
        &[
            ("CPSL_PRIZE_TABLE_INFO", vec![(1, 0x1001)]),
            ("CPSL_PRIZE_TABLE_INFO_DATA", vec![(1, 0xAAAA), (1, 60)]),
            ("CPSL_PRIZE_TABLE_INFO_DATA", vec![(1, 0xBBBB), (1, 40)]),
        ],
        b"",
        true,
    );
    let prize_path = td.path().join("prize.cfg.bin");
    fs::write(&prize_path, &prize_cfg).unwrap();
    assert_parity(
        "crank_predict",
        &run_py(
            "crank_predict.py",
            &[
                "predict",
                "--prize-cfg",
                prize_path.to_str().unwrap(),
                "--pool-id",
                "0x1001",
                "--seed",
                "42",
                "--steps",
                "5",
            ],
        ),
        &run_rs(&[
            "crank-predict",
            "predict",
            "--prize-cfg",
            prize_path.to_str().unwrap(),
            "--pool-id",
            "0x1001",
            "--seed",
            "42",
            "--steps",
            "5",
        ]),
    );
    assert_parity(
        "crank_from_save",
        &run_py(
            "crank_predict.py",
            &[
                "from-save",
                "--head",
                head_path.to_str().unwrap(),
                "--game",
                game_path.to_str().unwrap(),
            ],
        ),
        &run_rs(&[
            "crank-predict",
            "from-save",
            "--head",
            head_path.to_str().unwrap(),
            "--game",
            game_path.to_str().unwrap(),
        ]),
    );

    // yokai exp & stats
    assert_parity(
        "yokai_exp",
        &run_py("yokai.py", &["exp", "--level", "50", "--curve", "2"]),
        &run_rs(&["yokai", "exp", "--level", "50", "--curve", "2"]),
    );
    assert_parity(
        "yokai_stats",
        &run_py(
            "yokai.py",
            &[
                "stats", "--base1", "20", "--base99", "250", "--level", "45", "--iv1", "10",
                "--iv2", "5", "--flat", "3",
            ],
        ),
        &run_rs(&[
            "yokai", "stats", "--base1", "20", "--base99", "250", "--level", "45", "--iv1", "10",
            "--iv2", "5", "--flat", "3",
        ]),
    );

    // validate
    let spec_path = td.path().join("tables.json");
    let spec = format!(
        r#"{{"tables":[{{"file":"sample.cfg.bin","phase":1,"archive":"yw_a.fa","archive_path":"sample.cfg.bin","size":{},"nodes":1,"string_table_offset":{},"string_table_size":6,"node_walk_gap_bytes":0,"encoding":"utf-8","tags":{{"SAMPLE_NODE":{{"count":1,"fields":2,"stride":16,"section_size":16,"exact_product":true}}}}}}]}}"#,
        cfg.len(),
        u32::from_le_bytes(cfg[4..8].try_into().unwrap())
    );
    fs::write(&spec_path, spec).unwrap();
    assert_parity(
        "validate",
        &run_py(
            "validate.py",
            &[
                "--dir",
                td.path().to_str().unwrap(),
                "--spec",
                spec_path.to_str().unwrap(),
            ],
        ),
        &run_rs(&[
            "validate",
            "--dir",
            td.path().to_str().unwrap(),
            "--spec",
            spec_path.to_str().unwrap(),
        ]),
    );
}
