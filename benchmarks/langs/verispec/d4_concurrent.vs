module d4_concurrent

const PARTS: i64 = 6;
const ITEMS_PER_PART: i64 = 2000000;
const MOD_PM: i64 = 2147483647;

@domain(concurrent)
fn compute_partition(tid: i64, items: i64) -> i64
effects [pure]
requires tid >= 0
requires items > 0
ensures result >= 0
{
    var acc: i64 = 0;
    for i in 0..items {
        var x: i64 = ((tid + 1) * 1000003 + i * 7 + 1) % MOD_PM;
        if x == 0 {
            x = 1;
        }
        for r in 0..10 {
            x = (x * 48271) % MOD_PM;
        }
        acc += (x % 1009);
    }
    return acc;
}

@domain(concurrent)
fn run_once() -> i64
effects [alloc, parallel]
ensures result > 0
{
    let part_sums: Array<i64> = array_new<i64>(PARTS);
    let n_items: i64 = ITEMS_PER_PART;
    parallel_for tid in 0..PARTS into part_sums {
        part_sums[tid] = compute_partition(tid, n_items);
    }
    var total: i64 = 0;
    for t in 0..PARTS {
        total += part_sums[t];
    }
    array_free(part_sums);
    return total;
}

@domain(concurrent)
fn main() -> i32
effects [alloc, parallel, io]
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
