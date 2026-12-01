const std = @import("std");

inline fn lcgNext(s: *i64) i64 {
    s.* = (s.* *% 1103515245 +% 12345) & 0x7fffffff;
    return s.*;
}

const Item = struct { d: i64, u: usize };

fn runOnce(gpa: std.mem.Allocator) !i64 {
    const V: usize = 15000;
    const E: usize = 90000;
    const INF: i64 = 1_000_000_000_000;

    const head = try gpa.alloc(i64, V);
    defer gpa.free(head);
    @memset(head, -1);
    const to = try gpa.alloc(usize, E);
    defer gpa.free(to);
    const wt = try gpa.alloc(i64, E);
    defer gpa.free(wt);
    const nxt = try gpa.alloc(i64, E);
    defer gpa.free(nxt);

    var s: i64 = 42;
    for (0..E) |i| {
        const u: usize = @intCast(@rem(lcgNext(&s), @as(i64, V)));
        const v: usize = @intCast(@rem(lcgNext(&s), @as(i64, V)));
        const w: i64 = @rem(lcgNext(&s), 1000) + 1;
        to[i] = v;
        wt[i] = w;
        nxt[i] = head[u];
        head[u] = @intCast(i);
    }

    var mp: std.AutoHashMapUnmanaged(u64, i64) = .empty;
    defer mp.deinit(gpa);
    try mp.ensureTotalCapacity(gpa, 32768);
    for (0..100000) |_| {
        const k: u64 = @intCast(@rem(lcgNext(&s), 25000));
        const inc: i64 = @rem(lcgNext(&s), 100);
        const gop = try mp.getOrPut(gpa, k);
        if (gop.found_existing) gop.value_ptr.* += inc else gop.value_ptr.* = inc;
    }
    var map_sum: i64 = 0;
    for (0..25000) |k| {
        if (mp.get(@intCast(k))) |val| map_sum += val;
    }

    const dist = try gpa.alloc(i64, V);
    defer gpa.free(dist);
    var heap: std.ArrayList(Item) = .empty;
    defer heap.deinit(gpa);
    try heap.ensureTotalCapacity(gpa, 65536);

    var total_dist: i64 = 0;
    for (0..6) |si| {
        @memset(dist, INF);
        const src = si * 2500;
        dist[src] = 0;
        heap.clearRetainingCapacity();
        try heap.append(gpa, .{ .d = 0, .u = src });

        while (heap.items.len > 0) {
            const top = heap.items[0];
            const last = heap.pop().?;
            if (heap.items.len > 0) {
                heap.items[0] = last;
                var idx: usize = 0;
                const n = heap.items.len;
                while (true) {
                    const l = idx * 2 + 1;
                    const r = l + 1;
                    var sm = idx;
                    if (l < n and heap.items[l].d < heap.items[sm].d) sm = l;
                    if (r < n and heap.items[r].d < heap.items[sm].d) sm = r;
                    if (sm == idx) break;
                    std.mem.swap(Item, &heap.items[idx], &heap.items[sm]);
                    idx = sm;
                }
            }
            if (top.d > dist[top.u]) continue;
            var e = head[top.u];
            while (e != -1) {
                const ei: usize = @intCast(e);
                const v = to[ei];
                const nd = top.d + wt[ei];
                if (nd < dist[v]) {
                    dist[v] = nd;
                    try heap.append(gpa, .{ .d = nd, .u = v });
                    var pos = heap.items.len - 1;
                    while (pos > 0) {
                        const p = (pos - 1) >> 1;
                        if (heap.items[p].d <= heap.items[pos].d) break;
                        std.mem.swap(Item, &heap.items[p], &heap.items[pos]);
                        pos = p;
                    }
                }
                e = nxt[ei];
            }
        }
        for (dist) |dv| {
            if (dv < INF) total_dist += dv;
        }
    }
    return @rem(total_dist + map_sum, 1_000_000_007);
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
