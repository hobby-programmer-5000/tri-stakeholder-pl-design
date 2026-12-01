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
	i := 0
	neg := false
	if len(b) > 0 && b[0] == '-' {
		neg = true
		i = 1
	}
	var v int64
	for ; i < len(b); i++ {
		c := b[i]
		if c >= '0' && c <= '9' {
			v = v*10 + int64(c-'0')
		}
	}
	if neg {
		return -v
	}
	return v
}

func runOnce(path string) (int64, int64, int64, int64, int64) {
	f, err := os.Open(path)
	if err != nil {
		panic(err)
	}
	defer f.Close()

	var bal [1000]int64
	var daily [1000]int64
	for i := range bal {
		bal[i] = 1000000
	}
	var settled, rejected, settledCents, feeCents int64

	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 65536), 1024*1024)
	for sc.Scan() {
		line := sc.Bytes()
		p1 := bytes.IndexByte(line, '|')
		if p1 < 0 {
			continue
		}
		rest := line[p1+1:]
		p2 := bytes.IndexByte(rest, '|')
		acct := parseI64(rest[:p2])
		rest = rest[p2+1:]
		p3 := bytes.IndexByte(rest, '|')
		tier := parseI64(rest[:p3])
		rest = rest[p3+1:]
		p4 := bytes.IndexByte(rest, '|')
		amt := parseI64(rest[:p4])
		rest = rest[p4+1:]
		p5 := bytes.IndexByte(rest, '|')
		bps := parseI64(rest[:p5])
		act := parseI64(rest[p5+1:])

		if amt <= 0 || bps < 0 || bps > 1000 || acct < 0 || acct >= 1000 {
			rejected++
			continue
		}
		fee := (amt*bps + 5000) / 10000
		if act == 0 {
			bal[acct] += amt - fee
			settled++
			settledCents += amt
			feeCents += fee
		} else {
			var limit int64 = 150000
			if tier == 1 {
				limit = 500000
			}
			if daily[acct]+amt > limit || amt+fee > bal[acct] {
				rejected++
				continue
			}
			bal[acct] -= amt + fee
			daily[acct] += amt
			settled++
			settledCents += amt
			feeCents += fee
		}
	}
	var balSum int64
	for _, b := range bal {
		balSum += b
	}
	return settled, rejected, settledCents, feeCents, balSum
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
	var s, r, sc, fc, bs int64
	if reps > 1 {
		s, r, sc, fc, bs = runOnce(path)
	}
	t0 := time.Now()
	for i := 0; i < reps; i++ {
		s, r, sc, fc, bs = runOnce(path)
	}
	ms := float64(time.Since(t0).Nanoseconds()) / 1e6 / float64(reps)
	fmt.Printf("RESULT=%d:%d:%d:%d:%d WARM_MS=%.4f\n", s, r, sc, fc, bs, ms)
}
