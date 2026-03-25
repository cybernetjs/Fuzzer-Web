from __future__ import annotations

import json
import threading
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from orchestrator.runner import run_pipeline


DEFAULT_ALL_EXTENSIONS = [
    "php",
    "asp",
    "aspx",
    "jsp",
    "js",
    "json",
    "txt",
    "xml",
    "bak",
    "old",
    "zip",
    "tar.gz",
    "sql",
    "env",
    "yml",
    "yaml",
]


class FuzzerGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Fuzzer Web - Control Panel")
        self.geometry("1180x760")
        self.minsize(1040, 680)
        self.configure(bg="#060b12")

        # Darken dropdown popups to avoid default bright list colors on Windows.
        self.option_add("*TCombobox*Listbox.background", "#0b1320")
        self.option_add("*TCombobox*Listbox.foreground", "#d9ebff")
        self.option_add("*TCombobox*Listbox.selectBackground", "#1d416b")
        self.option_add("*TCombobox*Listbox.selectForeground", "#f3f9ff")

        self.palette = {
            "bg": "#060b12",
            "panel": "#0b1320",
            "panel_alt": "#111d2d",
            "line": "#28415f",
            "accent": "#4caeff",
            "accent_soft": "#2f89db",
            "text": "#deeeff",
            "muted": "#93b1d1",
            "warn": "#ffd166",
            "danger": "#ff5f6d",
        }

        self.project_root = (Path(__file__).resolve().parent / "..").resolve()
        self.config_path = self.project_root / "configs" / "fuzz_gui.json"

        self.target_var = tk.StringVar(value="https://example.com")
        self.wordlist_var = tk.StringVar(value=str((self.project_root / "wordlists" / "common.txt").resolve()))
        self.extensions_var = tk.StringVar(value="")
        self.output_path = "results/fuzz_results.jsonl"
        self.runtime_wordlist_path = self.project_root / "results" / "runtime_wordlist.txt"
        self.is_running = False
        self.progress_job: str | None = None

        self._configure_theme()

        self._build_ui()

    def _configure_theme(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("Hacker.TFrame", background=self.palette["bg"])
        style.configure(
            "Hacker.Card.TFrame",
            background=self.palette["panel"],
            borderwidth=0,
            relief="flat",
        )
        style.configure(
            "Hacker.TLabelframe",
            background=self.palette["panel"],
            bordercolor=self.palette["panel"],
            borderwidth=0,
            relief="flat",
        )
        style.configure(
            "Hacker.TLabelframe.Label",
            background=self.palette["panel"],
            foreground=self.palette["accent"],
            font=("Consolas", 10, "bold"),
        )
        style.configure(
            "Hacker.TLabel",
            background=self.palette["panel"],
            foreground=self.palette["text"],
            font=("Consolas", 10),
        )
        style.configure(
            "Hacker.Muted.TLabel",
            background=self.palette["bg"],
            foreground=self.palette["muted"],
            font=("Consolas", 10),
        )
        style.configure(
            "Title.TLabel",
            background=self.palette["bg"],
            foreground=self.palette["accent"],
            font=("Consolas", 18, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=self.palette["bg"],
            foreground=self.palette["muted"],
            font=("Consolas", 10),
        )
        style.configure(
            "Hacker.TButton",
            font=("Consolas", 10, "bold"),
            foreground="#041120",
            background=self.palette["accent"],
            bordercolor=self.palette["accent_soft"],
            borderwidth=0,
            lightcolor=self.palette["accent_soft"],
            darkcolor=self.palette["accent_soft"],
            focuscolor=self.palette["panel"],
            relief="flat",
            padding=(12, 9),
        )
        style.map(
            "Hacker.TButton",
            foreground=[("disabled", "#3d5269"), ("active", "#041120")],
            background=[("disabled", "#1b2a3d"), ("active", "#70beff")],
        )
        style.configure(
            "Hacker.Secondary.TButton",
            font=("Consolas", 10, "bold"),
            foreground=self.palette["text"],
            background="#1d4876",
            bordercolor="#1d4876",
            borderwidth=0,
            lightcolor="#1d4876",
            darkcolor="#1d4876",
            focuscolor=self.palette["panel"],
            relief="flat",
            padding=(12, 9),
        )
        style.map(
            "Hacker.Secondary.TButton",
            foreground=[("active", "#ebf5ff")],
            background=[("active", "#2b639d")],
        )
        style.configure(
            "Hacker.TEntry",
            fieldbackground="#091321",
            foreground=self.palette["accent"],
            insertcolor=self.palette["accent"],
            bordercolor=self.palette["line"],
            lightcolor=self.palette["line"],
            darkcolor=self.palette["line"],
            focuscolor=self.palette["panel"],
            borderwidth=0,
            relief="flat",
            padding=6,
        )
        style.configure(
            "Hacker.TCombobox",
            fieldbackground="#091321",
            foreground=self.palette["accent"],
            arrowcolor=self.palette["accent"],
            bordercolor=self.palette["line"],
            lightcolor=self.palette["line"],
            darkcolor=self.palette["line"],
            focuscolor=self.palette["panel"],
            borderwidth=0,
            relief="flat",
            padding=5,
        )
        style.map(
            "Hacker.TCombobox",
            fieldbackground=[("readonly", "#091321")],
            foreground=[("readonly", self.palette["accent"])],
            selectbackground=[("readonly", "#10243d")],
            selectforeground=[("readonly", self.palette["accent"])],
        )
        style.configure(
            "Hacker.TCheckbutton",
            background=self.palette["panel"],
            foreground=self.palette["text"],
            font=("Consolas", 10),
        )
        style.map("Hacker.TCheckbutton", foreground=[("active", self.palette["accent"])])

        style.configure(
            "Hacker.Treeview",
            background="#091321",
            foreground=self.palette["text"],
            fieldbackground="#091321",
            bordercolor=self.palette["line"],
            borderwidth=0,
            relief="flat",
            rowheight=24,
            font=("Consolas", 10),
        )
        # Remove native border element that can appear as a white frame on Windows.
        style.layout("Hacker.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure(
            "Hacker.Treeview.Heading",
            background="#14304f",
            foreground=self.palette["accent"],
            font=("Consolas", 10, "bold"),
            borderwidth=0,
            relief="flat",
        )
        style.map(
            "Hacker.Treeview.Heading",
            background=[("active", "#14304f"), ("!active", "#14304f")],
            foreground=[("active", self.palette["accent"]), ("!active", self.palette["accent"])],
            relief=[("active", "flat"), ("!active", "flat")],
        )
        style.map(
            "Hacker.Treeview",
            background=[("selected", "#21466f")],
            foreground=[("selected", "#eef6ff")],
        )

        style.configure(
            "Hacker.Vertical.TScrollbar",
            background="#17314d",
            troughcolor="#0b1320",
            bordercolor=self.palette["line"],
            arrowcolor=self.palette["accent"],
            darkcolor="#17314d",
            lightcolor="#17314d",
            borderwidth=0,
            relief="flat",
        )
        style.map(
            "Hacker.Vertical.TScrollbar",
            background=[("active", "#21466f")],
        )

        style.configure(
            "Hacker.Horizontal.TProgressbar",
            troughcolor="#10243a",
            background=self.palette["accent"],
            bordercolor="#2d4c72",
            lightcolor=self.palette["accent"],
            darkcolor=self.palette["accent"],
            thickness=12,
        )

        style.configure(
            "Status.Ready.TLabel",
            background="#132740",
            foreground=self.palette["muted"],
            font=("Consolas", 10, "bold"),
            padding=(10, 4),
        )
        style.configure(
            "Status.Run.TLabel",
            background="#18355a",
            foreground=self.palette["accent"],
            font=("Consolas", 10, "bold"),
            padding=(10, 4),
        )
        style.configure(
            "Status.Ok.TLabel",
            background="#1a3a60",
            foreground="#a4d5ff",
            font=("Consolas", 10, "bold"),
            padding=(10, 4),
        )
        style.configure(
            "Status.Error.TLabel",
            background="#3a1b24",
            foreground="#ff9dae",
            font=("Consolas", 10, "bold"),
            padding=(10, 4),
        )

    def _build_ui(self) -> None:
        root = ttk.Frame(self, style="Hacker.TFrame", padding=12)
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        header = ttk.Frame(root, style="Hacker.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="FUZZER WEB", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Auditoria autorizada · Perfil ofensivo controlado · Pipeline multi-engine",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        controls = ttk.LabelFrame(root, text="", style="Hacker.TLabelframe")
        controls.grid(row=1, column=0, sticky="nsew", padx=2, pady=2)
        for i in range(4):
            controls.columnconfigure(i, weight=1)

        ttk.Label(controls, text="URL objetivo", style="Hacker.TLabel").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        ttk.Entry(controls, textvariable=self.target_var, style="Hacker.TEntry").grid(
            row=0, column=1, columnspan=3, sticky="ew", padx=6, pady=6
        )

        ttk.Label(controls, text="Wordlist", style="Hacker.TLabel").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        ttk.Entry(controls, textvariable=self.wordlist_var, style="Hacker.TEntry").grid(
            row=1, column=1, columnspan=2, sticky="ew", padx=6, pady=6
        )
        ttk.Button(controls, text="Seleccionar", command=self._select_wordlist, style="Hacker.Secondary.TButton").grid(
            row=1, column=3, sticky="ew", padx=6, pady=6
        )

        ttk.Label(controls, text="Extensiones a fuzzear (CSV, vacio=todas)", style="Hacker.TLabel").grid(
            row=2, column=0, sticky="w", padx=6, pady=6
        )
        ttk.Entry(controls, textvariable=self.extensions_var, style="Hacker.TEntry").grid(
            row=2, column=1, columnspan=3, sticky="ew", padx=6, pady=6
        )

        actions = ttk.Frame(controls, style="Hacker.Card.TFrame")
        actions.grid(row=3, column=0, columnspan=4, sticky="ew", padx=6, pady=(6, 8))
        actions.columnconfigure(0, weight=0)
        actions.columnconfigure(1, weight=0)
        actions.columnconfigure(2, weight=0)
        actions.columnconfigure(3, weight=0)
        actions.columnconfigure(4, weight=1)
        self.run_button = ttk.Button(actions, text="Iniciar Fuzzing", command=self._run_scan, style="Hacker.TButton")
        self.run_button.grid(row=0, column=0, sticky="w", padx=8, pady=8)
        self.clear_button = ttk.Button(actions, text="Limpiar", command=self._clear_visual_state, style="Hacker.Secondary.TButton")
        self.clear_button.grid(row=0, column=1, sticky="w", padx=(0, 8), pady=8)
        self.status_label = ttk.Label(actions, text="LISTO", style="Status.Ready.TLabel")
        self.status_label.grid(row=0, column=2, sticky="w", padx=(0, 8), pady=8)
        self.progress = ttk.Progressbar(actions, mode="determinate", maximum=100, value=0, style="Hacker.Horizontal.TProgressbar")
        self.progress.grid(row=0, column=3, sticky="ew", padx=(0, 8), pady=8)
        self.progress.grid_remove()

        output = ttk.Frame(root, style="Hacker.TFrame")
        output.grid(row=2, column=0, sticky="nsew", padx=2, pady=8)
        output.columnconfigure(0, weight=1)
        output.columnconfigure(1, weight=1)
        output.rowconfigure(0, weight=1)

        result_frame = ttk.LabelFrame(output, text="SALIDA: RESULTADOS EN TIEMPO REAL", style="Hacker.TLabelframe")
        result_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)

        self.result_tree = ttk.Treeview(
            result_frame,
            columns=("payload", "status", "size", "duration", "matched", "url"),
            show="headings",
            height=12,
            style="Hacker.Treeview",
        )
        headers = {
            "payload": "Payload",
            "status": "Status",
            "size": "Size",
            "duration": "Duration(ms)",
            "matched": "Matched",
            "url": "URL",
        }
        widths = {
            "payload": 140,
            "status": 80,
            "size": 90,
            "duration": 110,
            "matched": 90,
            "url": 620,
        }
        for key in headers:
            self.result_tree.heading(key, text=headers[key])
            self.result_tree.column(key, width=widths[key], anchor=tk.W)

        yscroll = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.result_tree.yview, style="Hacker.Vertical.TScrollbar")
        self.result_tree.configure(yscrollcommand=yscroll.set)
        self.result_tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        self.result_tree.tag_configure("matched", foreground="#9ed2ff")
        self.result_tree.tag_configure("miss", foreground="#aec1d4")
        self.result_tree.tag_configure("error", foreground="#ff9dae")
        self.result_tree.insert(
            "",
            tk.END,
            values=("--", "--", "--", "--", "--", "Esperando ejecucion..."),
            tags=("miss",),
        )

        report_frame = ttk.LabelFrame(output, text="SALIDA: RESUMEN Y ANOMALIAS", style="Hacker.TLabelframe")
        report_frame.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        report_frame.columnconfigure(0, weight=1)
        report_frame.rowconfigure(0, weight=1)
        self.report_text = tk.Text(
            report_frame,
            wrap="word",
            height=12,
            bg="#091321",
            fg=self.palette["accent"],
            insertbackground=self.palette["accent"],
            selectbackground="#21466f",
            selectforeground="#eef6ff",
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            highlightbackground=self.palette["line"],
            highlightcolor=self.palette["accent_soft"],
            font=("Consolas", 10),
        )
        self.report_text.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        self.report_text.insert(
            "1.0",
            "Panel de salida listo.\n"
            "1) Configura URL objetivo, wordlist y extensiones.\n"
            "2) Presiona Iniciar Fuzzing para ver resultados aqui.",
        )

    def _set_status(self, text: str, mode: str) -> None:
        styles = {
            "ready": "Status.Ready.TLabel",
            "run": "Status.Run.TLabel",
            "ok": "Status.Ok.TLabel",
            "error": "Status.Error.TLabel",
        }
        self.status_label.configure(text=text, style=styles.get(mode, "Status.Ready.TLabel"))

    def _clear_visual_state(self) -> None:
        self._stop_progress()
        self.report_text.delete("1.0", tk.END)
        self._clear_results()
        self.result_tree.insert(
            "",
            tk.END,
            values=("--", "--", "--", "--", "--", "Esperando ejecucion..."),
            tags=("miss",),
        )
        self.report_text.insert(
            "1.0",
            "Panel limpiado.\n"
            "Vuelve a ejecutar fuzzing para generar resultados.",
        )
        self._set_status("LIMPIO", "ready")

    def _select_wordlist(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Selecciona una wordlist",
            initialdir=str((self.project_root / "wordlists").resolve()),
        )
        if file_path:
            self.wordlist_var.set(file_path)

    def _build_config(self) -> dict:
        target = self.target_var.get().strip().rstrip("/")
        if not target:
            raise ValueError("URL objetivo es requerida")
        if "FUZZ" not in target:
            target = f"{target}/FUZZ"

        wordlist_path = Path(self.wordlist_var.get().strip())
        if not wordlist_path.exists():
            raise ValueError("La wordlist no existe")

        extensions = self._parse_extensions(self.extensions_var.get())
        expanded_wordlist = self._build_runtime_wordlist(wordlist_path, extensions)

        return {
            "target_url": target,
            "method": "GET",
            "headers": {
                "User-Agent": "FuzzerWebGUI/0.1 (authorized-security-testing)",
                "Accept": "*/*",
            },
            "concurrency": 30,
            "rate_per_second": 40,
            "timeout_seconds": 10,
            "wordlist_path": str(expanded_wordlist),
            "match_status": [200, 204, 301, 302, 401, 403],
            "match_regex": ["admin", "token", "debug", "sql", "exception"],
            "output_path": str((self.project_root / self.output_path).resolve()),
            "follow_redirects": False,
            "proxy": "",
            "max_body_bytes": 1048576,
            "include_response_body": False,
        }

    def _parse_extensions(self, raw: str) -> list[str]:
        items = [item.strip().lstrip(".") for item in raw.split(",") if item.strip()]
        if not items:
            return DEFAULT_ALL_EXTENSIONS
        # Keep order while removing duplicates.
        dedup: list[str] = []
        seen: set[str] = set()
        for item in items:
            if item not in seen:
                seen.add(item)
                dedup.append(item)
        return dedup

    def _build_runtime_wordlist(self, wordlist_path: Path, extensions: list[str]) -> Path:
        base_entries: list[str] = []
        with wordlist_path.open("r", encoding="utf-8") as f:
            for line in f:
                value = line.strip()
                if not value or value.startswith("#"):
                    continue
                base_entries.append(value)

        expanded: list[str] = []
        seen: set[str] = set()
        for entry in base_entries:
            variants = [entry]
            if not entry.endswith("/"):
                for ext in extensions:
                    variants.append(f"{entry}.{ext}")
            for variant in variants:
                if variant not in seen:
                    seen.add(variant)
                    expanded.append(variant)

        self.runtime_wordlist_path.parent.mkdir(parents=True, exist_ok=True)
        with self.runtime_wordlist_path.open("w", encoding="utf-8") as f:
            f.write("\n".join(expanded) + "\n")

        return self.runtime_wordlist_path

    def _run_scan(self) -> None:
        if self.is_running:
            return

        try:
            config = self._build_config()
        except Exception as exc:
            messagebox.showerror("Configuracion invalida", str(exc))
            return

        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with self.config_path.open("w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

        self.is_running = True
        self.run_button.configure(state=tk.DISABLED)
        self.clear_button.configure(state=tk.DISABLED)
        self._start_progress()
        self._set_status("EJECUTANDO", "run")
        self.report_text.delete("1.0", tk.END)
        self._clear_results()

        thread = threading.Thread(target=self._run_pipeline_thread, daemon=True)
        thread.start()

    def _run_pipeline_thread(self) -> None:
        try:
            result = run_pipeline(self.project_root, self.config_path)
            if not isinstance(result, dict):
                raise ValueError("El pipeline no devolvio un resultado valido")
            self.after(0, lambda r=result: self._on_pipeline_success(r))
        except BaseException as exc:
            trace_text = traceback.format_exc()
            self.after(0, lambda e=exc, t=trace_text: self._on_pipeline_error(e, t))

    def _on_pipeline_success(self, result: dict) -> None:
        report_path = Path(result["report"])
        results_path = Path(result["results"])
        report = result["summary"]

        self._load_results(results_path)
        self._show_report(report, report_path)

        self._stop_progress(complete=True)
        self._set_status("FINALIZADO", "ok")
        self.run_button.configure(state=tk.NORMAL)
        self.clear_button.configure(state=tk.NORMAL)
        self.is_running = False

    def _on_pipeline_error(self, exc: Exception, trace_text: str = "") -> None:
        self._stop_progress()
        self._set_status("ERROR", "error")
        self.run_button.configure(state=tk.NORMAL)
        self.clear_button.configure(state=tk.NORMAL)
        self.is_running = False
        err_text = str(exc).strip() if exc is not None else ""
        if not err_text or err_text.lower() == "none":
            err_text = f"{type(exc).__name__}: {repr(exc)}"
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert(
            "1.0",
            "Fallo la ejecucion.\n"
            f"Error: {err_text}\n\n"
            "Trace:\n"
            f"{trace_text}",
        )
        messagebox.showerror("Error en ejecucion", err_text)

    def _clear_results(self) -> None:
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)

    def _load_results(self, results_path: Path) -> None:
        if not results_path.exists():
            return

        with results_path.open("r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue

                self.result_tree.insert(
                    "",
                    tk.END,
                    values=(
                        row.get("payload", ""),
                        row.get("status", ""),
                        row.get("size", ""),
                        row.get("duration_ms", ""),
                        "yes" if row.get("matched") else "no",
                        row.get("url", ""),
                    ),
                    tags=(
                        "error"
                        if row.get("error")
                        else "matched"
                        if row.get("matched")
                        else "miss"
                    ),
                )

    def _show_report(self, report: dict, report_path: Path) -> None:
        total = report.get("total", 0)
        matched = report.get("matched", 0)
        status_dist = report.get("status_distribution", {})
        top_titles = report.get("top_titles", [])
        anomalies = report.get("anomalies", [])

        lines = [
            "==== OPERACION FINALIZADA ====",
            f"Reporte: {report_path}",
            f"Total requests: {total}",
            f"Matched: {matched}",
            "",
            "Status distribution:",
        ]
        for key, value in status_dist.items():
            lines.append(f"  - {key}: {value}")

        lines.append("")
        lines.append("Top titles:")
        for title, count in top_titles:
            lines.append(f"  - {title}: {count}")

        lines.append("")
        lines.append(f"Anomalias detectadas: {len(anomalies)}")
        for row in anomalies[:20]:
            lines.append(
                f"  - payload={row.get('payload', '')} status={row.get('status', '')} "
                f"size={row.get('size', '')} ms={row.get('duration_ms', '')} "
                f"score={row.get('anomaly_score', '')}"
            )

        self.report_text.insert("1.0", "\n".join(lines))

    def _start_progress(self) -> None:
        self.progress.grid()
        self.progress.configure(value=0)
        self._tick_progress()

    def _tick_progress(self) -> None:
        value = float(self.progress["value"])
        value = value + 2
        if value >= 96:
            value = 20
        self.progress.configure(value=value)
        self.progress_job = self.after(90, self._tick_progress)

    def _stop_progress(self, complete: bool = False) -> None:
        if self.progress_job is not None:
            self.after_cancel(self.progress_job)
            self.progress_job = None
        self.progress.configure(value=100 if complete else 0)
        self.progress.grid_remove()


def main() -> None:
    app = FuzzerGUI()
    app.mainloop()


if __name__ == "__main__":
    main()