mod analyzer;
mod encoding;
mod payload;

use clap::{Parser, Subcommand};
use serde_json::json;

#[derive(Parser)]
#[command(name = "rust-engine")]
#[command(about = "Payload/encoding/response analysis helpers", long_about = None)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    Encode {
        #[arg(long)]
        mode: String,
        #[arg(long)]
        input: String,
    },
    Mutate {
        #[arg(long)]
        input: String,
    },
    Analyze {
        #[arg(long)]
        status: u16,
        #[arg(long)]
        body: String,
    },
    Diff {
        #[arg(long)]
        left: String,
        #[arg(long)]
        right: String,
    },
}

fn main() {
    let cli = Cli::parse();

    match cli.command {
        Commands::Encode { mode, input } => {
            let value = match mode.as_str() {
                "url" => encoding::url_encode(&input),
                "base64" => encoding::b64_encode(&input),
                "unicode" => encoding::unicode_escape(&input),
                _ => {
                    eprintln!("unsupported mode: {mode}");
                    std::process::exit(1);
                }
            };
            println!("{value}");
        }
        Commands::Mutate { input } => {
            let m = payload::mutate(&input);
            println!("{}", serde_json::to_string_pretty(&m).unwrap_or_else(|_| "[]".to_string()));
        }
        Commands::Analyze { status, body } => {
            let summary = analyzer::summarize(status, &body);
            println!(
                "{}",
                serde_json::to_string_pretty(&summary).unwrap_or_else(|_| "{}".to_string())
            );
        }
        Commands::Diff { left, right } => {
            let ratio = analyzer::diff_ratio(&left, &right);
            println!(
                "{}",
                serde_json::to_string_pretty(&json!({ "diff_ratio": ratio }))
                    .unwrap_or_else(|_| "{}".to_string())
            );
        }
    }
}
