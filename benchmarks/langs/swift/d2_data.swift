import Foundation

@inline(__always)
func lcgNext(_ s: inout Int64) -> Int64 {
    s = (s &* 1103515245 &+ 12345) & 0x7fffffff
    return s
}

func runOnce() -> Int64 {
    let V = 15000
    let E = 90000
    let INF: Int64 = 1_000_000_000_000

    var head = [Int](repeating: -1, count: V)
    var to = [Int](repeating: 0, count: E)
    var wt = [Int64](repeating: 0, count: E)
    var nxt = [Int](repeating: -1, count: E)

    var s: Int64 = 42
    for i in 0..<E {
        let u = Int(lcgNext(&s) % Int64(V))
        let v = Int(lcgNext(&s) % Int64(V))
        let w = (lcgNext(&s) % 1000) + 1
        to[i] = v
        wt[i] = w
        nxt[i] = head[u]
        head[u] = i
    }

    var mp = [UInt64: Int64](minimumCapacity: 32768)
    for _ in 0..<100000 {
        let k = UInt64(lcgNext(&s) % 25000)
        let inc = lcgNext(&s) % 100
        mp[k, default: 0] += inc
    }
    var mapSum: Int64 = 0
    for k in UInt64(0)..<UInt64(25000) {
        if let v = mp[k] { mapSum += v }
    }

    var dist = [Int64](repeating: INF, count: V)
    var hd = [Int64]()
    var hu = [Int]()
    hd.reserveCapacity(65536)
    hu.reserveCapacity(65536)
    var totalDist: Int64 = 0

    for si in 0..<6 {
        for i in 0..<V { dist[i] = INF }
        let src = si * 2500
        dist[src] = 0
        hd.removeAll(keepingCapacity: true)
        hu.removeAll(keepingCapacity: true)
        hd.append(0); hu.append(src)

        while !hd.isEmpty {
            let d = hd[0]
            let u = hu[0]
            let ld = hd.removeLast()
            let lu = hu.removeLast()
            if !hd.isEmpty {
                hd[0] = ld; hu[0] = lu
                var idx = 0
                let n = hd.count
                while true {
                    let l = idx * 2 + 1
                    let r = l + 1
                    var sm = idx
                    if l < n && hd[l] < hd[sm] { sm = l }
                    if r < n && hd[r] < hd[sm] { sm = r }
                    if sm == idx { break }
                    hd.swapAt(idx, sm)
                    hu.swapAt(idx, sm)
                    idx = sm
                }
            }
            if d > dist[u] { continue }
            var e = head[u]
            while e != -1 {
                let v = to[e]
                let nd = d + wt[e]
                if nd < dist[v] {
                    dist[v] = nd
                    hd.append(nd); hu.append(v)
                    var pos = hd.count - 1
                    while pos > 0 {
                        let p = (pos - 1) >> 1
                        if hd[p] <= hd[pos] { break }
                        hd.swapAt(p, pos)
                        hu.swapAt(p, pos)
                        pos = p
                    }
                }
                e = nxt[e]
            }
        }
        for dv in dist where dv < INF { totalDist += dv }
    }
    return (totalDist + mapSum) % 1_000_000_007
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
