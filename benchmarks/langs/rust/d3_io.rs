use std::collections::HashMap;
use std::env;
use std::fs::File;
use std::io::{BufRead, BufReader};
use std::time::Instant;

fn parse_i64(s: &[u8]) -> i64 {
    let mut v = 0_i64;
    for &b in s {
        if b.is_ascii_digit() {
            v = v * 10 + (b - b'0') as i64;
        }
    }
    v
}

fn fnv1a(s: &[u8]) -> u64 {
    let mut h = 14695981039346656037_u64;
    for &b in s {
        h ^= b as u64;
        h = h.wrapping_mul(1099511628211);
    }
    h
}

fn run_once(path: &str) -> (i64, i64, i64, i64, i64) {
    let f = File::open(path).expect("open");
    let mut reader = BufReader::with_capacity(65536, f);
    let mut buf = Vec::with_capacity(256);
    let mut max_lat: HashMap<u64, i64> = HashMap::with_capacity(64);
    let (mut valid, mut errs, mut total_bytes) = (0_i64, 0_i64, 0_i64);

    loop {
        buf.clear();
        let n = reader.read_until(b'\n', &mut buf).expect("read");
        if n == 0 {
            break;
        }
        while buf.last().map_or(false, |&b| b == b'\n' || b == b'\r') {
            buf.pop();
        }
        let mut parts = buf.split(|&b| b == b'|');
        let _ts = match parts.next() { Some(x) => x, None => continue };
        let reg = match parts.next() { Some(x) => x, None => continue };
        let svc = match parts.next() { Some(x) => x, None => continue };
        let st_s = match parts.next() { Some(x) => x, None => continue };
        let lat_s = match parts.next() { Some(x) => x, None => continue };
        let bsz_s = match parts.next() { Some(x) => x, None => continue };

        let status = parse_i64(st_s);
        if !(200..600).contains(&status) {
            continue;
        }
        let lat = parse_i64(lat_s);
        let bsz = parse_i64(bsz_s);
        valid += 1;
        if status >= 500 {
            errs += 1;
        }
        total_bytes += bsz;

        let kh = fnv1a(reg).wrapping_mul(1099511628211) ^ fnv1a(svc);
        max_lat
            .entry(kh)
            .and_modify(|e| { if lat > *e { *e = lat; } })
            .or_insert(lat);
    }
    let sum_max: i64 = max_lat.values().sum();
    (valid, errs, total_bytes, sum_max, max_lat.len() as i64)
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
