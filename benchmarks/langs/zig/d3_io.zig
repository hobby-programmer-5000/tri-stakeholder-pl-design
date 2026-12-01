const std = @import("std");

inline fn parseI64(s: []const u8) i64 {
    var v: i64 = 0;
    for (s) |c| {
        if (c >= '0' and c <= '9') v = v * 10 + @as(i64, c - '0');
    }
    return v;
}

inline fn fnv1a(s: []const u8) u64 {
    var h: u64 = 14695981039346656037;
    for (s) |c| {
        h ^= @as(u64, c);
        h *%= 1099511628211;
    }
    return h;
}

const Res = struct { valid: i64, errs: i64, bytes: i64, sum_max: i64, groups: i64 };

fn runOnce(gpa: std.mem.Allocator, io: std.Io, path: []const u8) !Res {
    const data = try std.Io.Dir.cwd().readFileAlloc(io, path, gpa, .limited(64 * 1024 * 1024));
    defer gpa.free(data);

    var max_lat: std.AutoHashMapUnmanaged(u64, i64) = .empty;
    defer max_lat.deinit(gpa);
    try max_lat.ensureTotalCapacity(gpa, 64);

    var valid: i64 = 0;
    var errs: i64 = 0;
    var total_bytes: i64 = 0;

    var lines = std.mem.splitScalar(u8, data, '\n');
    while (lines.next()) |raw_line| {
        const line = std.mem.trimEnd(u8, raw_line, "\r");
        if (line.len == 0) continue;
        var it = std.mem.splitScalar(u8, line, '|');
        _ = it.next() orelse continue;
        const reg = it.next() orelse continue;
        const svc = it.next() orelse continue;
        const st_s = it.next() orelse continue;
        const lat_s = it.next() orelse continue;
        const bsz_s = it.next() orelse continue;

        const status = parseI64(st_s);
        if (status < 200 or status >= 600) continue;
        const lat = parseI64(lat_s);
        const bsz = parseI64(bsz_s);
        valid += 1;
        if (status >= 500) errs += 1;
        total_bytes += bsz;

        const kh = (fnv1a(reg) *% 1099511628211) ^ fnv1a(svc);
        const gop = try max_lat.getOrPut(gpa, kh);
        if (!gop.found_existing or lat > gop.value_ptr.*) gop.value_ptr.* = lat;
    }
    var sum_max: i64 = 0;
    var vit = max_lat.valueIterator();
    while (vit.next()) |vp| sum_max += vp.*;
    return .{ .valid = valid, .errs = errs, .bytes = total_bytes, .sum_max = sum_max, .groups = @intCast(max_lat.count()) };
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

    var r = Res{ .valid = 0, .errs = 0, .bytes = 0, .sum_max = 0, .groups = 0 };
    if (reps > 1) r = try runOnce(gpa, io, path);
    const t0 = std.Io.Clock.now(.awake, io);
    for (0..reps) |_| r = try runOnce(gpa, io, path);
    const t1 = std.Io.Clock.now(.awake, io);
    const ns: f64 = @floatFromInt(t0.durationTo(t1).nanoseconds);
    const ms = ns / 1e6 / @as(f64, @floatFromInt(reps));

    var out_buf: [256]u8 = undefined;
    var stdout = std.Io.File.stdout().writer(io, &out_buf);
    try stdout.interface.print("RESULT={d}:{d}:{d}:{d}:{d} WARM_MS={d:.4}\n", .{ r.valid, r.errs, r.bytes, r.sum_max, r.groups, ms });
    try stdout.interface.flush();
}
