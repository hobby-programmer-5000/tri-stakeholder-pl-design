import Foundation
import Dispatch

func runOnce() -> Int64 {
    let PARTS = 6
    let ITEMS: Int64 = 2_000_000
    let MOD_PM: Int64 = 2_147_483_647
    let outPtr = UnsafeMutablePointer<Int64>.allocate(capacity: PARTS)
    outPtr.initialize(repeating: 0, count: PARTS)
    defer { outPtr.deallocate() }

    DispatchQueue.concurrentPerform(iterations: PARTS) { tid in
        let id = Int64(tid)
        var acc: Int64 = 0
        for i in 0..<ITEMS {
            var x = ((id + 1) * 1_000_003 + i * 7 + 1) % MOD_PM
            if x == 0 { x = 1 }
            for _ in 0..<10 {
                x = (x * 48271) % MOD_PM
            }
            acc += (x % 1009)
        }
        outPtr[tid] = acc
    }
    var total: Int64 = 0
    for i in 0..<PARTS { total += outPtr[i] }
    return total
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
