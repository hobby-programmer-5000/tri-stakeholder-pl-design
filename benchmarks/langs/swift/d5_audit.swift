import Foundation

@inline(__always)
func parseI64(_ buf: UnsafeBufferPointer<UInt8>, _ s: Int, _ e: Int) -> Int64 {
    var i = s
    var neg = false
    if i < e && buf[i] == 45 { neg = true; i += 1 }
    var v: Int64 = 0
    while i < e {
        let c = buf[i]
        if c >= 48 && c <= 57 { v = v * 10 + Int64(c - 48) }
        i += 1
    }
    return neg ? -v : v
}

func runOnce(_ path: String) -> (Int64, Int64, Int64, Int64, Int64) {
    let data = try! Data(contentsOf: URL(fileURLWithPath: path))
    var bal = [Int64](repeating: 1_000_000, count: 1000)
    var daily = [Int64](repeating: 0, count: 1000)
    var settled: Int64 = 0
    var rejected: Int64 = 0
    var settledCents: Int64 = 0
    var feeCents: Int64 = 0

    data.withUnsafeBytes { raw in
        let buf = raw.bindMemory(to: UInt8.self)
        let n = buf.count
        var pos = 0
        while pos < n {
            var nl = pos
            while nl < n && buf[nl] != 10 { nl += 1 }
            var end = nl
            if end > pos && buf[end - 1] == 13 { end -= 1 }
            if end > pos {
                var p0 = -1, p1 = -1, p2 = -1, p3 = -1, p4 = -1
                var pc = 0
                var k = pos
                while k < end && pc < 5 {
                    if buf[k] == 124 {
                        switch pc {
                        case 0: p0 = k
                        case 1: p1 = k
                        case 2: p2 = k
                        case 3: p3 = k
                        default: p4 = k
                        }
                        pc += 1
                    }
                    k += 1
                }
                if pc == 5 {
                    let acct = Int(parseI64(buf, p0 + 1, p1))
                    let tier = parseI64(buf, p1 + 1, p2)
                    let amt = parseI64(buf, p2 + 1, p3)
                    let bps = parseI64(buf, p3 + 1, p4)
                    let act = parseI64(buf, p4 + 1, end)
                    if amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000 {
                        rejected += 1
                    } else {
                        let fee = (amt * bps + 5000) / 10000
                        if act == 0 {
                            bal[acct] += (amt - fee)
                            settled += 1; settledCents += amt; feeCents += fee
                        } else {
                            let limit: Int64 = tier == 1 ? 500_000 : 150_000
                            if daily[acct] + amt > limit || amt + fee > bal[acct] {
                                rejected += 1
                            } else {
                                bal[acct] -= (amt + fee)
                                daily[acct] += amt
                                settled += 1; settledCents += amt; feeCents += fee
                            }
                        }
                    }
                }
            }
            pos = nl + 1
        }
    }
    var balSum: Int64 = 0
    for b in bal { balSum += b }
    return (settled, rejected, settledCents, feeCents, balSum)
}

let args = CommandLine.arguments
if args.count < 2 { exit(1) }
let path = args[1]
let reps = args.count > 2 ? max(1, Int(args[2]) ?? 1) : 1
var r: (Int64, Int64, Int64, Int64, Int64) = (0, 0, 0, 0, 0)
if reps > 1 { r = runOnce(path) }
let clock = ContinuousClock()
let t0 = clock.now
for _ in 0..<reps { r = runOnce(path) }
let dur = t0.duration(to: clock.now)
let ms = (Double(dur.components.seconds) * 1000.0 + Double(dur.components.attoseconds) / 1e15) / Double(reps)
print(String(format: "RESULT=%lld:%lld:%lld:%lld:%lld WARM_MS=%.4f", r.0, r.1, r.2, r.3, r.4, ms))
