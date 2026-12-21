//! Minimal native TCP GDB Remote Serial Protocol client for Azahar (`-g 24689`).
//!
//! Mirrors `tools/azahar_gdb.py`.

use std::fmt::Write as _;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::time::Duration;

use crate::yw_save::parse_u32_auto;

pub const YKW3_LCG_STATE_ADDR: u32 = 0x0091_2D74;
pub const YKW3_XS128_GLOBAL_STATE_ADDR: u32 = 0x0093_0CF4;
pub const YKW3_SAVE_MGR_PTR_ADDR: u32 = 0x0090_61C4;
pub const YKW3_BTL_VAR_MGR_PTR_ADDR: u32 = 0x0090_6510;
pub const YKW3_BTL_RNG_ARRAY_BASE: u32 = 0x0095_1D98;

pub fn rsp_checksum(payload: &[u8]) -> String {
    let sum = payload.iter().fold(0u8, |acc, &b| acc.wrapping_add(b));
    format!("{sum:02x}")
}

pub fn encode_packet(payload: &str) -> Vec<u8> {
    format!("${payload}#{}", rsp_checksum(payload.as_bytes())).into_bytes()
}

pub fn decode_packet(frame: &[u8]) -> Result<String, String> {
    let start = frame
        .iter()
        .position(|&b| b == b'$')
        .ok_or_else(|| "Invalid RSP frame: missing '$'".to_string())?;
    let end_rel = frame[start + 1..]
        .iter()
        .position(|&b| b == b'#')
        .ok_or_else(|| "Invalid RSP frame: missing '#'".to_string())?;
    let end = start + 1 + end_rel;
    if end + 3 > frame.len() {
        return Err("Invalid RSP frame: truncated checksum".to_string());
    }
    let payload = &frame[start + 1..end];
    let got = String::from_utf8_lossy(&frame[end + 1..end + 3]).to_lowercase();
    let exp = rsp_checksum(payload);
    if got != exp {
        return Err(format!("RSP checksum mismatch: {got} != {exp}"));
    }
    Ok(String::from_utf8_lossy(payload).into_owned())
}

fn decode_hex(hex: &str) -> Result<Vec<u8>, String> {
    if !hex.len().is_multiple_of(2) {
        return Err("odd hex length".to_string());
    }
    let mut out = Vec::with_capacity(hex.len() / 2);
    for pair in hex.as_bytes().as_chunks::<2>().0 {
        let s = std::str::from_utf8(pair).map_err(|e| e.to_string())?;
        out.push(u8::from_str_radix(s, 16).map_err(|e| e.to_string())?);
    }
    Ok(out)
}

pub struct AzaharGdbClient {
    stream: TcpStream,
}

impl AzaharGdbClient {
    pub fn connect(host: &str, port: u16) -> Result<Self, String> {
        let stream = TcpStream::connect((host, port))
            .map_err(|e| format!("RSP connect {host}:{port} failed: {e}"))?;
        let _ = stream.set_read_timeout(Some(Duration::from_secs(3)));
        let _ = stream.set_write_timeout(Some(Duration::from_secs(3)));
        Ok(Self { stream })
    }

    pub fn send_command(&mut self, cmd: &str) -> Result<String, String> {
        let pkt = encode_packet(cmd);
        self.stream
            .write_all(&pkt)
            .and_then(|_| self.stream.flush())
            .map_err(|e| format!("RSP send failed: {e}"))?;
        let mut buf = Vec::new();
        let mut tmp = [0u8; 4096];
        loop {
            let n = self
                .stream
                .read(&mut tmp)
                .map_err(|e| format!("RSP recv failed: {e}"))?;
            if n == 0 {
                return Err("RSP peer closed connection".to_string());
            }
            buf.extend_from_slice(&tmp[..n]);
            if let Some(end) = buf.iter().position(|&b| b == b'#') {
                if buf.len() >= end + 3 && buf[..end].contains(&b'$') {
                    return decode_packet(&buf);
                }
            }
        }
    }

    pub fn read_memory(&mut self, address: u32, size: usize) -> Result<Vec<u8>, String> {
        let resp = self.send_command(&format!("m{address:x},{size:x}"))?;
        if resp.starts_with('E') {
            return Err(format!("GDB memory read error at 0x{address:08X}: {resp}"));
        }
        decode_hex(&resp)
    }

    pub fn read_u32(&mut self, address: u32) -> Result<u32, String> {
        let raw = self.read_memory(address, 4)?;
        Ok(u32::from_le_bytes(raw.try_into().unwrap()))
    }

    pub fn read_global_rng(&mut self) -> Result<(u32, [u32; 4]), String> {
        let lcg = self.read_u32(YKW3_LCG_STATE_ADDR)?;
        let xs_raw = self.read_memory(YKW3_XS128_GLOBAL_STATE_ADDR, 16)?;
        let xs = [
            u32::from_le_bytes(xs_raw[0..4].try_into().unwrap()),
            u32::from_le_bytes(xs_raw[4..8].try_into().unwrap()),
            u32::from_le_bytes(xs_raw[8..12].try_into().unwrap()),
            u32::from_le_bytes(xs_raw[12..16].try_into().unwrap()),
        ];
        Ok((lcg, xs))
    }
}

pub fn run_cli_read_prng(host: &str, port: u16) -> i32 {
    let mut client = match AzaharGdbClient::connect(host, port) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let (lcg, xs) = match client.read_global_rng() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    println!(
        "{}",
        serde_json::to_string_pretty(&serde_json::json!({
            "lcg_state": lcg,
            "xorshift128_state": xs,
        }))
        .unwrap()
    );
    0
}

pub fn run_cli_read_mem(host: &str, port: u16, addr_str: &str, size_str: &str) -> i32 {
    let (Ok(addr), Ok(size)) = (parse_u32_auto(addr_str), parse_u32_auto(size_str)) else {
        eprintln!("error: invalid address or size");
        return 2;
    };
    let mut client = match AzaharGdbClient::connect(host, port) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let raw = match client.read_memory(addr, size as usize) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("error: {e}");
            return 1;
        }
    };
    let mut parts = Vec::with_capacity(raw.len());
    for b in raw {
        let mut s = String::with_capacity(2);
        let _ = write!(s, "{b:02x}");
        parts.push(s);
    }
    println!("{}", parts.join(" "));
    0
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::TcpListener;
    use std::thread;

    #[test]
    fn mock_rsp_read_global_rng() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let srv = thread::spawn(move || {
            let (mut sock, _) = listener.accept().unwrap();
            let mut buf = [0u8; 128];
            let n = sock.read(&mut buf).unwrap();
            assert!(String::from_utf8_lossy(&buf[..n]).contains("m912d74,4"));
            sock.write_all(&encode_packet("78563412")).unwrap();
            let n = sock.read(&mut buf).unwrap();
            assert!(String::from_utf8_lossy(&buf[..n]).contains("m930cf4,10"));
            sock.write_all(&encode_packet("01000000020000000300000004000000"))
                .unwrap();
        });
        let mut client = AzaharGdbClient::connect("127.0.0.1", addr.port()).unwrap();
        let (lcg, xs) = client.read_global_rng().unwrap();
        assert_eq!(lcg, 0x1234_5678);
        assert_eq!(xs, [1, 2, 3, 4]);
        srv.join().unwrap();
    }
}
