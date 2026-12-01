use std::env;
use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

fn parse_i64(s: &[u8]) -> i64 {
    let mut i = 0;
    let neg = if !s.is_empty() && s[0] == b'-' { i = 1; true } else { false };
    let mut v = 0_i64;
    while i < s.len() {
        let b = s[i];
        if b.is_ascii_digit() {
            v = v * 10 + (b - b'0') as i64;
        }
        i += 1;
    }
    if neg { -v } else { v }
}

fn run_once(path: &str) -> (i64, i64, i64, i64, i64) {
    let f = File::open(path).expect("open");
    let mut reader = BufReader::with_capacity(65536, f);
    let mut buf = Vec::with_capacity(128);
    let mut bal = [1_000_000_i64; 1000];
    let mut daily = [0_i64; 1000];
    let (mut settled, mut rejected, mut settled_cents, mut fee_cents) = (0_i64, 0_i64, 0_i64, 0_i64);

    loop {
        buf.clear();
        if reader.read_until(b'\n', &mut buf).expect("read") == 0 {
            break;
        }
        while buf.last().map_or(false, |&b| b == b'\n' || b == b'\r') {
            buf.pop();
        }
        let mut parts = buf.split(|&b| b == b'|');
        let _id = match parts.next() { Some(x) => x, None => continue };
        let acct = parse_i64(match parts.next() { Some(x) => x, None => continue });
        let tier = parse_i64(match parts.next() { Some(x) => x, None => continue });
        let amt = parse_i64(match parts.next() { Some(x) => x, None => continue });
        let bps = parse_i64(match parts.next() { Some(x) => x, None => continue });
        let act = parse_i64(match parts.next() { Some(x) => x, None => continue });

        if amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000 {
            rejected += 1;
            continue;
        }
        let idx = acct as usize;
        let fee = ((amt as i128 * bps as i128 + 5000) / 10000) as i64;
        if act == 0 {
            bal[idx] = bal[idx].checked_add(amt - fee).expect("overflow");
            settled += 1;
            settled_cents += amt;
            fee_cents += fee;
        } else {
            let limit = if tier == 1 { 500_000 } else { 150_000 };
            if daily[idx] + amt > limit || amt + fee > bal[idx] {
                rejected += 1;
                continue;
            }
            bal[idx] = bal[idx].checked_sub(amt + fee).expect("underflow");
            daily[idx] += amt;
            settled += 1;
            settled_cents += amt;
            fee_cents += fee;
        }
    }
    let bal_sum: i64 = bal.iter().sum();
    (settled, rejected, settled_cents, fee_cents, bal_sum)
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 { std::process::exit(1); }
    let path = &args[1];
    let reps: usize = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(1).max(1);
    let mut r = (0, 0, 0, 0, 0);
    if reps > 1 {
        r = run_once(path);
    }
    let t0 = Instant::now();
    for _ in 0..reps {
        r = run_once(path);
    }
    let ms = t0.elapsed().as_secs_f64() * 1000.0 / (reps as f64);
    println!("RESULT={}:{}:{}:{}:{} WARM_MS={:.4}", r.0, r.1, r.2, r.3, r.4, ms);
}
