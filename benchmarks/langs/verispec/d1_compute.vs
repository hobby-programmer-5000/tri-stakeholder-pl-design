module d1_compute

const GRID_N: i64 = 256;
const GRID_STEPS: i64 = 300;

@domain(compute)
fn init_grid(u: Array<f64>, v: Array<f64>, n: i64) -> void
effects [pure]
requires n == 256
requires array_len(u) == n * n
requires array_len(v) == n * n
{
    for c in 0..n {
        let val: f64 = f64((c * 7) % 100) * 0.5;
        u[c] = val;
        v[c] = val;
    }
    u[127 * n + 127] = 1000.0;
    u[127 * n + 128] = 1000.0;
    u[128 * n + 127] = 1000.0;
    u[128 * n + 128] = 1000.0;
    v[127 * n + 127] = 1000.0;
    v[127 * n + 128] = 1000.0;
    v[128 * n + 127] = 1000.0;
    v[128 * n + 128] = 1000.0;
}

@domain(compute)
fn step_stencil(src: Array<f64>, dst: Array<f64>, n: i64) -> void
effects [pure]
requires n >= 3
requires array_len(src) == n * n
requires array_len(dst) == n * n
{
    for r in 1..(n - 1) {
        let row: i64 = r * n;
        for c in 1..(n - 1) {
            let idx: i64 = row + c;
            let center: f64 = src[idx];
            let nb: f64 = src[idx - n] + src[idx + n] + src[idx - 1] + src[idx + 1];
            dst[idx] = center + 0.2 * (nb - 4.0 * center);
        }
    }
}

@domain(compute)
fn run_once() -> i64
effects [alloc]
ensures result > 0
{
    var u: Array<f64> = array_new<f64>(GRID_N * GRID_N);
    var v: Array<f64> = array_new<f64>(GRID_N * GRID_N);
    init_grid(u, v, GRID_N);

    for s in 0..GRID_STEPS {
        step_stencil(u, v, GRID_N);
        let tmp: Array<f64> = u;
        u = v;
        v = tmp;
    }

    var total: f64 = 0.0;
    for i in 0..(GRID_N * GRID_N) {
        total += u[i];
    }
    array_free(u);
    array_free(v);
    return i64(total * 100.0 + 0.5);
}

@domain(compute)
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
