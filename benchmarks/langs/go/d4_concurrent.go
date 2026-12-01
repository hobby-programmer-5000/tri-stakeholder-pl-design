package main

import (
	"fmt"
	"os"
	"strconv"
	"sync"
	"time"
)

func runOnce() int64 {
	const PARTS = 6
	const ITEMS int64 = 2000000
	const MODPM int64 = 2147483647

	out := make([]int64, PARTS)
	var wg sync.WaitGroup
	wg.Add(PARTS)
	for tid := 0; tid < PARTS; tid++ {
		go func(id int64) {
			defer wg.Done()
			var acc int64
			for i := int64(0); i < ITEMS; i++ {
				x := ((id+1)*1000003 + i*7 + 1) % MODPM
				if x == 0 {
					x = 1
				}
				for r := 0; r < 10; r++ {
					x = (x * 48271) % MODPM
				}
				acc += x % 1009
			}
			out[id] = acc
		}(int64(tid))
	}
	wg.Wait()
	var total int64
	for _, v := range out {
		total += v
	}
	return total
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
