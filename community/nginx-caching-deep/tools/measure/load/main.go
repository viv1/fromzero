// load URL N C: N GETs from C workers; prints wall time, requests per second, median and slowest, statuses.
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
	n, _ := strconv.Atoi(os.Args[2])
	c, _ := strconv.Atoi(os.Args[3])
	cl := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: c}}
	jobs := make(chan int)
	lat := make([]time.Duration, n)
	codes := map[int]int{}
	cache := map[string]int{}
	var mu sync.Mutex
	var wg sync.WaitGroup
	t0 := time.Now()
	for i := 0; i < c; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := range jobs {
				s := time.Now()
				resp, err := cl.Get(url)
				if err != nil {
					mu.Lock()
					codes[0]++
					mu.Unlock()
					continue
				}
				io.Copy(io.Discard, resp.Body)
				resp.Body.Close()
				lat[j] = time.Since(s)
				mu.Lock()
				codes[resp.StatusCode]++
				cache[resp.Header.Get("X-Cache-Status")]++
				mu.Unlock()
			}
		}()
	}
	for j := 0; j < n; j++ {
		jobs <- j
	}
	close(jobs)
	wg.Wait()
	wall := time.Since(t0)
	sort.Slice(lat, func(a, b int) bool { return lat[a] < lat[b] })
	fmt.Printf("%d requests, %d at a time: %.2f s, %.0f requests/s, median %.1f ms, slowest %.1f ms, codes %v, cache %v\n",
		n, c, wall.Seconds(), float64(n)/wall.Seconds(), float64(lat[n/2].Microseconds())/1000, float64(lat[n-1].Microseconds())/1000, codes, cache)
}
