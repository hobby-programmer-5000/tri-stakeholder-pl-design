const std = @import("std");

fn runOnce(gpa: std.mem.Allocator) !i64 {
    const N: usize = 256;
    const STEPS: usize = 300;
    var u = try gpa.alloc(f64, N * N);
    defer gpa.free(u);
    var v = try gpa.alloc(f64, N * N);
    defer gpa.free(v);
    @memset(u, 0.0);
    @memset(v, 0.0);

    for (0..N) |c| {
        const val: f64 = @as(f64, @floatFromInt((c * 7) % 100)) * 0.5;
        u[c] = val;
        v[c] = val;
    }
    const hot = [_]usize{ 127, 128 };
    for (hot) |r| {
        for (hot) |c| {
            u[r * N + c] = 1000.0;
            v[r * N + c] = 1000.0;
        }
    }

    for (0..STEPS) |_| {
        for (1..N - 1) |r| {
            const row = r * N;
            for (1..N - 1) |c| {
                const idx = row + c;
                const center = u[idx];
                v[idx] = center + 0.2 * (u[idx - N] + u[idx + N] + u[idx - 1] + u[idx + 1] - 4.0 * center);
            }
        }
        std.mem.swap([]f64, &u, &v);
    }
    var sum: f64 = 0.0;
    for (u) |x| sum += x;
    return @intFromFloat(sum * 100.0 + 0.5);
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
    if (reps > 1) res = try runOnce(gpa);
    const t0 = std.Io.Clock.now(.awake, io);
    for (0..reps) |_| res = try runOnce(gpa);
    const t1 = std.Io.Clock.now(.awake, io);
    const ns: f64 = @floatFromInt(t0.durationTo(t1).nanoseconds);
    const ms = ns / 1e6 / @as(f64, @floatFromInt(reps));

    var out_buf: [256]u8 = undefined;
    var stdout = std.Io.File.stdout().writer(io, &out_buf);
    try stdout.interface.print("RESULT={d} WARM_MS={d:.4}\n", .{ res, ms });
    try stdout.interface.flush();
}
