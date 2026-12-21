//! Reference PRNGs for Yo-kai Watch 3 (`Lcg`, `Xorshift128`, `Mt19937`).
//!
//! Mirrors `tools/rng.py`.

pub const LCG_MULT: u32 = 0x0019_660D;
pub const LCG_INC: u32 = 0x3C6E_F35F;
pub const XS128_SEED_MULT: u32 = 0x6C07_8965;
pub const MT_N: usize = 624;
pub const MT_M: usize = 397;
pub const MT_MATRIX_A: u32 = 0x9908_B0DF;
pub const MT_INIT_MULT: u32 = 0x10DCD;
pub const MT_FALLBACK_SEED: u32 = 0x1105;

#[derive(Debug, Clone)]
pub struct Lcg {
    pub state: u32,
}

impl Lcg {
    pub fn new(seed: u32) -> Self {
        Self { state: seed }
    }
    pub fn next_u32(&mut self) -> u32 {
        self.state = self.state.wrapping_mul(LCG_MULT).wrapping_add(LCG_INC);
        self.state
    }
    pub fn next_u16(&mut self) -> u16 {
        (self.next_u32() >> 16) as u16
    }
}

#[derive(Debug, Clone)]
pub struct Xorshift128 {
    pub state: [u32; 4],
}

impl Xorshift128 {
    pub fn new(s0: u32, s1: u32, s2: u32, s3: u32) -> Self {
        Self {
            state: [s0, s1, s2, s3],
        }
    }
    pub fn from_seed(seed: u32) -> Self {
        let mut cur = seed;
        let mut w = [0u32; 4];
        for (i, slot) in w.iter_mut().enumerate() {
            cur = (cur ^ (cur >> 30))
                .wrapping_mul(XS128_SEED_MULT)
                .wrapping_add(i as u32 + 1);
            *slot = cur;
        }
        Self { state: w }
    }
    pub fn next_u32(&mut self) -> u32 {
        let [x, y, z, w] = self.state;
        let mut t = x ^ (x << 11);
        t ^= t >> 8;
        let nw = (w ^ (w >> 19)) ^ t;
        self.state = [y, z, w, nw];
        nw
    }
}

#[derive(Debug, Clone)]
pub struct Mt19937 {
    mt: [u32; MT_N],
    index: usize,
}

impl Mt19937 {
    pub fn new(seed: u32) -> Self {
        let s = if seed == 0 { MT_FALLBACK_SEED } else { seed };
        let mut mt = [0u32; MT_N];
        mt[0] = s;
        for i in 1..MT_N {
            mt[i] = mt[i - 1].wrapping_mul(MT_INIT_MULT);
        }
        Self { mt, index: MT_N }
    }
    fn twist(&mut self) {
        for i in 0..MT_N {
            let y = (self.mt[i] & 0x8000_0000) | (self.mt[(i + 1) % MT_N] & 0x7FFF_FFFF);
            let mut val = self.mt[(i + MT_M) % MT_N] ^ (y >> 1);
            if (y & 1) != 0 {
                val ^= MT_MATRIX_A;
            }
            self.mt[i] = val;
        }
        self.index = 0;
    }
    pub fn next_u32(&mut self) -> u32 {
        if self.index >= MT_N {
            self.twist();
        }
        let mut y = self.mt[self.index];
        self.index += 1;
        y ^= y >> 11;
        y ^= (y << 7) & 0x9D2C_5680;
        y ^= (y << 15) & 0xEFC6_0000;
        y ^= y >> 18;
        y
    }
}

pub fn run_cli(kind: &str, seed: u32, count: usize) -> i32 {
    match kind {
        "lcg" => {
            let mut r = Lcg::new(seed);
            for i in 0..count {
                println!("{i}: {}", r.next_u16());
            }
            0
        }
        "xorshift" => {
            let mut r = Xorshift128::from_seed(seed);
            for i in 0..count {
                println!("{i}: {}", r.next_u32());
            }
            0
        }
        "mt19937" => {
            let mut r = Mt19937::new(seed);
            for i in 0..count {
                println!("{i}: {}", r.next_u32());
            }
            0
        }
        other => {
            eprintln!("error: unknown PRNG '{other}'");
            2
        }
    }
}
