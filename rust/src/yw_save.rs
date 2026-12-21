//! Save cipher (`YWCipher` + pure-Rust FIPS 197 AES-128-CCM) for Yo-kai Watch 3.
//!
//! Mirrors `tools/yw_save.py`.

use std::path::Path;

pub const ODD_PRIMES: [u32; 256] = [
    3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
    101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193,
    197, 199, 211, 223, 227, 229, 233, 239, 241, 251, 257, 263, 269, 271, 277, 281, 283, 293, 307,
    311, 313, 317, 331, 337, 347, 349, 353, 359, 367, 373, 379, 383, 389, 397, 401, 409, 419, 421,
    431, 433, 439, 443, 449, 457, 461, 463, 467, 479, 487, 491, 499, 503, 509, 521, 523, 541, 547,
    557, 563, 569, 571, 577, 587, 593, 599, 601, 607, 613, 617, 619, 631, 641, 643, 647, 653, 659,
    661, 673, 677, 683, 691, 701, 709, 719, 727, 733, 739, 743, 751, 757, 761, 769, 773, 787, 797,
    809, 811, 821, 823, 827, 829, 839, 853, 857, 859, 863, 877, 881, 883, 887, 907, 911, 919, 929,
    937, 941, 947, 953, 967, 971, 977, 983, 991, 997, 1009, 1013, 1019, 1021, 1031, 1033, 1039,
    1049, 1051, 1061, 1063, 1069, 1087, 1091, 1093, 1097, 1103, 1109, 1117, 1123, 1129, 1151, 1153,
    1163, 1171, 1181, 1187, 1193, 1201, 1213, 1217, 1223, 1229, 1231, 1237, 1249, 1259, 1277, 1279,
    1283, 1289, 1291, 1297, 1301, 1303, 1307, 1319, 1321, 1327, 1361, 1367, 1373, 1381, 1399, 1409,
    1423, 1427, 1429, 1433, 1439, 1447, 1451, 1453, 1459, 1471, 1481, 1483, 1487, 1489, 1493, 1499,
    1511, 1523, 1531, 1543, 1549, 1553, 1559, 1567, 1571, 1579, 1583, 1597, 1601, 1607, 1609, 1613,
    1619, 1621,
];

const SBOX: [u8; 256] = [
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
];

const RCON: [u8; 10] = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36];

pub fn parse_u32_auto(s: &str) -> Result<u32, String> {
    let t = s.trim();
    if let Some(h) = t.strip_prefix("0x").or_else(|| t.strip_prefix("0X")) {
        u32::from_str_radix(h, 16)
    } else if let Some(o) = t.strip_prefix("0o").or_else(|| t.strip_prefix("0O")) {
        u32::from_str_radix(o, 8)
    } else if let Some(b) = t.strip_prefix("0b").or_else(|| t.strip_prefix("0B")) {
        u32::from_str_radix(b, 2)
    } else {
        t.parse::<u32>()
    }
    .map_err(|e| format!("invalid integer '{s}': {e}"))
}

#[derive(Debug, Clone)]
pub struct YWCipher {
    table: [u8; 256],
}

impl YWCipher {
    pub fn new(seed: u32) -> Self {
        Self::with_rounds(seed, 0x1000)
    }
    pub fn with_rounds(seed: u32, rounds: usize) -> Self {
        let mut st = [0x6C07_8966u32, 0xDD52_54A5, 0xB952_3B81, 0x03DF_95B3];
        if seed != 0 {
            let mut s = seed;
            for (i, slot) in st.iter_mut().enumerate().take(3) {
                s ^= s >> 30;
                s = s.wrapping_mul(0x6C07_8965);
                s = s.wrapping_add(1 + i as u32);
                *slot = s;
            }
        }
        let mut tbl = [0u8; 256];
        for (i, slot) in tbl.iter_mut().enumerate() {
            *slot = i as u8;
        }
        for _ in 0..rounds {
            let mut x = st[0];
            let mut y = st[3];
            st[0] = st[1];
            st[1] = st[2];
            st[2] = st[3];
            x ^= x << 11;
            x ^= x >> 8;
            y ^= y >> 19;
            st[3] = x ^ y;
            let r = st[3] % 0x10000;
            let a = (r & 0xFF) as usize;
            let b = ((r >> 8) & 0xFF) as usize;
            if a != b {
                let ia = tbl[a] as usize;
                let ib = tbl[b] as usize;
                tbl.swap(ia, ib);
            }
        }
        Self { table: tbl }
    }
    pub fn apply(&self, data: &[u8]) -> Vec<u8> {
        let mut out = Vec::with_capacity(data.len());
        let mut step = 0usize;
        for (i, &byte) in data.iter().enumerate() {
            if (i & 0xFF) == 0 {
                step = ODD_PRIMES[self.table[(i >> 8) & 0xFF] as usize] as usize;
            }
            out.push(byte ^ self.table[(step.wrapping_mul((i & 0xFF) + 1)) & 0xFF]);
        }
        out
    }
}

