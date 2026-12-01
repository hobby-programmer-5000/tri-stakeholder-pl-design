package main

import (
	"fmt"
	"os"
	"strconv"
	"time"
)

func runOnce() int64 {
	const N = 256
	const STEPS = 300
	u := make([]float64, N*N)
	v := make([]float64, N*N)
	for c := 0; c < N; c++ {
		val := float64((c*7)%100) * 0.5
		u[c] = val
		v[c] = val
	}
	for _, r := range []int{127, 128} {
		for _, c := range []int{127, 128} {
			u[r*N+c] = 1000.0
			v[r*N+c] = 1000.0
		}
	}
	for s := 0; s < STEPS; s++ {
		for r := 1; r < N-1; r++ {
			row := r * N
			for c := 1; c < N-1; c++ {
				idx := row + c
				center := u[idx]
				v[idx] = center + 0.2*(u[idx-N]+u[idx+N]+u[idx-1]+u[idx+1]-4.0*center)
			}
		}
		u, v = v, u
	}
	sum := 0.0
	for _, x := range u {
		sum += x
	}
	return int64(sum*100.0 + 0.5)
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
