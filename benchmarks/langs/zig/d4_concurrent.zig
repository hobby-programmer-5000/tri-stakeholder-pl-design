const std = @import("std");

const PARTS: usize = 6;
const ITEMS: i64 = 2_000_000;
const MOD_PM: i64 = 2_147_483_647;

fn worker(tid: i64, out: *i64) void {
    var acc: i64 = 0;
    var i: i64 = 0;
    while (i < ITEMS) : (i += 1) {
        var x: i64 = @rem((tid + 1) * 1_000_003 + i * 7 + 1, MOD_PM);
        if (x == 0) x = 1;
        inline for (0..10) |_| {
            x = @rem(x * 48271, MOD_PM);
        }
        acc += @rem(x, 1009);
    }
    out.* = acc;
}

fn runOnce() !i64 {
    var outs: [PARTS]i64 = @splat(0);
    var threads: [PARTS]std.Thread = undefined;
    for (0..PARTS) |tid| {
        threads[tid] = try std.Thread.spawn(.{}, worker, .{ @as(i64, @intCast(tid)), &outs[tid] });
    }
    var total: i64 = 0;
    for (0..PARTS) |tid| {
        threads[tid].join();
        total += outs[tid];
    }
    return total;
}

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;
    const io = init.io;
    var args = try init.minimal.args.iterateAllocator(gpa);
    defer args.deinit();
    _ = args.skip();

    var reps: usize = 1;
    if (args.next()) |a1| {
        if (std.fmt.parseInt(usize, a1, 10)) |n| {
            if (n > 1) reps = n;
        } else |_| {}
    }

    var res: i64 = 0;
    if (reps > 1) res = try runOnce();
    const t0 = std.Io.Clock.now(.awake, io);
    for (0..reps) |_| res = try runOnce();
    const t1 = std.Io.Clock.now(.awake, io);
    const ns: f64 = @floatFromInt(t0.durationTo(t1).nanoseconds);
    const ms = ns / 1e6 / @as(f64, @floatFromInt(reps));

    var out_buf: [256]u8 = undefined;
    var stdout = std.Io.File.stdout().writer(io, &out_buf);
    try stdout.interface.print("RESULT={d} WARM_MS={d:.4}\n", .{ res, ms });
    try stdout.interface.flush();
}
