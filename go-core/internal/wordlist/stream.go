package wordlist

import (
	"bufio"
	"fmt"
	"os"
	"strings"
)

func Stream(path string) (<-chan string, <-chan error) {
	out := make(chan string)
	errCh := make(chan error, 1)

	go func() {
		defer close(out)
		defer close(errCh)

		f, err := os.Open(path)
		if err != nil {
			errCh <- fmt.Errorf("opening wordlist: %w", err)
			return
		}
		defer f.Close()

		scanner := bufio.NewScanner(f)
		scanner.Buffer(make([]byte, 1024), 1024*1024)
		for scanner.Scan() {
			line := strings.TrimSpace(scanner.Text())
			if line == "" || strings.HasPrefix(line, "#") {
				continue
			}
			out <- line
		}

		if scanErr := scanner.Err(); scanErr != nil {
			errCh <- fmt.Errorf("reading wordlist: %w", scanErr)
		}
	}()

	return out, errCh
}
