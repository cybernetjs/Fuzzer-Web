#!/bin/sh
set -eu

cd /app
exec python3 python-orchestrator/docker_main.py