pub fn decrypt_head_yw(buf: &[u8]) -> Result<Vec<u8>, String> {
    if buf.len() < 12 {
        return Err("head.yw buffer too short (< 12 bytes)".to_string());
    }
    let body = &buf[..buf.len() - 8];
    let crc_exp = u32::from_le_bytes(buf[buf.len() - 8..buf.len() - 4].try_into().unwrap());
    let seed = u32::from_le_bytes(buf[buf.len() - 4..].try_into().unwrap());
    let crc_got = crc32fast::hash(body);
    if crc_got != crc_exp {
        return Err(format!(
            "head.yw CRC-32 mismatch: 0x{crc_got:08X} != 0x{crc_exp:08X}"
        ));
    }
    Ok(YWCipher::new(seed).apply(body))
}

pub fn encrypt_head_yw(plain: &[u8], seed: u32) -> Vec<u8> {
    let mut body = YWCipher::new(seed).apply(plain);
    let crc = crc32fast::hash(&body);
    body.extend_from_slice(&crc.to_le_bytes());
    body.extend_from_slice(&seed.to_le_bytes());
    body
}

#[inline]
fn xtime(a: u8) -> u8 {
    if (a & 0x80) != 0 {
        (a << 1) ^ 0x1B
    } else {
        a << 1
    }
}

pub fn aes128_expand_key(key: &[u8; 16]) -> [[u8; 16]; 11] {
    let mut w = [[0u8; 4]; 44];
    for i in 0..4 {
        w[i].copy_from_slice(&key[i * 4..i * 4 + 4]);
    }
    for i in 4..44 {
        let mut temp = w[i - 1];
        if i % 4 == 0 {
            temp = [
                SBOX[temp[1] as usize],
                SBOX[temp[2] as usize],
                SBOX[temp[3] as usize],
                SBOX[temp[0] as usize],
            ];
            temp[0] ^= RCON[(i / 4) - 1];
        }
        for j in 0..4 {
            w[i][j] = w[i - 4][j] ^ temp[j];
        }
    }
    let mut rks = [[0u8; 16]; 11];
    for r in 0..11 {
        for c in 0..4 {
            rks[r][c * 4..c * 4 + 4].copy_from_slice(&w[r * 4 + c]);
        }
    }
    rks
}

pub fn aes128_encrypt_block(block: &[u8; 16], rks: &[[u8; 16]; 11]) -> [u8; 16] {
    let mut s = [0u8; 16];
    for i in 0..16 {
        s[i] = block[i] ^ rks[0][i];
    }
    for (r, rk) in rks.iter().enumerate().skip(1) {
        for b in &mut s {
            *b = SBOX[*b as usize];
        }
        s = [
            s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3], s[8], s[13], s[2], s[7], s[12],
            s[1], s[6], s[11],
        ];
        if r < 10 {
            let mut out = [0u8; 16];
            for c in 0..4 {
                let (a0, a1, a2, a3) = (s[c * 4], s[c * 4 + 1], s[c * 4 + 2], s[c * 4 + 3]);
                let t = a0 ^ a1 ^ a2 ^ a3;
                out[c * 4] = a0 ^ t ^ xtime(a0 ^ a1);
                out[c * 4 + 1] = a1 ^ t ^ xtime(a1 ^ a2);
                out[c * 4 + 2] = a2 ^ t ^ xtime(a2 ^ a3);
                out[c * 4 + 3] = a3 ^ t ^ xtime(a3 ^ a0);
            }
            s = out;
        }
        for i in 0..16 {
            s[i] ^= rk[i];
        }
    }
    s
}

