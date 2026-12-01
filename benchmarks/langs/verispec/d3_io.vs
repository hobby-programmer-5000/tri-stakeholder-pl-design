module d3_io

struct LogSummary {
    valid: i64,
    errs: i64,
    total_bytes: i64,
    sum_max_lat: i64,
    groups: i64
}

@domain(io)
fn combine_key(reg: str, svc: str) -> u64
effects [pure]
{
    let h1: u64 = str_hash(reg);
    let h2: u64 = str_hash(svc);
    return (h1 * u64(1099511628211)) ^ h2;
}

@domain(io)
fn process_logs(path: str) -> Result<LogSummary, i32>
effects [alloc, fs_read]
ensures !is_ok(result) || unwrap(result).valid >= 0
{
    let fr: FileReader = try file_open(path);
    let max_map: MapU64 = map_new(64);
    let keys: Array<u64> = array_with_cap<u64>(64);

    var valid: i64 = 0;
    var errs: i64 = 0;
    var total_bytes: i64 = 0;

    while file_next_line(fr) {
        let line: str = file_line(fr);
        let status: i64 = str_to_i64(str_field(line, 3, 124));
        if status < 200 || status >= 600 {
            continue;
        }
        let lat: i64 = str_to_i64(str_field(line, 4, 124));
        let bsz: i64 = str_to_i64(str_field(line, 5, 124));
        valid += 1;
        if status >= 500 {
            errs += 1;
        }
        total_bytes += bsz;

        let k: u64 = combine_key(str_field(line, 1, 124), str_field(line, 2, 124));
        let prev: i64 = map_get_or(max_map, k, -1);
        if prev == -1 {
            array_push(keys, k);
            map_put(max_map, k, lat);
        } else if lat > prev {
            map_put(max_map, k, lat);
        }
    }
    file_close(fr);

    var sum_max: i64 = 0;
    let n_groups: i64 = array_len(keys);
    for i in 0..n_groups {
        sum_max += map_get_or(max_map, keys[i], 0);
    }
    map_free(max_map);
    array_free(keys);

    return ok(LogSummary {
        valid: valid,
        errs: errs,
        total_bytes: total_bytes,
        sum_max_lat: sum_max,
        groups: n_groups
    });
}

@domain(io)
fn main() -> i32
effects [alloc, fs_read, io]
{
    if arg_count() < 2 {
        return 1;
    }
    let path: str = arg_get(1);
    var reps: i64 = 1;
    if arg_count() > 2 {
        reps = str_to_i64(arg_get(2));
        if reps < 1 {
            reps = 1;
        }
    }
    var last: LogSummary = LogSummary { valid: 0, errs: 0, total_bytes: 0, sum_max_lat: 0, groups: 0 };
    if reps > 1 {
        let warm_r: Result<LogSummary, i32> = process_logs(path);
        if !is_ok(warm_r) {
            return 2;
        }
        last = unwrap(warm_r);
    }
    let t0: i64 = now_ns();
    for i in 0..reps {
        let r: Result<LogSummary, i32> = process_logs(path);
        if !is_ok(r) {
            return 2;
        }
        last = unwrap(r);
    }
    let t1: i64 = now_ns();
    let ms: f64 = f64(t1 - t0) / 1000000.0 / f64(reps);
    print_str("RESULT=");
    print_i64(last.valid); print_str(":");
    print_i64(last.errs); print_str(":");
    print_i64(last.total_bytes); print_str(":");
    print_i64(last.sum_max_lat); print_str(":");
    print_i64(last.groups);
    print_str(" WARM_MS=");
    print_f64(ms);
    print_nl();
    return 0;
}
