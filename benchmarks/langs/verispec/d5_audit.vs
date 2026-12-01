module d5_audit

const NUM_ACCTS: i64 = 1000;

struct TxOutcome {
    new_balance: fixed64,
    new_daily: fixed64,
    fee: fixed64
}

struct AuditSummary {
    settled: i64,
    rejected: i64,
    settled_cents: i64,
    fee_cents: i64,
    balance_sum: i64
}

@domain(audit)
fn evaluate_tx(
    bal: fixed64,
    daily: fixed64,
    tier: i64,
    amt_raw: i64,
    fee_bps: i64,
    action: i64
) -> Result<TxOutcome, i32>
effects [pure]
requires fixed64_raw(bal) >= 0
requires fixed64_raw(daily) >= 0
ensures !is_ok(result) || fixed64_raw(unwrap(result).new_balance) >= 0
{
    if amt_raw <= 0 || fee_bps < 0 || fee_bps > 1000 {
        return err<TxOutcome>(1);
    }
    let amt: fixed64 = fixed64(amt_raw);
    let fee: fixed64 = fixed64_mul_bps(amt, fee_bps);
    if action == 0 {
        let net: fixed64 = amt - fee;
        return ok(TxOutcome {
            new_balance: bal + net,
            new_daily: daily,
            fee: fee
        });
    }
    var limit_raw: i64 = 150000;
    if tier == 1 {
        limit_raw = 500000;
    }
    let limit: fixed64 = fixed64(limit_raw);
    if (daily + amt) > limit {
        return err<TxOutcome>(2);
    }
    let debit: fixed64 = amt + fee;
    if debit > bal {
        return err<TxOutcome>(3);
    }
    return ok(TxOutcome {
        new_balance: bal - debit,
        new_daily: daily + amt,
        fee: fee
    });
}

@domain(audit)
fn run_ledger(path: str) -> Result<AuditSummary, i32>
effects [alloc, fs_read]
ensures !is_ok(result) || unwrap(result).balance_sum >= 0
{
    let fr: FileReader = try file_open(path);
    let bals: Array<fixed64> = array_new<fixed64>(NUM_ACCTS);
    let dailies: Array<fixed64> = array_new<fixed64>(NUM_ACCTS);
    for i in 0..NUM_ACCTS {
        bals[i] = fixed64(1000000);
        dailies[i] = fixed64(0);
    }

    var settled: i64 = 0;
    var rejected: i64 = 0;
    var settled_cents: i64 = 0;
    var fee_cents: i64 = 0;

    while file_next_line(fr) {
        let line: str = file_line(fr);
        let acct: i64 = str_to_i64(str_field(line, 1, 124));
        if acct < 0 || acct >= NUM_ACCTS {
            rejected += 1;
            continue;
        }
        let tier: i64 = str_to_i64(str_field(line, 2, 124));
        let amt_raw: i64 = str_to_i64(str_field(line, 3, 124));
        let bps: i64 = str_to_i64(str_field(line, 4, 124));
        let act: i64 = str_to_i64(str_field(line, 5, 124));

        let res: Result<TxOutcome, i32> = evaluate_tx(bals[acct], dailies[acct], tier, amt_raw, bps, act);
        if is_ok(res) {
            let out: TxOutcome = unwrap(res);
            bals[acct] = out.new_balance;
            dailies[acct] = out.new_daily;
            settled += 1;
            settled_cents += amt_raw;
            fee_cents += fixed64_raw(out.fee);
        } else {
            rejected += 1;
        }
    }
    file_close(fr);

    var bal_sum: i64 = 0;
    for i in 0..NUM_ACCTS {
        bal_sum += fixed64_raw(bals[i]);
    }
    array_free(bals);
    array_free(dailies);

    return ok(AuditSummary {
        settled: settled,
        rejected: rejected,
        settled_cents: settled_cents,
        fee_cents: fee_cents,
        balance_sum: bal_sum
    });
}

@domain(audit)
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
    var last: AuditSummary = AuditSummary { settled: 0, rejected: 0, settled_cents: 0, fee_cents: 0, balance_sum: 0 };
    if reps > 1 {
        let wr: Result<AuditSummary, i32> = run_ledger(path);
        if !is_ok(wr) {
            return 2;
        }
        last = unwrap(wr);
    }
    let t0: i64 = now_ns();
    for i in 0..reps {
        let r: Result<AuditSummary, i32> = run_ledger(path);
        if !is_ok(r) {
            return 2;
        }
        last = unwrap(r);
    }
    let t1: i64 = now_ns();
    let ms: f64 = f64(t1 - t0) / 1000000.0 / f64(reps);
    print_str("RESULT=");
    print_i64(last.settled); print_str(":");
    print_i64(last.rejected); print_str(":");
    print_i64(last.settled_cents); print_str(":");
    print_i64(last.fee_cents); print_str(":");
    print_i64(last.balance_sum);
    print_str(" WARM_MS=");
    print_f64(ms);
    print_nl();
    return 0;
}
