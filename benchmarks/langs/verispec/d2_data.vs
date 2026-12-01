module d2_data

const NUM_V: i64 = 15000;
const NUM_E: i64 = 90000;
const INF_DIST: i64 = 1000000000000;
const MOD_VAL: i64 = 1000000007;

@domain(data)
fn lcg_step(s: i64) -> i64
effects [pure]
requires s >= 0
ensures result >= 0
{
    return (s * 1103515245 + 12345) & 0x7fffffff;
}

@domain(data)
fn heap_push(hd: Array<i64>, hu: Array<i64>, d: i64, u: i64) -> void
effects [alloc]
requires array_len(hd) == array_len(hu)
requires d >= 0
{
    array_push(hd, d);
    array_push(hu, u);
    var pos: i64 = array_len(hd) - 1;
    while pos > 0 {
        let parent: i64 = (pos - 1) / 2;
        if hd[parent] <= hd[pos] {
            break;
        }
        let td: i64 = hd[parent];
        let tu: i64 = hu[parent];
        hd[parent] = hd[pos];
        hu[parent] = hu[pos];
        hd[pos] = td;
        hu[pos] = tu;
        pos = parent;
    }
}

@domain(data)
fn heap_sift_down(hd: Array<i64>, hu: Array<i64>) -> void
effects [pure]
requires array_len(hd) == array_len(hu)
{
    let n: i64 = array_len(hd);
    var idx: i64 = 0;
    while true {
        let l: i64 = idx * 2 + 1;
        let r: i64 = l + 1;
        var sm: i64 = idx;
        if l < n && hd[l] < hd[sm] {
            sm = l;
        }
        if r < n && hd[r] < hd[sm] {
            sm = r;
        }
        if sm == idx {
            break;
        }
        let td: i64 = hd[idx];
        let tu: i64 = hu[idx];
        hd[idx] = hd[sm];
        hu[idx] = hu[sm];
        hd[sm] = td;
        hu[sm] = tu;
        idx = sm;
    }
}

@domain(data)
fn dijkstra_sum(
    head: Array<i64>,
    to: Array<i64>,
    wt: Array<i64>,
    nxt: Array<i64>,
    dist: Array<i64>,
    hd: Array<i64>,
    hu: Array<i64>,
    src: i64
) -> i64
effects [alloc]
requires src >= 0 && src < NUM_V
ensures result >= 0
{
    for i in 0..NUM_V {
        dist[i] = INF_DIST;
    }
    array_clear(hd);
    array_clear(hu);
    dist[src] = 0;
    heap_push(hd, hu, 0, src);

    while array_len(hd) > 0 {
        let d: i64 = hd[0];
        let u: i64 = hu[0];
        let last_d: i64 = array_pop(hd);
        let last_u: i64 = array_pop(hu);
        if array_len(hd) > 0 {
            hd[0] = last_d;
            hu[0] = last_u;
            heap_sift_down(hd, hu);
        }
        if d > dist[u] {
            continue;
        }
        var e: i64 = head[u];
        while e != -1 {
            let v: i64 = to[e];
            let nd: i64 = d + wt[e];
            if nd < dist[v] {
                dist[v] = nd;
                heap_push(hd, hu, nd, v);
            }
            e = nxt[e];
        }
    }

    var acc: i64 = 0;
    for i in 0..NUM_V {
        if dist[i] < INF_DIST {
            acc += dist[i];
        }
    }
    return acc;
}

@domain(data)
fn run_once() -> i64
effects [alloc]
ensures result >= 0 && result < MOD_VAL
{
    let head: Array<i64> = array_new<i64>(NUM_V);
    let to: Array<i64> = array_new<i64>(NUM_E);
    let wt: Array<i64> = array_new<i64>(NUM_E);
    let nxt: Array<i64> = array_new<i64>(NUM_E);
    for i in 0..NUM_V {
        head[i] = -1;
    }

    var s: i64 = 42;
    for i in 0..NUM_E {
        s = lcg_step(s);
        let u: i64 = s % NUM_V;
        s = lcg_step(s);
        let v: i64 = s % NUM_V;
        s = lcg_step(s);
        let w: i64 = (s % 1000) + 1;
        to[i] = v;
        wt[i] = w;
        nxt[i] = head[u];
        head[u] = i;
    }

    let m: MapU64 = map_new(32768);
    for i in 0..100000 {
        s = lcg_step(s);
        let k: u64 = u64(s % 25000);
        s = lcg_step(s);
        let inc: i64 = s % 100;
        let prev: i64 = map_get_or(m, k, 0);
        map_put(m, k, prev + inc);
    }
    var map_sum: i64 = 0;
    for k in 0..25000 {
        map_sum += map_get_or(m, u64(k), 0);
    }
    map_free(m);

    let dist: Array<i64> = array_new<i64>(NUM_V);
    let hd: Array<i64> = array_with_cap<i64>(65536);
    let hu: Array<i64> = array_with_cap<i64>(65536);
    var total_dist: i64 = 0;
    for si in 0..6 {
        total_dist += dijkstra_sum(head, to, wt, nxt, dist, hd, hu, si * 2500);
    }

    array_free(head);
    array_free(to);
    array_free(wt);
    array_free(nxt);
    array_free(dist);
    array_free(hd);
    array_free(hu);
    return (total_dist + map_sum) % MOD_VAL;
}

@domain(data)
fn main() -> i32
effects [alloc, io]
{
    var reps: i64 = 1;
    if arg_count() > 1 {
        reps = str_to_i64(arg_get(1));
        if reps < 1 {
            reps = 1;
        }
    }
    var res: i64 = 0;
    if reps > 1 {
        res = run_once();
    }
    let t0: i64 = now_ns();
    for i in 0..reps {
        res = run_once();
    }
    let t1: i64 = now_ns();
    let ms: f64 = f64(t1 - t0) / 1000000.0 / f64(reps);
    print_str("RESULT=");
    print_i64(res);
    print_str(" WARM_MS=");
    print_f64(ms);
    print_nl();
    return 0;
}
