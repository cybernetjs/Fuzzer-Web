pub fn mutate(seed: &str) -> Vec<String> {
    vec![
        seed.to_string(),
        seed.to_lowercase(),
        seed.to_uppercase(),
        seed.replace(" ", "%20"),
        format!("{}{}", "..;", seed),
        format!("{}{}", seed, "%00"),
    ]
}
