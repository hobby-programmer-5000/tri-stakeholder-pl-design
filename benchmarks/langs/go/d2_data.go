package main

import (
	"fmt"
	"os"
	"strconv"
	"time"
)

func lcgNext(s *int64) int64 {
	*s = (*s*1103515245 + 12345) & 0x7fffffff
	return *s
}

type item struct {
	d int64
	u int64
}

func runOnce() int64 {
	const V int64 = 15000
	const E int64 = 90000
	const INF int64 = 1000000000000

	head := make([]int64, V)
	for i := range head {
		head[i] = -1
	}
	to := make([]int64, E)
	wt := make([]int64, E)
	nxt := make([]int64, E)

	var s int64 = 42
	for i := int64(0); i < E; i++ {
		u := lcgNext(&s) % V
		v := lcgNext(&s) % V
		w := (lcgNext(&s) % 1000) + 1
		to[i] = v
		wt[i] = w
		nxt[i] = head[u]
		head[u] = i
	}

	mp := make(map[uint64]int64, 32768)
	for i := 0; i < 100000; i++ {
		k := uint64(lcgNext(&s) % 25000)
		inc := lcgNext(&s) % 100
		mp[k] += inc
	}
	var mapSum int64
	for k := uint64(0); k < 25000; k++ {
		mapSum += mp[k]
	}

	dist := make([]int64, V)
	heap := make([]item, 0, 65536)
	var totalDist int64

	for si := int64(0); si < 6; si++ {
		for i := range dist {
			dist[i] = INF
		}
		src := si * 2500
		dist[src] = 0
		heap = heap[:0]
		heap = append(heap, item{0, src})

		for len(heap) > 0 {
			top := heap[0]
			last := heap[len(heap)-1]
			heap = heap[:len(heap)-1]
			if len(heap) > 0 {
				heap[0] = last
				idx := 0
				n := len(heap)
				for {
					l := idx*2 + 1
					r := l + 1
					sm := idx
					if l < n && heap[l].d < heap[sm].d {
						sm = l
					}
					if r < n && heap[r].d < heap[sm].d {
						sm = r
					}
					if sm == idx {
						break
					}
					heap[idx], heap[sm] = heap[sm], heap[idx]
					idx = sm
				}
			}
			if top.d > dist[top.u] {
				continue
			}
			for e := head[top.u]; e != -1; e = nxt[e] {
				v := to[e]
				nd := top.d + wt[e]
				if nd < dist[v] {
					dist[v] = nd
					heap = append(heap, item{nd, v})
					pos := len(heap) - 1
					for pos > 0 {
						p := (pos - 1) / 2
						if heap[p].d <= heap[pos].d {
							break
						}
						heap[p], heap[pos] = heap[pos], heap[p]
						pos = p
					}
				}
			}
		}
		for _, d := range dist {
			if d < INF {
				totalDist += d
			}
		}
	}
	return (totalDist + mapSum) % 1000000007
}

func main() {
	reps := 1
	if len(os.Args) > 1 {
		if n, err := strconv.Atoi(os.Args[1]); err == nil && n > 1 {
			reps = n
		}
	}
	var res int64
	if reps > 1 {
		res = runOnce()
	}
	t0 := time.Now()
	for i := 0; i < reps; i++ {
		res = runOnce()
	}
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6 / float64(reps)
	fmt.Printf("RESULT=%d WARM_MS=%.4f\n", res, ms)
}
