package ratelimit

import (
	"context"
	"time"
)

type Limiter struct {
	tokens <-chan time.Time
}

func New(ratePerSecond int) *Limiter {
	if ratePerSecond <= 0 {
		return &Limiter{tokens: nil}
	}
	interval := time.Second / time.Duration(ratePerSecond)
	ticker := time.NewTicker(interval)
	return &Limiter{tokens: ticker.C}
}

func (l *Limiter) Wait(ctx context.Context) error {
	if l == nil || l.tokens == nil {
		return nil
	}
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-l.tokens:
		return nil
	}
}
