# mcptoon 桌面面板

右下角常驻的 mcptoon 悬浮面板（Tauri 2 + Rust 后端 + 深色玻璃 UI）。

## 功能

- **实时活动**：读取 `activity.jsonl`，文件变化后 1 秒内刷新最近调用、今日次数/tokens 与失败数。
- **总览**：累计节省 tokens、每轮节省、工具/服务数、技能数，每 12 秒跑 `mcptoon footer-facts --json` 更新。
- **技能管理**：改名（同步目录、SKILL.md frontmatter、usage key、别名引用并重建索引）；删除（移入 `<技能源根>/..\_archive\removed\<stamp>_<slug>`，可恢复）。
- **MCP 服务**：删除前自动备份 `config.json` 到配置目录 `backups\`，删除后提示重启 mcptoon 网关生效。
- **用法**：面板内有“用法”页，说明平时在 agent 里用 `/mcptoon` 查技能、找工具、调 MCP，面板负责看状态/改名/删除；常用命令点右侧图标即可复制。
- **交互**：默认右下角胶囊，点击展开面板；收起箭头回到右下角胶囊；× 只隐藏到托盘；全局快捷键 `Ctrl+Alt+M` 唤起/隐藏；托盘菜单含“显示面板 / 退出面板”。

## 安装

Windows 上 `mcptoon quickstart --yes` 会自动安装并启动面板（开机自启）。也可以手动执行：

```powershell
mcptoon desktop install     # 复制到 %LOCALAPPDATA%\Programs\mcptoon-panel 并启动
mcptoon desktop status      # 查看是否已安装、运行中、开机自启
mcptoon desktop uninstall   # 停掉并删除程序文件与开机启动
```

托盘图标默认收在任务栏右下角「显示隐藏的图标」面板里，名字是“mcptoon · 上下文压缩网关”。

## 构建与运行

```powershell
cd desktop
npm install
npm run build
npx tauri build --no-bundle
.\src-tauri\target\release\mcptoon-panel.exe
```

开发模式：`npm run tauri dev`。

注意：直接把 exe 放在带“低完整性”标签的目录（部分受限环境）里运行时，进程会被降成低权限，托盘图标注册和 WebView2 数据目录写入会被系统拒绝。用 `mcptoon desktop install` 装到 `%LOCALAPPDATA%\Programs\mcptoon-panel` 可避开这个问题。

## 环境变量

- `MCPTOON_HOME` / `MCPTOON_CONFIG_FILE` / `MCPTOON_CACHE_DIR` / `MCPTOON_SKILLS_INDEX` / `MCPTOON_BIN`：与 mcptoon CLI 一致，面板优先读取。
- `WEBVIEW2_USER_DATA_FOLDER`：受限环境里默认数据目录不可写时，指向一个可写目录。

## 测试

```powershell
cd desktop\src-tauri
cargo test
```

覆盖技能改名、删除归档、MCP 删除与备份（在 `target/test-tmp` 隔离目录里跑）。
