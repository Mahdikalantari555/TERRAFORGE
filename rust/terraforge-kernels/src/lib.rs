//! Deterministic, bounds-checked CPU kernels used by TERRAFORGE.
//! These routines intentionally avoid unsafe code and external dependencies.

/// One explicit 2-D diffusion step with edge-replicated boundaries.
/// Returns a new row-major field. Stability for this stencil requires alpha <= 0.25.
pub fn diffuse_2d(input: &[f64], width: usize, height: usize, alpha: f64, decay: f64) -> Result<Vec<f64>, &'static str> {
    if width < 2 || height < 2 || width.checked_mul(height) != Some(input.len()) { return Err("invalid dimensions or input length"); }
    if !(0.0..=0.25).contains(&alpha) || !(0.0..=1.0).contains(&decay) { return Err("unstable diffusion or invalid decay"); }
    if input.iter().any(|v| !v.is_finite()) { return Err("input contains non-finite values"); }
    let mut out = vec![0.0; input.len()];
    for y in 0..height {
        for x in 0..width {
            let i = y * width + x;
            let left = input[y * width + x.saturating_sub(1)];
            let right = input[y * width + (x + 1).min(width - 1)];
            let up = input[y.saturating_sub(1) * width + x];
            let down = input[(y + 1).min(height - 1) * width + x];
            let lap = left + right + up + down - 4.0 * input[i];
            out[i] = (input[i] + alpha * lap - decay * input[i]).max(0.0);
        }
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn impulse_spreads_without_negative_values() {
        let mut a = vec![0.0; 25]; a[12] = 1.0;
        let b = diffuse_2d(&a, 5, 5, 0.2, 0.0).unwrap();
        assert!(b[12] < 1.0);
        assert!(b.iter().all(|v| *v >= 0.0));
        assert!(b.iter().filter(|v| **v > 0.0).count() > 1);
    }
    #[test]
    fn rejects_unstable_step() { assert!(diffuse_2d(&[0.0; 4], 2, 2, 0.3, 0.0).is_err()); }
    #[test]
    fn rejects_non_finite_input() { assert!(diffuse_2d(&[f64::NAN; 4], 2, 2, 0.1, 0.0).is_err()); }
}
