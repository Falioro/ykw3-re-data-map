//! CfgBin format sniffer and Level-5 T2b parser for Yo-kai Watch 3.
//!
//! Mirrors `tools/cfgbin.py` (encoding flag at `buf[-0x0A]`).

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::path::Path;

use encoding_rs::SHIFT_JIS;

pub const HEADER_SIZE: usize = 0x10;
pub const FULL_HEADER_SIZE: usize = 0x1C;
pub const DESCRIPTOR_AT: usize = 4;
pub const FOOTER_MAGIC: u32 = 0x6232_7401;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Header {
    pub nodes: u32,
    pub string_table_offset: usize,
    pub string_table_size: usize,
    pub string_count: u32,
}

#[derive(Debug, Clone, PartialEq)]
pub enum CfgValue {
    Str(String),
    StrOff(i32),
    Int(i32),
    Float(f32),
}

impl CfgValue {
    pub fn as_i64(&self) -> i64 {
        match self {
            CfgValue::Int(v) => *v as i64,
            CfgValue::StrOff(v) => *v as i64,
            CfgValue::Float(v) => *v as i64,
            CfgValue::Str(_) => 0,
        }
    }
    pub fn as_u32(&self) -> u32 {
        self.as_i64() as u32
    }
    pub fn as_f64(&self) -> f64 {
        match self {
            CfgValue::Float(v) => *v as f64,
            CfgValue::Int(v) => *v as f64,
            CfgValue::StrOff(v) => *v as f64,
            CfgValue::Str(_) => 0.0,
        }
    }
    pub fn as_str(&self) -> &str {
        match self {
            CfgValue::Str(s) => s.as_str(),
            _ => "",
        }
    }
    pub fn is_numeric(&self) -> bool {
        !matches!(self, CfgValue::Str(_))
    }
}

pub fn decode_cp932(bytes: &[u8]) -> String {
    SHIFT_JIS.decode(bytes).0.into_owned()
}

pub fn u32_le(buf: &[u8], offset: usize) -> Result<u32, String> {
    if offset + 4 > buf.len() {
        return Err(format!(
            "u32 read at 0x{offset:X} out of bounds for buffer of size 0x{:X}",
            buf.len()
        ));
    }
    Ok(u32::from_le_bytes(
        buf[offset..offset + 4].try_into().unwrap(),
    ))
}

pub fn i32_le(buf: &[u8], offset: usize) -> Result<i32, String> {
    u32_le(buf, offset).map(|v| v as i32)
}

pub fn f32_le(buf: &[u8], offset: usize) -> Result<f32, String> {
    u32_le(buf, offset).map(f32::from_bits)
}

pub fn has_footer(buf: &[u8]) -> bool {
    if buf.len() < 0x20 {
        return false;
    }
    u32_le(buf, buf.len() - 0x10).ok() == Some(FOOTER_MAGIC)
}

/// YKW3 T2b encoding flag sits at `buf[-0x0A]`: `1` = UTF-8, `0` = CP932.
pub fn footer_encoding(buf: &[u8]) -> &'static str {
    if !has_footer(buf) {
        return "cp932";
    }
    if buf[buf.len() - 0x0A] == 1 {
        "utf-8"
    } else {
        "cp932"
    }
}

pub fn sniff_format(buf: &[u8]) -> &'static str {
    if buf.len() < 4 {
        return "unknown";
    }
    if &buf[0..4] == b"RDBN" {
        return "rdbn";
    }
    if has_footer(buf) {
        if buf.len() >= HEADER_SIZE {
            let nodes = u32::from_le_bytes(buf[0..4].try_into().unwrap()) as usize;
            let str_off = u32::from_le_bytes(buf[4..8].try_into().unwrap()) as usize;
            let str_sz = u32::from_le_bytes(buf[8..12].try_into().unwrap()) as usize;
            if 0x10 <= str_off
                && str_off <= buf.len()
                && str_off + str_sz <= buf.len()
                && (nodes == 0 || 0x10 + nodes * 8 <= str_off)
            {
                return "t2b-32";
            }
        }
        return "t2b-64";
    }
    let w = u32::from_le_bytes(buf[0..4].try_into().unwrap());
    let method = w & 7;
    let dec_sz = (w >> 3) as usize;
    if (1..=4).contains(&method) && dec_sz >= buf.len() && dec_sz < 64 * 1024 * 1024 {
        return "compressed";
    }
    "unknown"
}

