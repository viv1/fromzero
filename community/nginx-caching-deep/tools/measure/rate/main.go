// rate URL RPS SECONDS: sends RPS GETs a second, each on its own schedule whether or not earlier ones are back, and
// counts codes and X-Cache-Status; SECONDS 0 sends RPS requests all at once.
package main

import (
	"fmt"
	"io"
	"net/http"
	"os"
	"sort"
	"strconv"
	"sync"
	"time"
)

func main() {
	url := os.Args[1]
	rps, _ := strconv.Atoi(os.Args[2])
	secs, _ := strconv.Atoi(os.Args[3])
	n, gap := rps*secs, time.Duration(0)
	if secs == 0 {
		n = rps
	} else {
		gap = time.Second / time.Duration(rps)
	}
	cl := &http.Client{Timeout: 90 * time.Second, Transport: &http.Transport{MaxIdleConnsPerHost: 200}}
	var mu sync.Mutex
	var wg sync.WaitGroup
	lat := []time.Duration{}
	codes, cache := map[int]int{}, map[string]int{}
	t0 := time.Now()
	for i := 0; i < n; i++ {
		time.Sleep(time.Until(t0.Add(time.Duration(i) * gap)))
		wg.Add(1)
		go func() {
			defer wg.Done()
			s := time.Now()
			code, st := 0, "failed"
			if resp, err := cl.Get(url); err == nil {
				io.Copy(io.Discard, resp.Body)
				resp.Body.Close()
				code, st = resp.StatusCode, resp.Header.Get("X-Cache-Status")
			}
			mu.Lock()
			defer mu.Unlock()
			lat = append(lat, time.Since(s))
			codes[code]++
			cache[st]++
		}()
	}
	wg.Wait()
	sort.Slice(lat, func(a, b int) bool { return lat[a] < lat[b] })
	ms := func(d time.Duration) float64 { return float64(d.Microseconds()) / 1000 }
	fmt.Printf("%d requests in %.1f s: median %.1f ms, slowest %.1f ms, codes %v, cache %v\n",
		n, time.Since(t0).Seconds(), ms(lat[n/2]), ms(lat[n-1]), codes, cache)
}
