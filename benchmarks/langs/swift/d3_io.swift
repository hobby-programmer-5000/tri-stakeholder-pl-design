import Foundation

@inline(__always)
func parseI64(_ buf: UnsafeBufferPointer<UInt8>, _ s: Int, _ e: Int) -> Int64 {
    var v: Int64 = 0
    var i = s
    while i < e {
        let c = buf[i]
        if c >= 48 && c <= 57 { v = v * 10 + Int64(c - 48) }
        i += 1
    }
    return v
}

@inline(__always)
func fnv1a(_ buf: UnsafeBufferPointer<UInt8>, _ s: Int, _ e: Int) -> UInt64 {
    var h: UInt64 = 14695981039346656037
    var i = s
    while i < e {
        h ^= UInt64(buf[i])
        h &*= 1099511628211
        i += 1
    }
    return h
}

func runOnce(_ path: String) -> (Int64, Int64, Int64, Int64, Int64) {
    let data = try! Data(contentsOf: URL(fileURLWithPath: path))
    var maxLat = [UInt64: Int64](minimumCapacity: 64)
    var valid: Int64 = 0
    var errs: Int64 = 0
    var totalBytes: Int64 = 0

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
                var p = [Int](repeating: -1, count: 5)
                var pc = 0
                var k = pos
                while k < end && pc < 5 {
                    if buf[k] == 124 { p[pc] = k; pc += 1 }
                    k += 1
                }
                if pc == 5 {
                    let status = parseI64(buf, p[2] + 1, p[3])
                    if status >= 200 && status < 600 {
                        let lat = parseI64(buf, p[3] + 1, p[4])
                        let bsz = parseI64(buf, p[4] + 1, end)
                        valid += 1
                        if status >= 500 { errs += 1 }
                        totalBytes += bsz
                        let kh = (fnv1a(buf, p[0] + 1, p[1]) &* 1099511628211) ^ fnv1a(buf, p[1] + 1, p[2])
                        if let prev = maxLat[kh] {
                            if lat > prev { maxLat[kh] = lat }
                        } else {
                            maxLat[kh] = lat
                        }
                    }
                }
            }
            pos = nl + 1
        }
    }
    var sumMax: Int64 = 0
    for v in maxLat.values { sumMax += v }
    return (valid, errs, totalBytes, sumMax, Int64(maxLat.count))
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