pub fn aes128_ccm_encrypt(
    key: &[u8; 16],
    nonce: &[u8; 12],
    plaintext: &[u8],
) -> ([u8; 16], Vec<u8>) {
    let rks = aes128_expand_key(key);
    let l: u8 = 3;
    let m: u8 = 16;
    let flags = (((m - 2) / 2) << 3) | (l - 1);
    let len_be = (plaintext.len() as u32).to_be_bytes();
    let mut b0 = [0u8; 16];
    b0[0] = flags;
    b0[1..13].copy_from_slice(nonce);
    b0[13..16].copy_from_slice(&len_be[1..4]);
    let mut x = aes128_encrypt_block(&b0, &rks);
    for chunk in plaintext.chunks(16) {
        let mut blk = [0u8; 16];
        blk[..chunk.len()].copy_from_slice(chunk);
        for i in 0..16 {
            blk[i] ^= x[i];
        }
        x = aes128_encrypt_block(&blk, &rks);
    }
    let mut a0 = [0u8; 16];
    a0[0] = l - 1;
    a0[1..13].copy_from_slice(nonce);
    let s0 = aes128_encrypt_block(&a0, &rks);
    let mut mac = [0u8; 16];
    for i in 0..16 {
        mac[i] = x[i] ^ s0[i];
    }
    let mut ct = Vec::with_capacity(plaintext.len());
    for (idx, chunk) in plaintext.chunks(16).enumerate() {
        let mut ai = [0u8; 16];
        ai[0] = l - 1;
        ai[1..13].copy_from_slice(nonce);
        let ctr = ((idx + 1) as u32).to_be_bytes();
        ai[13..16].copy_from_slice(&ctr[1..4]);
        let si = aes128_encrypt_block(&ai, &rks);
        for (j, &b) in chunk.iter().enumerate() {
            ct.push(b ^ si[j]);
        }
    }
    (mac, ct)
}

pub fn aes128_ccm_decrypt(
    key: &[u8; 16],
    nonce: &[u8; 12],
    mac: &[u8; 16],
    ciphertext: &[u8],
) -> Result<Vec<u8>, String> {
    let rks = aes128_expand_key(key);
    let l: u8 = 3;
    let m: u8 = 16;
    let mut a0 = [0u8; 16];
    a0[0] = l - 1;
    a0[1..13].copy_from_slice(nonce);
    let s0 = aes128_encrypt_block(&a0, &rks);
    let mut t_exp = [0u8; 16];
    for i in 0..16 {
        t_exp[i] = mac[i] ^ s0[i];
    }
    let mut pt = Vec::with_capacity(ciphertext.len());
    for (idx, chunk) in ciphertext.chunks(16).enumerate() {
        let mut ai = [0u8; 16];
        ai[0] = l - 1;
        ai[1..13].copy_from_slice(nonce);
        let ctr = ((idx + 1) as u32).to_be_bytes();
        ai[13..16].copy_from_slice(&ctr[1..4]);
        let si = aes128_encrypt_block(&ai, &rks);
        for (j, &b) in chunk.iter().enumerate() {
            pt.push(b ^ si[j]);
        }
    }
    let flags = (((m - 2) / 2) << 3) | (l - 1);
    let len_be = (pt.len() as u32).to_be_bytes();
    let mut b0 = [0u8; 16];
    b0[0] = flags;
    b0[1..13].copy_from_slice(nonce);
    b0[13..16].copy_from_slice(&len_be[1..4]);
    let mut x = aes128_encrypt_block(&b0, &rks);
    for chunk in pt.chunks(16) {
        let mut blk = [0u8; 16];
        blk[..chunk.len()].copy_from_slice(chunk);
        for i in 0..16 {
            blk[i] ^= x[i];
        }
        x = aes128_encrypt_block(&blk, &rks);
    }
    if x != t_exp {
        return Err("AES-128-CCM MAC verification failed".to_string());
    }
    Ok(pt)
}

pub fn derive_game_yw_key(head_plain: &[u8]) -> Result<[u8; 16], String> {
    if head_plain.len() < 0x78 {
        return Err("decrypted head.yw too short".to_string());
    }
    let w0 = u32::from_le_bytes(head_plain[0x0C..0x10].try_into().unwrap());
    let slot_idx = u32::from_le_bytes(head_plain[0x10..0x14].try_into().unwrap());
    let slot = if slot_idx != 0 { slot_idx - 1 } else { 0 } as usize;
    let slot_base = 0x20 + slot * 0xA8;
    if slot_base + 0x58 > head_plain.len() {
        return Err("head.yw slot out of bounds".to_string());
    }
    let w2 = u32::from_le_bytes(
        head_plain[slot_base + 0x38..slot_base + 0x3C]
            .try_into()
            .unwrap(),
    );
    let mut warmup_sum = 0u32;
    for i in 0..6 {
        let o = slot_base + 0x40 + i * 4;
        warmup_sum =
            warmup_sum.wrapping_add(u32::from_le_bytes(head_plain[o..o + 4].try_into().unwrap()));
    }
    let warmup = (warmup_sum & 0xFF) as usize;
    let seed = w0 ^ w2;
    let mut st = [0x6C07_8966u32, 0xDD52_54A5, 0xB952_3B81, 0x03DF_95B3];
    if seed != 0 {
        let mut x = seed;
        for (i, slot) in st.iter_mut().enumerate().take(3) {
            x = (x ^ (x >> 30))
                .wrapping_mul(0x6C07_8965)
                .wrapping_add(i as u32 + 1);
            *slot = x;
        }
    }
    let mut step = || -> u32 {
        let mut t = st[0] ^ (st[0] << 11);
        t ^= t >> 8;
        let w = st[3] ^ (st[3] >> 19) ^ t;
        st = [st[1], st[2], st[3], w];
        w
    };
    for _ in 0..warmup {
        let _ = step();
    }
    let mut key = [0u8; 16];
    for slot in &mut key {
        *slot = (step() % 256) as u8;
    }
    Ok(key)
}

