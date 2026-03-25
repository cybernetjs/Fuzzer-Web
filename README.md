# Fuzzer Web (Multi-Engine)

Framework modular para fuzzing web profesional orientado a auditorias autorizadas y bug bounty.

## Stack

- Go: fuzzing core, concurrencia, rate control, pattern matching, discovery basico.
- Rust: payload/encoding engine, response analyzer, diff helper.
- Python: input orchestration, smart correlation, anomaly detection, false-positive filter.
- Node.js + Playwright: JS runtime discovery en aplicaciones dinamicas.

## Estructura

- `go-core/`: motor de fuzzing concurrente.
- `rust-engine/`: utilidades de payload/encoding/analisis.
- `python-orchestrator/`: pipeline de ejecucion y reporte.
- `node-js-engine/`: crawling JS controlado en navegador real.
- `configs/`: configuraciones JSON.
- `wordlists/`: listas de payloads.
- `results/`: salida JSONL y reportes.

## Ejecucion rapida

### 1) Go core directo

```powershell
cd go-core
go run ./cmd/fuzzcore -config ../configs/fuzz.json
```

### 2) Orquestador Python (incluye correlacion/anomalias)

```powershell
cd python-orchestrator
python -m pip install -r requirements.txt
python main.py --project-root .. --config configs/fuzz.json
```

### 2.1) Interfaz grafica (input + resultados en pantalla)

```powershell
cd python-orchestrator
python gui.py
```

Desde la GUI puedes:

- Cargar target, wordlist, concurrencia, rate limit, regex y status.
- Ejecutar fuzzing sin terminal (boton Iniciar Fuzzing).
- Ver resultados en tabla (payload, status, size, timing, matched, URL).
- Ver resumen, distribucion de estados y anomalias detectadas.

### 3) Motor Rust (helpers)

```powershell
cd rust-engine
cargo run -- mutate --input "../admin"
cargo run -- encode --mode url --input "../admin"
cargo run -- diff --left "ok" --right "error"
```

### 4) Discovery JS con Playwright

```powershell
cd node-js-engine
npm install
npm run crawl -- https://example.com
```

## Ejecucion con Docker (portable)

Para correr en cualquier PC con Docker, sin instalar Go/Python localmente.

### Opcion A: docker compose (recomendada)

```powershell
docker compose build
docker compose run --rm -e TARGET_URL="https://example.com" fuzzer-web
```

Con extensiones personalizadas:

```powershell
docker compose run --rm \
	-e TARGET_URL="https://example.com" \
	-e EXTENSIONS="php,aspx,jsp,env,bak" \
	fuzzer-web
```

### Variables principales

- `TARGET_URL` (requerida): objetivo base. Si no incluye `FUZZ`, se agrega `/FUZZ` automaticamente.
- `WORDLIST_PATH` (opcional): default `/app/wordlists/common.txt`.
- `EXTENSIONS` (opcional): CSV. Si vacio, usa lista completa por defecto.

Opcionales de rendimiento:

- `CONCURRENCY` (default `30`)
- `RATE_PER_SECOND` (default `40`)
- `TIMEOUT_SECONDS` (default `10`)

### Salida Docker

- `results/fuzz_results.jsonl`
- `results/fuzz_results.report.json`
- `results/runtime_wordlist.txt`

> Nota: la GUI Tkinter no se ejecuta dentro del contenedor por defecto. Docker se usa para ejecucion headless/portable del escaneo.

## Notas de seguridad

- Usar solo con autorizacion explicita del propietario del objetivo.
- Respetar rate limits y alcance definido en politica de bug bounty.
- El modulo JS usa un user-agent de auditoria identificable.

## Roadmap sugerido

- Integracion Go <-> Rust por gRPC para centralizar HTTP engine en Rust.
- Proxy manager SOCKS5 con rotacion por pool y health-check.
- Session handler avanzado (cookies jar, CSRF token refresh, multi-auth).
- Stateful fuzzing con maquinas de estado y replay de sesiones.
- Baseline + diff engine de plantillas para reducir falsos positivos.
