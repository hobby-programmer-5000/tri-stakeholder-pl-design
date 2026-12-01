package main

import (
	"bufio"
	"bytes"
	"fmt"
	"os"
	"strconv"
	"time"
)

func parseI64(b []byte) int64 {
	var v int64
	for _, c := range b {
		if c >= '0' && c <= '9' {
			v = v*10 + int64(c-'0')
		}
	}
	return v
}

func fnv1a(b []byte) uint64 {
	var h uint64 = 14695981039346656037
	for _, c := range b {
		h ^= uint64(c)
		h *= 1099511628211
	}
	return h
}

func runOnce(path string) (int64, int64, int64, int64, int64) {
	f, err := os.Open(path)
	if err != nil {
		panic(err)
	}
	defer f.Close()

	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 65536), 1024*1024)
	maxLat := make(map[uint64]int64, 64)
	var valid, errs, totalBytes int64

	for sc.Scan() {
		line := sc.Bytes()
		p1 := bytes.IndexByte(line, '|')
		if p1 < 0 {
			continue
		}
		rest := line[p1+1:]
		p2 := bytes.IndexByte(rest, '|')
		reg := rest[:p2]
		rest = rest[p2+1:]
		p3 := bytes.IndexByte(rest, '|')
		svc := rest[:p3]
		rest = rest[p3+1:]
		p4 := bytes.IndexByte(rest, '|')
		status := parseI64(rest[:p4])
		if status < 200 || status >= 600 {
			continue
		}
		rest = rest[p4+1:]
		p5 := bytes.IndexByte(rest, '|')
		lat := parseI64(rest[:p5])
		bsz := parseI64(rest[p5+1:])

		valid++
		if status >= 500 {
			errs++
		}
		totalBytes += bsz
		kh := (fnv1a(reg) * 1099511628211) ^ fnv1a(svc)
		if prev, ok := maxLat[kh]; !ok || lat > prev {
			maxLat[kh] = lat
		}
	}
	var sumMax int64
	for _, v := range maxLat {
		sumMax += v
	}
	return valid, errs, totalBytes, sumMax, int64(len(maxLat))
}

func main() {
	if len(os.Args) < 2 {
		os.Exit(1)
	}
	path := os.Args[1]
	reps := 1
	if len(os.Args) > 2 {
		if n, err := strconv.Atoi(os.Args[2]); err == nil && n > 1 {
			reps = n
		}
	}
	var v, e, b, sm, g int64
	if reps > 1 {
		v, e, b, sm, g = runOnce(path)
	}
	t0 := time.Now()
	for i := 0; i < reps; i++ {
		v, e, b, sm, g = runOnce(path)
	}
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6 / float64(reps)
	fmt.Printf("RESULT=%d:%d:%d:%d:%d WARM_MS=%.4f\n", v, e, b, sm, g, ms)
}
