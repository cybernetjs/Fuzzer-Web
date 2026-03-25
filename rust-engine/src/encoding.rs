pub fn url_encode(input: &str) -> String {
    urlencoding::encode(input).to_string()
}

pub fn b64_encode(input: &str) -> String {
    use base64::engine::general_purpose::STANDARD;
    use base64::Engine;
    STANDARD.encode(input)
}

pub fn unicode_escape(input: &str) -> String {
    input
        .chars()
        .map(|c| format!("\\u{:04x}", c as u32))
        .collect::<Vec<String>>()
        .join("")
}
