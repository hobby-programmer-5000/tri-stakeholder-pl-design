const std = @import("std");

inline fn parseI64(s: []const u8) i64 {
    var i: usize = 0;
    var neg = false;
    if (s.len > 0 and s[0] == '-') {
        neg = true;
        i = 1;
    }
    var v: i64 = 0;
    while (i < s.len) : (i += 1) {
        const c = s[i];
        if (c >= '0' and c <= '9') v = v * 10 + @as(i64, c - '0');
    }
    return if (neg) -v else v;
}

const Res = struct { settled: i64, rejected: i64, settled_cents: i64, fee_cents: i64, bal_sum: i64 };

fn runOnce(gpa: std.mem.Allocator, io: std.Io, path: []const u8) !Res {
    const data = try std.Io.Dir.cwd().readFileAlloc(io, path, gpa, .limited(64 * 1024 * 1024));
    defer gpa.free(data);

    var bal: [1000]i64 = @splat(1_000_000);
    var daily: [1000]i64 = @splat(0);
    var settled: i64 = 0;
    var rejected: i64 = 0;
    var settled_cents: i64 = 0;
    var fee_cents: i64 = 0;

    var lines = std.mem.splitScalar(u8, data, '\n');
    while (lines.next()) |raw_line| {
        const line = std.mem.trimEnd(u8, raw_line, "\r");
        if (line.len == 0) continue;
        var it = std.mem.splitScalar(u8, line, '|');
        _ = it.next() orelse continue;
        const acct = parseI64(it.next() orelse continue);
        const tier = parseI64(it.next() orelse continue);
        const amt = parseI64(it.next() orelse continue);
        const bps = parseI64(it.next() orelse continue);
        const act = parseI64(it.next() orelse continue);

        if (amt <= 0 or bps < 0 or bps > 1000 or acct < 0 or acct >= 1000) {
            rejected += 1;
            continue;
        }
        const idx: usize = @intCast(acct);
        const fee: i64 = @intCast(@divTrunc(@as(i128, amt) * @as(i128, bps) + 5000, 10000));
        if (act == 0) {
            bal[idx] += (amt - fee);
            settled += 1;
            settled_cents += amt;
            fee_cents += fee;
        } else {
            const limit: i64 = if (tier == 1) 500_000 else 150_000;
            if (daily[idx] + amt > limit or amt + fee > bal[idx]) {
                rejected += 1;
                continue;
            }
            bal[idx] -= (amt + fee);
            daily[idx] += amt;
            settled += 1;
            settled_cents += amt;
            fee_cents += fee;
        }
    }
    var bal_sum: i64 = 0;
    for (bal) |b| bal_sum += b;
    return .{ .settled = settled, .rejected = rejected, .settled_cents = settled_cents, .fee_cents = fee_cents, .bal_sum = bal_sum };
}

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;
    const io = init.io;
    var args = try init.minimal.args.iterateAllocator(gpa);
    defer args.deinit();
    _ = args.skip();

    const path = args.next() orelse return error.MissingPath;
    var reps: usize = 1;
    if (args.next()) |a2| {
        if (std.fmt.parseInt(usize, a2, 10)) |n| {
            if (n > 1) reps = n;
        } else |_| {}
    }

    var r = Res{ .settled = 0, .rejected = 0, .settled_cents = 0, .fee_cents = 0, .bal_sum = 0 };
    if (reps > 1) r = try runOnce(gpa, io, path);
    const t0 = std.Io.Clock.now(.awake, io);
    for (0..reps) |_| r = try runOnce(gpa, io, path);
    const t1 = std.Io.Clock.now(.awake, io);
    const ns: f64 = @floatFromInt(t0.durationTo(t1).nanoseconds);
    const ms = ns / 1e6 / @as(f64, @floatFromInt(reps));

    var out_buf: [256]u8 = undefined;
    var stdout = std.Io.File.stdout().writer(io, &out_buf);
    try stdout.interface.print("RESULT={d}:{d}:{d}:{d}:{d} WARM_MS={d:.4}\n", .{ r.settled, r.rejected, r.settled_cents, r.fee_cents, r.bal_sum, ms });
    try stdout.interface.flush();
}
