package fuzzer

import (
	"bufio"
	"context"
	"crypto/tls"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strings"
	"sync"
	"time"

	"fuzzcore/internal/ratelimit"
	"fuzzcore/internal/wordlist"
)

func Run(ctx context.Context, cfg Config) error {
	if cfg.TargetURL == "" || !strings.Contains(cfg.TargetURL, "FUZZ") {
		return fmt.Errorf("target_url must contain FUZZ placeholder")
	}
	if cfg.WordlistPath == "" {
		return fmt.Errorf("wordlist_path is required")
	}
	if cfg.Concurrency <= 0 {
		cfg.Concurrency = 20
	}
	if cfg.TimeoutSeconds <= 0 {
		cfg.TimeoutSeconds = 10
	}
	if cfg.Method == "" {
		cfg.Method = http.MethodGet
	}
	if cfg.MaxBodyBytes <= 0 {
		cfg.MaxBodyBytes = 1024 * 1024
	}
	if cfg.OutputPath == "" {
		cfg.OutputPath = "../results/results.jsonl"
	}

	regexList, err := compileRegex(cfg.MatchRegex)
	if err != nil {
		return err
	}

	client, err := buildClient(cfg)
	if err != nil {
		return err
	}

	outFile, err := os.Create(cfg.OutputPath)
	if err != nil {
		return fmt.Errorf("creating output file: %w", err)
	}
	defer outFile.Close()

	writer := bufio.NewWriter(outFile)
	defer writer.Flush()

	limiter := ratelimit.New(cfg.RatePerSecond)
	payloadCh, errCh := wordlist.Stream(cfg.WordlistPath)
	resultCh := make(chan Result, cfg.Concurrency*2)

	var wg sync.WaitGroup
	for i := 0; i < cfg.Concurrency; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for payload := range payloadCh {
				if waitErr := limiter.Wait(ctx); waitErr != nil {
					resultCh <- Result{Payload: payload, Error: waitErr.Error(), Timestamp: time.Now().UTC()}
					continue
				}
				resultCh <- executeRequest(ctx, client, cfg, regexList, payload)
			}
		}()
	}

	go func() {
		wg.Wait()
		close(resultCh)
	}()

	for res := range resultCh {
		data, marshalErr := json.Marshal(res)
		if marshalErr != nil {
			return fmt.Errorf("marshaling result: %w", marshalErr)
		}
		if _, writeErr := writer.Write(append(data, '\n')); writeErr != nil {
			return fmt.Errorf("writing result: %w", writeErr)
		}
	}

	if streamErr := <-errCh; streamErr != nil {
		return streamErr
	}

	return nil
}

func executeRequest(ctx context.Context, client *http.Client, cfg Config, regexList []*regexp.Regexp, payload string) Result {
	requestURL := strings.ReplaceAll(cfg.TargetURL, "FUZZ", url.QueryEscape(payload))
	start := time.Now()

	req, err := http.NewRequestWithContext(ctx, cfg.Method, requestURL, nil)
	if err != nil {
		return Result{Payload: payload, URL: requestURL, Error: err.Error(), Timestamp: time.Now().UTC()}
	}

	for k, v := range cfg.Headers {
		req.Header.Set(k, v)
	}

	resp, err := client.Do(req)
	if err != nil {
		return Result{Payload: payload, URL: requestURL, Error: err.Error(), Timestamp: time.Now().UTC()}
	}
	defer resp.Body.Close()

	limited := io.LimitReader(resp.Body, cfg.MaxBodyBytes)
	body, _ := io.ReadAll(limited)
	bodyText := string(body)
	matched, matchedBy := isMatch(resp.StatusCode, bodyText, cfg.MatchStatus, regexList)

	result := Result{
		Payload:    payload,
		URL:        requestURL,
		Status:     resp.StatusCode,
		Size:       len(body),
		DurationMS: time.Since(start).Milliseconds(),
		Matched:    matched,
		MatchedBy:  matchedBy,
		Timestamp:  time.Now().UTC(),
	}
	if cfg.IncludeResponseBody {
		result.ResponseBody = bodyText
	}
	result.ResponseTitle = extractTitle(bodyText)
	return result
}

func compileRegex(patterns []string) ([]*regexp.Regexp, error) {
	compiled := make([]*regexp.Regexp, 0, len(patterns))
	for _, p := range patterns {
		r, err := regexp.Compile(p)
		if err != nil {
			return nil, fmt.Errorf("invalid regex %q: %w", p, err)
		}
		compiled = append(compiled, r)
	}
	return compiled, nil
}

func isMatch(status int, body string, statusList []int, regexList []*regexp.Regexp) (bool, []string) {
	matchedBy := make([]string, 0)
	for _, allowed := range statusList {
		if status == allowed {
			matchedBy = append(matchedBy, fmt.Sprintf("status:%d", status))
			break
		}
	}
	for _, r := range regexList {
		if r.MatchString(body) {
			matchedBy = append(matchedBy, "regex:"+r.String())
		}
	}
	return len(matchedBy) > 0, matchedBy
}

func extractTitle(body string) string {
	re := regexp.MustCompile(`(?is)<title>(.*?)</title>`)
	m := re.FindStringSubmatch(body)
	if len(m) < 2 {
		return ""
	}
	return strings.TrimSpace(m[1])
}

func buildClient(cfg Config) (*http.Client, error) {
	transport := &http.Transport{
		TLSClientConfig: &tls.Config{MinVersion: tls.VersionTLS12},
	}
	if cfg.Proxy != "" {
		proxyURL, err := url.Parse(cfg.Proxy)
		if err != nil {
			return nil, fmt.Errorf("invalid proxy url: %w", err)
		}
		transport.Proxy = http.ProxyURL(proxyURL)
	}

	client := &http.Client{
		Timeout:   time.Duration(cfg.TimeoutSeconds) * time.Second,
		Transport: transport,
	}
	if !cfg.FollowRedirects {
		client.CheckRedirect = func(_ *http.Request, _ []*http.Request) error {
			return http.ErrUseLastResponse
		}
	}
	return client, nil
}