pub fn decrypt_game_yw(game_buf: &[u8], head_plain: &[u8]) -> Result<Vec<u8>, String> {
    if game_buf.len() < 0x2C {
        return Err("game.yw buffer too short".to_string());
    }
    let key = derive_game_yw_key(head_plain)?;
    let nonce: [u8; 12] = game_buf[0..12].try_into().unwrap();
    let mac: [u8; 16] = game_buf[16..32].try_into().unwrap();
    let inner_enc = aes128_ccm_decrypt(&key, &nonce, &mac, &game_buf[32..])?;
    decrypt_head_yw(&inner_enc)
}

#[derive(Debug, Clone)]
pub struct SaveSection {
    pub depth: usize,
    pub offset: usize,
    pub id: u8,
    pub tag: u16,
    pub size: usize,
    pub is_container: bool,
}

pub fn parse_save_sections(plain: &[u8]) -> Result<Vec<SaveSection>, String> {
    let mut pos = 0usize;
    let mut depth = 0usize;
    let mut sections = Vec::new();
    while pos + 4 <= plain.len() {
        let magic = u16::from_le_bytes([plain[pos], plain[pos + 1]]);
        if magic == 0xFEFF {
            depth = depth.saturating_sub(1);
            pos += 4;
            continue;
        }
        if magic != 0xFFFE {
            return Err(format!(
                "Unexpected save section magic 0x{magic:04X} at 0x{pos:X}"
            ));
        }
        let tag = u16::from_le_bytes([plain[pos + 2], plain[pos + 3]]);
        if tag == 0xFFFF {
            depth = depth.saturating_sub(1);
            pos += 4;
            continue;
        }
        if pos + 8 > plain.len() {
            break;
        }
        let w1 = u32::from_le_bytes(plain[pos + 4..pos + 8].try_into().unwrap());
        let sid = (w1 & 0xFF) as u8;
        let size = (w1 >> 8) as usize;
        let is_container = pos + 10 <= plain.len()
            && u16::from_le_bytes([plain[pos + 8], plain[pos + 9]]) == 0xFFFE;
        sections.push(SaveSection {
            depth,
            offset: pos,
            id: sid,
            tag,
            size,
            is_container,
        });
        if is_container {
            depth += 1;
            pos += 8;
        } else {
            pos += 8 + size + 4;
        }
    }
    Ok(sections)
}

fn read_cstr_utf8(buf: &[u8], off: usize, max_len: usize) -> String {
    let end = buf.len().min(off + max_len);
    if off >= end {
        return String::new();
    }
    let slice = &buf[off..end];
    let nul = slice.iter().position(|&b| b == 0).unwrap_or(slice.len());
    String::from_utf8_lossy(&slice[..nul]).into_owned()
}

pub fn parse_head_slots(head_plain: &[u8]) -> Result<(u32, u32, String, String, u32), String> {
    if head_plain.len() < 0xA8 {
        return Err("head_plain too short (< 0xA8 bytes)".to_string());
    }
    let w0 = u32::from_le_bytes(head_plain[0x0C..0x10].try_into().unwrap());
    let slot_idx = u32::from_le_bytes(head_plain[0x10..0x14].try_into().unwrap());
    let s = if slot_idx != 0 { slot_idx - 1 } else { 0 } as usize;
    let base = 0x20 + s * 0xA8;
    let p1 = read_cstr_utf8(head_plain, base, 24);
    let p2 = read_cstr_utf8(head_plain, base + 0x18, 24);
    let ssw = u32::from_le_bytes(head_plain[base + 0x38..base + 0x3C].try_into().unwrap());
    Ok((w0, slot_idx, p1, p2, ssw))
}

