package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"syscall"

	"fuzzcore/internal/fuzzer"
)

func main() {
	configPath := flag.String("config", "../configs/fuzz.json", "path to json config")
	flag.Parse()

	cfgFile, err := os.Open(*configPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "error opening config: %v\n", err)
		os.Exit(1)
	}
	defer cfgFile.Close()

	var cfg fuzzer.Config
	if err := json.NewDecoder(cfgFile).Decode(&cfg); err != nil {
		fmt.Fprintf(os.Stderr, "error parsing config: %v\n", err)
		os.Exit(1)
	}

	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()

	if err := fuzzer.Run(ctx, cfg); err != nil {
		fmt.Fprintf(os.Stderr, "fuzzing failed: %v\n", err)
		os.Exit(1)
	}

	fmt.Println("fuzzing completed")
}
