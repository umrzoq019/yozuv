//! Saving converted files: the web view cannot download, so the page sends the bytes here and they
//! go to the Downloads folder. An existing file is never overwritten.

use std::fs::OpenOptions;
use std::io::Write;
use std::path::{Path, PathBuf};
use tauri::ipc::{InvokeBody, Request};
use tauri::Manager;

/// The bare file name the page asked for, decoded from its header; no folders, nothing hidden.
fn safe_name(encoded: &str) -> String {
    let bytes = encoded.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        let hex = (bytes[i] == b'%').then(|| encoded.get(i + 1..i + 3).and_then(|h| u8::from_str_radix(h, 16).ok())).flatten();
        match hex {
            Some(b) => { out.push(b); i += 3; }
            None => { out.push(bytes[i]); i += 1; }
        }
    }
    let name: String = String::from_utf8_lossy(&out).chars()
        .map(|c| if c.is_control() || "/\\:*?\"<>|".contains(c) { '_' } else { c })
        .collect();
    let name = name.trim_matches(|c| c == '.' || c == ' ');
    if name.is_empty() { "yozuv.txt".to_string() } else { name.to_string() }
}

/// Write to `dir/name`, or `dir/name (2)`, `(3)`… if it is taken.
fn write_new(dir: &Path, name: &str, data: &[u8]) -> std::io::Result<PathBuf> {
    let (stem, ext) = match name.rfind('.') { Some(i) => name.split_at(i), None => (name, "") };
    for n in 1..1000 {
        let path = dir.join(if n == 1 { name.to_string() } else { format!("{stem} ({n}){ext}") });
        match OpenOptions::new().write(true).create_new(true).open(&path) {
            Ok(mut f) => return f.write_all(data).map(|_| path),
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        }
    }
    Err(std::io::ErrorKind::AlreadyExists.into())
}

#[tauri::command]
pub fn save_file(app: tauri::AppHandle, request: Request<'_>) -> Result<String, String> {
    let InvokeBody::Raw(data) = request.body() else { return Err("no file data".to_string()); };
    let name = safe_name(request.headers().get("name").and_then(|h| h.to_str().ok()).unwrap_or(""));
    // Linux without XDG user folders has no "download dir": use ~/Downloads there
    let dir = app.path().download_dir()
        .or_else(|_| app.path().home_dir().map(|h| h.join("Downloads")))
        .map_err(|e| e.to_string())?;
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    write_new(&dir, &name, data).map(|p| p.display().to_string()).map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_stay_inside_the_folder() {
        assert_eq!(safe_name("..%2F..%2Fetc%2Fpasswd"), "_.._etc_passwd");
        assert_eq!(safe_name("o%CA%BBzbek.docx"), "o\u{02bb}zbek.docx");
        assert_eq!(safe_name(""), "yozuv.txt");
    }

    #[test]
    fn a_taken_name_gets_a_number() {
        let dir = std::env::temp_dir().join(format!("yozuv-test-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        assert!(write_new(&dir, "a.txt", b"1").unwrap().ends_with("a.txt"));
        assert!(write_new(&dir, "a.txt", b"2").unwrap().ends_with("a (2).txt"));
        std::fs::remove_dir_all(dir).unwrap();
    }
}
