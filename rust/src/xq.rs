//! Level-5 `XQ32` script and `XPCK` archive inspector for Yo-kai Watch 3.
//!
//! Mirrors `tools/xq.py`.

use std::path::Path;

use crate::cfgbin::decode_cp932;
use crate::l5cc::{decompress_l5, inspect_l5_header};

pub const XQ32_MAGIC: &[u8; 4] = b"XQ32";
pub const XQ32_HEADER_SIZE: usize = 0x20;
pub const XPCK_MAGIC: &[u8; 4] = b"XPCK";
pub const XPCK_HEADER_SIZE: usize = 0x14;
pub const XPCK_INFO_STRIDE: usize = 12;

fn u16_le(buf: &[u8], off: usize) -> u16 {
    u16::from_le_bytes(buf[off..off + 2].try_into().unwrap())
}

fn decomp_sec(buf: &[u8], off: usize, label: &str) -> Result<(u32, Vec<u8>), String> {
    if off + 4 > buf.len() {
        return Err(format!(
            "XQ32 {label} offset 0x{off:X} out of bounds (size 0x{:X})",
            buf.len()
        ));
    }
    let (m, _) = inspect_l5_header(&buf[off..])?;
    let dec = decompress_l5(&buf[off..])?;
    Ok((m, dec))
}

pub fn run_cli(path: &Path) -> i32 {
    let buf = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let name = path.file_name().and_then(|s| s.to_str()).unwrap_or("");
    if buf.len() >= XQ32_HEADER_SIZE && &buf[0..4] == XQ32_MAGIC {
        let fc = u16_le(&buf, 4) as usize;
        let fo = u16_le(&buf, 6) as usize * 4;
        let jo = u16_le(&buf, 8) as usize * 4;
        let jc = u16_le(&buf, 10) as usize;
        let io = u16_le(&buf, 12) as usize * 4;
        let ic = u16_le(&buf, 14) as usize;
        let ao = u16_le(&buf, 16) as usize * 4;
        let ac = u16_le(&buf, 18) as usize;
        let gc = u16_le(&buf, 20) as usize;
        let so = u16_le(&buf, 22) as usize * 4;
        let (mf, bf) = match decomp_sec(&buf, fo, "func") {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let (mj, bj) = match decomp_sec(&buf, jo, "jump") {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let (mi, bi) = match decomp_sec(&buf, io, "instr") {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let (ma, ba) = match decomp_sec(&buf, ao, "arg") {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let (ms, bs) = match decomp_sec(&buf, so, "str") {
            Ok(v) => v,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        if bf.len() != fc * 24 || bj.len() != jc * 12 || bi.len() != ic * 12 || ba.len() != ac * 8 {
            eprintln!("error: XQ32 section size mismatch");
            return 1;
        }
        let str_cnt = bs.split(|&b| b == 0).filter(|p| !p.is_empty()).count();
        println!("XQ32 {name}: func={fc}, jump={jc}, instr={ic}, arg={ac}, global={gc}, strings={str_cnt}");
        println!("  func : {} B (L5CC m={mf})", bf.len());
        println!("  jump : {} B (L5CC m={mj})", bj.len());
        println!("  instr: {} B (L5CC m={mi})", bi.len());
        println!("  arg  : {} B (L5CC m={ma})", ba.len());
        println!("  str  : {} B (L5CC m={ms})", bs.len());
        return 0;
    }

    if buf.len() >= XPCK_HEADER_SIZE && &buf[0..4] == XPCK_MAGIC {
        let fc_raw = u16_le(&buf, 4);
        let file_count = (fc_raw & 0xFFF) as usize;
        let shift = (fc_raw >> 12) & 0xF;
        let info_off = u16_le(&buf, 6) as usize * 4;
        let name_off = u16_le(&buf, 8) as usize * 4;
        let data_off = u16_le(&buf, 10) as usize * 4;
        let info_sz = u16_le(&buf, 12) as usize * 4;
        let name_sz = u16_le(&buf, 14) as usize * 4;
        let data_sz = u32::from_le_bytes(buf[16..20].try_into().unwrap()) as usize * 4;
        if info_sz != file_count * XPCK_INFO_STRIDE {
            eprintln!("error: XPCK info_size mismatch");
            return 1;
        }
        if name_off + name_sz > buf.len() || data_off + data_sz > buf.len() {
            eprintln!("error: XPCK section extends past buffer end");
            return 1;
        }
        let names_blob = match decompress_l5(&buf[name_off..name_off + name_sz]) {
            Ok(b) => b,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        println!("XPCK {name}: files={file_count}, shift={shift}, info={info_sz} B, data_off=0x{data_off:X}, data={data_sz} B");
        for i in 0..file_count {
            let r = info_off + i * XPCK_INFO_STRIDE;
            let crc = u32::from_le_bytes(buf[r..r + 4].try_into().unwrap());
            let rel_name = u16_le(&buf, r + 4) as usize;
            let f_off_lo = u16_le(&buf, r + 6) as usize;
            let f_sz_lo = u16_le(&buf, r + 8) as usize;
            let f_off_hi = buf[r + 10] as usize;
            let f_sz_hi = buf[r + 11] as usize;
            let end = names_blob[rel_name..]
                .iter()
                .position(|&b| b == 0)
                .map_or(names_blob.len(), |d| rel_name + d);
            let fname = decode_cp932(&names_blob[rel_name..end]);
            let abs_off = data_off + ((f_off_lo | (f_off_hi << 16)) << 2);
            let f_sz = f_sz_lo | (f_sz_hi << 16);
            println!("  0x{crc:08X} {fname} @0x{abs_off:X} ({f_sz} B)");
        }
        return 0;
    }

    eprintln!("error: Unknown magic");
    1
}