pub fn run_cli_inspect(head: &Path, game: Option<&Path>, json_out: bool) -> i32 {
    let head_buf = match std::fs::read(head) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let head_plain = match decrypt_head_yw(&head_buf) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let (w0, slot_idx, p1, p2, ssw) = match parse_head_slots(&head_plain) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let mut root = serde_json::json!({
        "head": {
            "header_seed_word": w0,
            "active_slot": slot_idx,
            "protagonist_1": p1,
            "protagonist_2": p2,
            "slot_seed_word": ssw,
        },
        "head_plain_bytes": head_plain.len(),
    });
    if let Some(gp) = game {
        let gbuf = match std::fs::read(gp) {
            Ok(b) => b,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let gplain = match decrypt_game_yw(&gbuf, &head_plain) {
            Ok(p) => p,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        };
        let secs = parse_save_sections(&gplain).unwrap_or_default();
        let mut inv_counts = serde_json::Map::new();
        for sid in [0x04u8, 0x05, 0x06, 0x13, 0x19, 0x1A, 0x1B, 0x1C] {
            if let Some(s) = secs.iter().find(|x| x.id == sid) {
                let start = s.offset + 8;
                let end = start + s.size;
                if end <= gplain.len() && s.size.is_multiple_of(12) {
                    let count = gplain[start..end]
                        .as_chunks::<12>()
                        .0
                        .iter()
                        .filter(|c| {
                            let qty = u16::from_le_bytes([c[2], c[3]]);
                            let crc = u32::from_le_bytes([c[4], c[5], c[6], c[7]]);
                            crc != 0 || qty != 0
                        })
                        .count();
                    inv_counts.insert(format!("0x{sid:02X}"), serde_json::json!(count));
                }
            }
        }
        root["game"] = serde_json::json!({
            "plain_bytes": gplain.len(),
            "section_count": secs.len(),
            "sections": secs.iter().map(|s| serde_json::json!({
                "id": format!("0x{:02X}", s.id),
                "offset": s.offset,
                "size": s.size,
                "container": s.is_container,
            })).collect::<Vec<_>>(),
            "non_empty_inventory_slots": inv_counts,
        });
    }
    if json_out {
        println!("{}", serde_json::to_string_pretty(&root).unwrap());
    } else {
        println!(
            "head.yw: slot={slot_idx} p1='{p1}' p2='{p2}' ({} B)",
            head_plain.len()
        );
        if let Some(g) = root.get("game") {
            println!(
                "game.yw: {} B, {} sections 0xFFFE, non-empty inv={}",
                g["plain_bytes"], g["section_count"], g["non_empty_inventory_slots"]
            );
        }
    }
    0
}

pub fn run_cli_decrypt(head: &Path, game: Option<&Path>, output: &Path) -> i32 {
    let head_buf = match std::fs::read(head) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let head_plain = match decrypt_head_yw(&head_buf) {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let out_bytes = match game {
        Some(gp) => match std::fs::read(gp)
            .map_err(|e| e.to_string())
            .and_then(|b| decrypt_game_yw(&b, &head_plain))
        {
            Ok(p) => p,
            Err(e) => {
                eprintln!("error: {e}");
                return 1;
            }
        },
        None => head_plain,
    };
    if let Err(e) = std::fs::write(output, &out_bytes) {
        eprintln!("error: {e}");
        return 1;
    }
    println!("Wrote {} bytes to {}", out_bytes.len(), output.display());
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn head_yw_and_aes_ccm_roundtrip() {
        let mut head = vec![0u8; 0x100];
        head[0x10..0x14].copy_from_slice(&1u32.to_le_bytes());
        head[0x20..0x24].copy_from_slice(b"Nate");
        let enc = encrypt_head_yw(&head, 0xCAFE_0001);
        let dec = decrypt_head_yw(&enc).unwrap();
        assert_eq!(dec, head);

        let key = derive_game_yw_key(&dec).unwrap();
        let nonce = [1u8; 12];
        let pt = b"Yo-kai Watch 3 AES-128-CCM test payload!";
        let (mac, ct) = aes128_ccm_encrypt(&key, &nonce, pt);
        assert_eq!(aes128_ccm_decrypt(&key, &nonce, &mac, &ct).unwrap(), pt);
        let mut bad_mac = mac;
        bad_mac[0] ^= 1;
        assert!(aes128_ccm_decrypt(&key, &nonce, &bad_mac, &ct).is_err());
    }
}