pub fn parse_header(buf: &[u8]) -> Result<Header, String> {
    if buf.len() < HEADER_SIZE {
        return Err(format!(
            "truncated T2b header: 0x{:X} bytes (need >= 0x{HEADER_SIZE:X})",
            buf.len()
        ));
    }
    let nodes = u32_le(buf, 0)?;
    let str_off = u32_le(buf, 4)? as usize;
    let str_sz = u32_le(buf, 8)? as usize;
    let str_cnt = u32_le(buf, 12)?;
    if str_off < HEADER_SIZE || str_off > buf.len() {
        return Err(format!(
            "string_table_offset 0x{str_off:X} out of bounds (size 0x{:X})",
            buf.len()
        ));
    }
    if str_off + str_sz > buf.len() {
        return Err(format!(
            "string table 0x{str_off:X}+0x{str_sz:X} exceeds buffer (0x{:X})",
            buf.len()
        ));
    }
    Ok(Header {
        nodes,
        string_table_offset: str_off,
        string_table_size: str_sz,
        string_count: str_cnt,
    })
}

pub fn node_size(fields: usize) -> usize {
    let type_bytes = (1 + fields.div_ceil(4)).div_ceil(4) * 4;
    DESCRIPTOR_AT + type_bytes + 4 * fields
}

pub fn node_field_types(buf: &[u8], offset: usize, fields: usize) -> Vec<u8> {
    (0..fields)
        .map(|idx| {
            let bv = buf[offset + 5 + (idx / 4)];
            let sh = (idx % 4) * 2;
            (bv >> sh) & 0x3
        })
        .collect()
}

pub fn node_values_offset(offset: usize, fields: usize) -> usize {
    let type_bytes = (1 + fields.div_ceil(4)).div_ceil(4) * 4;
    offset + DESCRIPTOR_AT + type_bytes
}

pub fn walk_nodes(buf: &[u8]) -> Result<Vec<(usize, u32, usize)>, String> {
    let (nodes, _) = walk_nodes_with_end(buf, 0x10)?;
    Ok(nodes)
}

pub type WalkNodesResult = (Vec<(usize, u32, usize)>, usize);

pub fn walk_nodes_with_end(buf: &[u8], start: usize) -> Result<WalkNodesResult, String> {
    let hdr = parse_header(buf)?;
    let mut offset = start;
    let limit = hdr.string_table_offset;
    let total = hdr.nodes as usize;
    let mut out = Vec::with_capacity(total.min(buf.len() / 8));
    for i in 0..total {
        if offset + DESCRIPTOR_AT + 4 > limit {
            return Err(format!(
                "node {}/{total} at 0x{offset:X} exceeds data zone (0x{limit:X})",
                i + 1
            ));
        }
        let tag = u32_le(buf, offset)?;
        let fields = buf[offset + 4] as usize;
        let sz = node_size(fields);
        if offset + sz > limit {
            return Err(format!(
                "node at 0x{offset:X} ({fields} fields, {sz} B) overflows 0x{limit:X}"
            ));
        }
        out.push((offset, tag, fields));
        offset += sz;
    }
    Ok((out, offset))
}

pub fn read_string_table(buf: &[u8]) -> Result<HashMap<i32, String>, String> {
    let hdr = parse_header(buf)?;
    let enc = footer_encoding(buf);
    let start = hdr.string_table_offset;
    let end = buf.len().min(start + hdr.string_table_size);
    let table = &buf[start..end];
    let mut out = HashMap::new();
    let mut pos = 0usize;
    while pos < table.len() {
        let Some(rel) = table[pos..].iter().position(|&b| b == 0) else {
            break;
        };
        let nul = pos + rel;
        let s = if enc == "utf-8" {
            String::from_utf8_lossy(&table[pos..nul]).into_owned()
        } else {
            decode_cp932(&table[pos..nul])
        };
        out.insert(pos as i32, s);
        pos = nul + 1;
    }
    Ok(out)
}

pub fn read_key_table(buf: &[u8]) -> Result<HashMap<u32, String>, String> {
    let hdr = parse_header(buf)?;
    let key_off = (hdr.string_table_offset + hdr.string_table_size + 0xF) & !0xF;
    if key_off + 0x10 > buf.len() {
        return Ok(HashMap::new());
    }
    let key_len = u32_le(buf, key_off)? as usize;
    let key_count = u32_le(buf, key_off + 4)? as usize;
    let str_off = u32_le(buf, key_off + 8)? as usize;
    let str_len = u32_le(buf, key_off + 12)? as usize;
    if key_off + key_len > buf.len() {
        return Ok(HashMap::new());
    }
    let str_base = key_off + str_off;
    let mut out = HashMap::new();
    for i in 0..key_count {
        let rec_off = key_off + 0x10 + i * 8;
        if rec_off + 8 > str_base {
            break;
        }
        let crc = u32_le(buf, rec_off)?;
        let rel = u32_le(buf, rec_off + 4)? as usize;
        let spos = str_base + rel;
        let limit = buf.len().min(str_base + str_len);
        if spos >= limit {
            continue;
        }
        if let Some(d) = buf[spos..limit].iter().position(|&b| b == 0) {
            let raw_name = &buf[spos..spos + d];
            if crc32fast::hash(raw_name) == crc {
                out.insert(crc, String::from_utf8_lossy(raw_name).into_owned());
            }
        }
    }
    Ok(out)
}

