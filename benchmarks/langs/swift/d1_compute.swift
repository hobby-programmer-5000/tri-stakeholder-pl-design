import Foundation

func runOnce() -> Int64 {
    let N = 256
    let STEPS = 300
    var u = [Double](repeating: 0.0, count: N * N)
    var v = [Double](repeating: 0.0, count: N * N)
    for c in 0..<N {
        let val = Double((c * 7) % 100) * 0.5
        u[c] = val
        v[c] = val
    }
    for r in [127, 128] {
        for c in [127, 128] {
            u[r * N + c] = 1000.0
            v[r * N + c] = 1000.0
        }
    }
    for _ in 0..<STEPS {
        u.withUnsafeBufferPointer { up in
            v.withUnsafeMutableBufferPointer { vp in
                for r in 1..<(N - 1) {
                    let row = r * N
                    for c in 1..<(N - 1) {
                        let idx = row + c
                        let center = up[idx]
                        vp[idx] = center + 0.2 * (up[idx - N] + up[idx + N] + up[idx - 1] + up[idx + 1] - 4.0 * center)
                    }
                }
            }
        }
        swap(&u, &v)
    }
    var sum = 0.0
    for x in u { sum += x }
    return Int64(sum * 100.0 + 0.5)
}

let args = CommandLine.arguments
let reps = args.count > 1 ? max(1, Int(args[1]) ?? 1) : 1
var res: Int64 = 0
if reps > 1 { res = runOnce() }
let clock = ContinuousClock()
let t0 = clock.now
for _ in 0..<reps { res = runOnce() }
let dur = t0.duration(to: clock.now)
let ms = (Double(dur.components.seconds) * 1000.0 + Double(dur.components.attoseconds) / 1e15) / Double(reps)
print(String(format: "RESULT=%lld WARM_MS=%.4f", res, ms))
