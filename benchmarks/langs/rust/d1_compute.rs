use std::env;
use std::time::Instant;

fn run_once() -> i64 {
    const N: usize = 256;
    const STEPS: usize = 300;
    let mut u = vec![0.0_f64; N * N];
    let mut v = vec![0.0_f64; N * N];
    for c in 0..N {
        let val = ((c * 7) % 100) as f64 * 0.5;
        u[c] = val;
        v[c] = val;
    }
    for &r in &[127usize, 128] {
        for &c in &[127usize, 128] {
            u[r * N + c] = 1000.0;
            v[r * N + c] = 1000.0;
        }
    }
    for _ in 0..STEPS {
        for r in 1..(N - 1) {
            let row = r * N;
            for c in 1..(N - 1) {
                let idx = row + c;
                let center = u[idx];
                v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
            }
        }
        std::mem::swap(&mut u, &mut v);
    }
    let sum: f64 = u.iter().sum();
    (sum * 100.0 + 0.5) as i64
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let reps: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(1).max(1);
    let mut res = 0_i64;
    if reps > 1 {
        res = run_once();
    }
    let t0 = Instant::now();
    for _ in 0..reps {
        res = run_once();
    }
    let ms = t0.elapsed().as_secs_f64() * 1000.0 / (reps as f64);
    println!("RESULT={} WARM_MS={:.4}", res, ms);
}