pub fn node_values(
    buf: &[u8],
    offset: usize,
    fields: usize,
    strings: Option<&HashMap<i32, String>>,
) -> Result<Vec<CfgValue>, String> {
    let types = node_field_types(buf, offset, fields);
    let voff = node_values_offset(offset, fields);
    let mut out = Vec::with_capacity(fields);
    for (idx, ftype) in types.into_iter().enumerate() {
        let pos = voff + 4 * idx;
        match ftype {
            0 => {
                let so = i32_le(buf, pos)?;
                if so == -1 {
                    out.push(CfgValue::Str(String::new()));
                } else if let Some(map) = strings {
                    out.push(CfgValue::Str(
                        map.get(&so).cloned().unwrap_or_else(|| format!("str@{so}")),
                    ));
                } else {
                    out.push(CfgValue::StrOff(so));
                }
            }
            2 => out.push(CfgValue::Float(f32_le(buf, pos)?)),
            _ => out.push(CfgValue::Int(i32_le(buf, pos)?)),
        }
    }
    Ok(out)
}

pub fn format_py_repr_values(vals: &[CfgValue]) -> String {
    let parts: Vec<String> = vals
        .iter()
        .map(|v| match v {
            CfgValue::Str(s) => format!("'{}'", s.replace('\\', "\\\\").replace('\'', "\\'")),
            CfgValue::StrOff(n) | CfgValue::Int(n) => n.to_string(),
            CfgValue::Float(f) => {
                if *f == f.trunc() {
                    format!("{f:.1}")
                } else {
                    format!("{f}")
                }
            }
        })
        .collect();
    format!("[{}]", parts.join(", "))
}

pub fn run_cli(path: &Path, tags: bool, dump: usize) -> i32 {
    let buf = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let fmt = sniff_format(&buf);
    let py_bool = |b: bool| if b { "True" } else { "False" };
    if fmt != "t2b-32" {
        println!(
            "{}: fmt={fmt}, size={} B, nodes=0, str_off=0x0, gap=0 B, enc=unknown, t2b={}",
            path.display(),
            buf.len(),
            py_bool(has_footer(&buf))
        );
        return 0;
    }
    let hdr = match parse_header(&buf) {
        Ok(h) => h,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let keys = read_key_table(&buf).unwrap_or_default();
    let (nodes, walk_end) = match walk_nodes_with_end(&buf, 0x10) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let gap = hdr.string_table_offset as isize - walk_end as isize;
    println!(
        "{}: fmt={fmt}, size={} B, nodes={}, str_off=0x{:x}, gap={gap} B, enc={}, t2b={}",
        path.display(),
        buf.len(),
        hdr.nodes,
        hdr.string_table_offset,
        footer_encoding(&buf),
        py_bool(has_footer(&buf))
    );
    if tags || dump == 0 {
        type TagStats = (usize, BTreeSet<usize>, Vec<usize>, Vec<usize>);
        let mut grouped: BTreeMap<String, TagStats> = BTreeMap::new();
        for &(off, crc, fields) in &nodes {
            let tname = keys
                .get(&crc)
                .cloned()
                .unwrap_or_else(|| format!("0x{crc:08X}"));
            let e = grouped.entry(tname).or_default();
            e.0 += 1;
            e.1.insert(fields);
            e.2.push(node_size(fields));
            e.3.push(off);
        }
        let mut sorted: Vec<_> = grouped.into_iter().collect();
        sorted.sort_by(|a, b| b.1 .0.cmp(&a.1 .0).then_with(|| a.0.cmp(&b.0)));
        for (tname, (cnt, fset, sizes, offs)) in sorted.into_iter().take(25) {
            let section_size: usize = sizes.iter().sum();
            let (fval, stride, contig, exact) = if fset.len() == 1 {
                let f = *fset.iter().next().unwrap();
                let st = sizes[0];
                let c = offs.windows(2).all(|w| w[1] - w[0] == st);
                (f as isize, st as isize, c, cnt * st == section_size)
            } else {
                (-1, -1, false, false)
            };
            println!(
                "  {tname}: count={cnt} fields={fval} stride={stride} sec={section_size} exact={} contig={}",
                py_bool(exact),
                py_bool(contig)
            );
        }
    }
    if dump > 0 {
        let strings = read_string_table(&buf).unwrap_or_default();
        for (idx, &(off, crc, nf)) in nodes.iter().take(dump).enumerate() {
            let tag = keys
                .get(&crc)
                .cloned()
                .unwrap_or_else(|| format!("0x{crc:08X}"));
            let vals = node_values(&buf, off, nf, Some(&strings)).unwrap_or_default();
            println!(
                "  [{idx:4}] @0x{off:04X} {tag} {}",
                format_py_repr_values(&vals)
            );
        }
    }
    0
}
