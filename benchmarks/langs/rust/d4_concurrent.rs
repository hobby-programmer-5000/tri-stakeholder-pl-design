use std::env;
use std::thread;
use std::time::Instant;

fn run_once() -> i64 {
    const PARTS: i64 = 6;
    const ITEMS: i64 = 2_000_000;
    const MOD_PM: i64 = 2_147_483_647;

    let mut handles = Vec::with_capacity(PARTS as usize);
    for tid in 0..PARTS {
        handles.push(thread::spawn(move || {
            let mut acc = 0_i64;
            for i in 0..ITEMS {
                let mut x = ((tid + 1) * 1_000_003 + i * 7 + 1) % MOD_PM;
                if x == 0 {
                    x = 1;
                }
                for _ in 0..10 {
                    x = (x * 48271) % MOD_PM;
                }
                acc += x % 1009;
            }
            acc
        }));
    }
    handles.into_iter().map(|h| h.join().unwrap()).sum()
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
