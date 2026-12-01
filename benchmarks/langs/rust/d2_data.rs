use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};
use std::env;
use std::time::Instant;

#[inline]
fn lcg_next(s: &mut i64) -> i64 {
    *s = (s.wrapping_mul(1103515245).wrapping_add(12345)) & 0x7fffffff;
    *s
}

fn run_once() -> i64 {
    const V: usize = 15000;
    const E: usize = 90000;
    const INF: i64 = 1_000_000_000_000;

    let mut head = vec![-1_i64; V];
    let mut to = vec![0_usize; E];
    let mut wt = vec![0_i64; E];
    let mut nxt = vec![-1_i64; E];

    let mut s = 42_i64;
    for i in 0..E {
        let u = (lcg_next(&mut s) as usize) % V;
        let v = (lcg_next(&mut s) as usize) % V;
        let w = (lcg_next(&mut s) % 1000) + 1;
        to[i] = v;
        wt[i] = w;
        nxt[i] = head[u];
        head[u] = i as i64;
    }

    let mut mp: HashMap<u64, i64> = HashMap::with_capacity(32768);
    for _ in 0..100_000 {
        let k = (lcg_next(&mut s) % 25000) as u64;
        let inc = lcg_next(&mut s) % 100;
        *mp.entry(k).or_insert(0) += inc;
    }
    let mut map_sum = 0_i64;
    for k in 0..25000_u64 {
        if let Some(&val) = mp.get(&k) {
            map_sum += val;
        }
    }

    let mut dist = vec![INF; V];
    let mut total_dist = 0_i64;
    for si in 0..6 {
        dist.fill(INF);
        let src = si * 2500;
        dist[src] = 0;
        let mut pq: BinaryHeap<Reverse<(i64, usize)>> = BinaryHeap::new();
        pq.push(Reverse((0, src)));
        while let Some(Reverse((d, u))) = pq.pop() {
            if d > dist[u] {
                continue;
            }
            let mut e = head[u];
            while e != -1 {
                let ei = e as usize;
                let v = to[ei];
                let nd = d + wt[ei];
                if nd < dist[v] {
                    dist[v] = nd;
                    pq.push(Reverse((nd, v)));
                }
                e = nxt[ei];
            }
        }
        for &d in &dist {
            if d < INF {
                total_dist += d;
            }
        }
    }
    (total_dist + map_sum) % 1_000_000_007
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
