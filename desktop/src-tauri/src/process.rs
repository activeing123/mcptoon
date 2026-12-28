// search-first: skip=调用本机 mcptoon CLI 的薄封装，无外部库
use std::process::Command;

#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

fn run(bin: &str, prefix: &[&str], args: &[&str]) -> std::io::Result<std::process::Output> {
    let mut cmd = Command::new(bin);
    cmd.args(prefix).args(args);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    cmd.output()
}

/// Runs the mcptoon CLI without flashing a console window on Windows.
/// Tries `mcptoon`, then `python -m mcptoon`, then `py -m mcptoon`.
pub fn run_cli(args: &[&str]) -> Result<String, String> {
    let mut attempts: Vec<(String, Vec<String>)> = Vec::new();
    if let Ok(bin) = std::env::var("MCPTOON_BIN") {
        if !bin.trim().is_empty() {
            attempts.push((bin, vec![]));
        }
    }
    attempts.push(("mcptoon".into(), vec![]));
    attempts.push(("python".into(), vec!["-m".into(), "mcptoon".into()]));
    attempts.push(("py".into(), vec!["-m".into(), "mcptoon".into()]));

    let mut last = String::from("未找到 mcptoon 命令");
    for (bin, prefix) in attempts {
        let pref: Vec<&str> = prefix.iter().map(|s| s.as_str()).collect();
        match run(&bin, &pref, args) {
            Ok(out) => {
                let stdout = String::from_utf8_lossy(&out.stdout).trim().to_string();
                let stderr = String::from_utf8_lossy(&out.stderr).trim().to_string();
                if out.status.success() {
                    return Ok(stdout);
                }
                last = if stderr.is_empty() {
                    format!("{bin} 退出码 {:?}", out.status.code())
                } else {
                    stderr
                };
                if last.contains("No module named") {
                    continue;
                }
                return Err(format!("mcptoon 执行失败：{last}"));
            }
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => continue,
            Err(e) => last = format!("{bin}: {e}"),
        }
    }
    Err(last)
}

/// Extracts the first top-level JSON object from mixed CLI output.
pub fn extract_json(text: &str) -> Option<serde_json::Value> {
    let start = text.find('{')?;
    let end = text.rfind('}')?;
    if end < start {
        return None;
    }
    serde_json::from_str(&text[start..=end]).ok()
}
