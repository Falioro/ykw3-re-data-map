//! 3×3 battle damage & hit-chance modifiers for Yo-kai Watch 3.
//!
//! Mirrors `tools/battle_calc.py`.

pub const ELEM_WEAK: f64 = 1.25;
pub const ELEM_NEUTRAL: f64 = 1.0;
pub const ELEM_RESIST: f64 = 0.75;
pub const GUARD_MULT: f64 = 0.5;
pub const CRIT_MULT: f64 = 1.5;
pub const HIT_MIN_PCT: f64 = 5.0;
pub const HIT_MAX_PCT: f64 = 98.0;
pub const VAR_MIN_PCT: i32 = 90;
pub const VAR_MAX_PCT: i32 = 110;

pub fn clamp_hit_chance(pct: f64) -> f64 {
    pct.clamp(HIT_MIN_PCT, HIT_MAX_PCT)
}

pub fn apply_damage_modifiers(
    base_damage: f64,
    elem_mult: f64,
    is_guard: bool,
    is_crit: bool,
    variance_pct: i32,
) -> Result<i32, String> {
    if !(VAR_MIN_PCT..=VAR_MAX_PCT).contains(&variance_pct) {
        return Err(format!(
            "variance_pct must be in [{VAR_MIN_PCT}, {VAR_MAX_PCT}]"
        ));
    }
    let mut dmg = base_damage * elem_mult;
    if is_crit {
        dmg *= CRIT_MULT;
    }
    if is_guard {
        dmg *= GUARD_MULT;
    }
    dmg *= variance_pct as f64 / 100.0;
    Ok((dmg as i32).max(1))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn damage_and_hit_clamp() {
        assert_eq!(clamp_hit_chance(1.0), 5.0);
        assert_eq!(clamp_hit_chance(99.9), 98.0);
        assert_eq!(
            apply_damage_modifiers(100.0, ELEM_WEAK, false, true, 100).unwrap(),
            187
        );
        assert_eq!(
            apply_damage_modifiers(10.0, ELEM_RESIST, true, false, 90).unwrap(),
            3
        );
    }
}
