package fuzzer

import "time"

type Config struct {
	TargetURL           string            `json:"target_url"`
	Method              string            `json:"method"`
	Headers             map[string]string `json:"headers"`
	Concurrency         int               `json:"concurrency"`
	RatePerSecond       int               `json:"rate_per_second"`
	TimeoutSeconds      int               `json:"timeout_seconds"`
	WordlistPath        string            `json:"wordlist_path"`
	MatchStatus         []int             `json:"match_status"`
	MatchRegex          []string          `json:"match_regex"`
	OutputPath          string            `json:"output_path"`
	FollowRedirects     bool              `json:"follow_redirects"`
	Proxy               string            `json:"proxy"`
	MaxBodyBytes        int64             `json:"max_body_bytes"`
	IncludeResponseBody bool              `json:"include_response_body"`
}

type Result struct {
	Payload       string        `json:"payload"`
	URL           string        `json:"url"`
	Status        int           `json:"status"`
	Size          int           `json:"size"`
	DurationMS    int64         `json:"duration_ms"`
	Matched       bool          `json:"matched"`
	MatchedBy     []string      `json:"matched_by,omitempty"`
	Error         string        `json:"error,omitempty"`
	Timestamp     time.Time     `json:"timestamp"`
	ResponseBody  string        `json:"response_body,omitempty"`
	ResponseTitle string        `json:"response_title,omitempty"`
}
