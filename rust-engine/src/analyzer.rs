use serde::Serialize;
use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};

#[derive(Debug, Serialize)]
pub struct ResponseSummary {
    pub status: u16,
    pub size: usize,
    pub body_hash: u64,
}

pub fn summarize(status: u16, body: &str) -> ResponseSummary {
    let mut hasher = DefaultHasher::new();
    body.hash(&mut hasher);
    ResponseSummary {
        status,
        size: body.len(),
        body_hash: hasher.finish(),
    }
}

pub fn diff_ratio(a: &str, b: &str) -> f64 {
    if a.is_empty() && b.is_empty() {
        return 0.0;
    }

    let max_len = a.len().max(b.len()) as f64;
    let same_prefix = a
        .chars()
        .zip(b.chars())
        .take_while(|(ca, cb)| ca == cb)
        .count() as f64;

    1.0 - (same_prefix / max_len)
}
