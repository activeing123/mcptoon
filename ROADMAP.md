# mcptoon 产品路线图 & 更新计划

> **唯一权威路线图。所有版本计划以此文件为准。**
> **最后更新**: 2026-11-28
> **当前版本**: v0.8.57 | 3386 passed + 3 skipped | 0 依赖 | Agent Plugins Spec 1.0.0
> **目标**: 让"零配置 + Token 效率"成为轻量 CLI 区间的事实标准
> **版本策略**: 产品上小步维护，**战略重心 = 推广与转化**（2026-08-27 用户定调）

---

## 🧭 战略方向（2026-08-27 重定位，已确认）

> **CLI-first，推广优先于堆功能。**

- 产品护城河已清晰且竞品无法快速复制：99.2% Token 节省（names-only manifest，255 工具合成样本口径；你的真实数看 `mcptoon status`）、
  工具级 Toggle、实时 Watch、零依赖、投毒检测。
- 一切"功能堆叠型"路线（Profile 系统 / 多 IDE 扩展同步 / 企业审计 / K8s）**已否决**，
  详见文末「已否决方向」——重新提议前必须先回答"它如何帮助推广或小白上手"。
- 产品工作只保留两类：**小白爽感增强**（demo / quickstart / 一键安装体验）
  与 **MCP 规范跟进**（保持最新协议兼容是我们的技术信誉来源）。

---

## 📦 发布渠道状态(2026-12-03 更新)

| 渠道 | 状态 | 地址 |
|------|------|------|
| GitHub | ✅ v0.8.44,CI 全绿(2026-12-03 复核) | github.com/activeing123/mcptoon |
| PyPI | ✅ 0.8.44 | pypi.org/project/mcptoon/ |
| MCP Registry | ✅ 每次发版自动发布(`publish-mcp.yml`,OIDC) | registry.modelcontextprotocol.io |
| Glama | ✅ 收录 + 0.8.41 release 已发布(2026-11-26 邮件确认) | glama.ai/mcp/servers/activeing123/mcptoon |
| Homebrew tap | ✅ 自有 tap,每日 auto-bump(宽限 14h) | activeing123/homebrew-mcptoon |
| Scoop | ✅ 自有 bucket,`checkver` 跟随 GitHub release | activeing123/scoop-mcptoon |
| Chocolatey | 🟡 **0.8.42 已上线**(feed 实测 2026-12-03);0.8.44 已于 2026-12-03 推送(feed 回 **HTTP 201**,进审核队列,等 virtualex 虚拟化);包源 `drafts/choco-mcptoon/0.8.44/` | community.chocolatey.org/packages/mcptoon |
| winget | ⛔ 放弃(2026-11-28 用户定:不签微软 CLA、不向微软提交个人身份);PR #480716 = **关闭未合并**(`merged_at` 为空,上游 `manifests/a/activeing123/mcptoon` 404);`release_sync.py` 曾在 2026-12-03 前把它误报成 merged,已修 | — |
| HOL Registry | ✅ owner-verified(2026-10-22);徽章 trust 指标仍未定,先不贴 | hol.org |
| awesome-mcp-servers | 🟡 PR #12910 就绪等合(listed+badge 双条件已满足) | github.com/punkpeye/awesome-mcp-servers/pull/12910 |
| claude-plugins / awesome-mcp-clients | 🟡 #5653 / #283+#290 等审(星数 <500 前不催) | — |
| mcp.so | 👀 爬虫观察中(topics 已布) | — |
| Product Hunt | ✅ 产品页 + 首条 maker 评论(2026-09-02) | producthunt.com/products/mcptoon |
| Dev.to | ✅ 6 篇(最新 2026-09-02 v0.7.2 技能文,ID 4551846) | dev.to/mcptokensaver |
| Hashnode | ✅ 文章已发布(Agent Plugins 篇) | mcptoon.hashnode.dev |
| HN | ⛔ 渠道暂停:账号信誉受限,勿再提交 | — |
| Reddit | ⛔ IP 被封(403),回帖文案已备,解封即发 | r/mcp |

---

## 🗺️ 当前工作流（三阶段漏斗，物料已就绪）

```
阶段一 · 让人停下来        阶段二 · 让人懂           阶段三 · 让人用上
────────────────────   ────────────────────   ────────────────────
插排一图流 hero ✅      长文 ×3（痛点/方案/教程）   quickstart 成就感 ✅
15 秒短视频（脚本✅）    dev.to/Medium 英文母版✅   demo 一键对比 ✅
X/Reddit 一图+一句话     知乎/掘金/公号投放         一键安装脚本 ✅（v0.7.2）
```

- **待执行**：长文润色发布、短视频渲染（hyperframes 可用）、
  「快速上手」独立页（已发布）、渠道分发。
- **推广物料审核流**：全部产物先落本地 → 用户审核 → 批准后才推 GitHub/发布。

---

## 🔧 产品待办（只做两类）

### A. 小白爽感增强（服务推广漏斗）
| # | 项 | 状态 | 备注 |
|---|----|------|------|
| A1 | `mcptoon quickstart` 输出"成就感"改造（找到 N 个工具 → 大字庆祝 + 使用引导） | ✅ v0.7.2 | "🎉 N tools ready across M servers!" + Now you can |
| A2 | `mcptoon demo` 输出小白化（前后对比大数字 + "现在你可以…"） | ✅ v0.7.2 | SAME data X% fewer + Now you can 清单 |
| A3 | 一键安装脚本（install.ps1 / install.sh：检测 Python → 安装 → quickstart） | ✅ v0.7.2 | README 双语已挂一行命令 |
| A4 | 「快速上手」独立页（图 + 三步 + FAQ + 反馈入口） | ✅ 已发布 | `mcptoon.github.io/guides/quickstart/` + `/zh/` |
| A5 | 上下文税计算器（浏览器本地跑的估算页） | ✅ 2026-09-05 | `docs/tools/token-tax/index.html` → mcptoon.github.io/tools/token-tax/ ；`tests/test_calculator.py` 钉住"零网络 + 率值来自 benchmark 工件 + 免责声明不许删" |
| A6 | `python -m mcptoon.bench_tokens`（把复现脚本装进包里） | ✅ 2026-09-29 | 装进包（`src/mcptoon/bench_tokens.py`，`scripts/` 退化为转发壳）；pip 用户无需克隆即可复现 README 那张三格式表；tiktoken 仍可选、缺了打印 `pip install tiktoken`；`tests/test_bench_tokens.py` 8 项钉住 |

### A+. Agent Plugins 生态（v0.7.1 新增，随 v0.7.1 已落地）
| # | 项 | 状态 | 备注 |
|---|----|------|------|
| P1 | Agent Plugins Spec 1.0.0 全支持（scan/install/list/remove） | ✅ v0.7.1 | GitHub Release v0.7.1 |
| P2 | 官方示例插件 `plugin/mcptoon-skills`（connect/authoring/triage 三技能，"吃自己的狗粮"） | ✅ 2026-09-01 | scan ✅ install ✅ serve 桥接 ✅ |
| P3 | 插件目录页 / `plugin install` 从 URL/zip 直装 | ✅ 已发布 | `plugin install <dir|zip|url>`；`mcptoon.github.io/plugins/` + `/zh/` |

### B. MCP 规范跟进（技术信誉）
| # | 项 | 状态 |
|---|----|------|
| B1 | 跟踪官方 SEP（动态工具发现、schema 缩减等），落地则进 0.8.0 | 👀 持续 |
| B2 | 规范新修订发布时 48 小时内兼容性声明（0.7.0 先例：发布当天即适配） | 📌 承诺 |

---

## 📅 版本规划（精简后）

```
v0.7.1  ✅ Agent Plugins Spec 1.0.0（实际发布内容，替代原"小白爽感"计划）
v0.7.2  ✅ A1+A2+A3 小白爽感版 + skills→prompts + 官方插件
v0.8.0  手册页 + 一键安装正式化 + SEP 新规范落地（如有）            — 视规范节奏
后续    仅按"是否帮助推广/上手"准入新功能
```

---

## 📈 竞品动态追踪

| 竞品 | 最新版本 | 最后更新 | 威胁等级 | 备注 |
|------|---------|---------|---------|------|
| mcpm.sh | v2.15.0 | 2026-05-22 | 🟡 中 | 开发停滞（Profile 优势存在但不再迭代）|
| ToolHive | v0.44.0 | 2026-08-18 | 🟡 中 | 企业级，与我们定位不同 |
| mcp-router | 未知 | 2026-08-25 | 🟡 中 | 桌面 GUI，无 CLI |
| mcp-hub | — | 2025-08 | 🟢 低 | 休眠 |

---

## 🏆 独有优势（必须保持）

| 优势 | 竞品现状 | 我们的壁垒 |
|------|---------|-----------|
| 99.2% Token 节省（255 工具合成样本口径） | ToolHive 最高 85% | names-only manifest，竞品做不到 |
| 工具级 Toggle | 竞品仅 Server 级 | 精细控制单个工具开关 |
| 实时 Watch 监听 | 竞品无 | 毫秒级配置同步 |
| 零依赖安装 | mcpm 需 Node / ToolHive 需 Go | `pip install mcptoon` 即用 |
| MCP 规范时效 | 无人当天跟进 | 0.7.0 发布当天适配 2026-07-28 |

---

## 🚫 已否决方向（2026-08-27 用户决策，勿再自动提议）

| 原 milestone | 内容 | 否决理由 |
|--------------|------|---------|
| v0.6.1 计划 | Profile 工作区隔离 | 不服务推广/上手；堆功能 |
| v0.6.2 计划 | 凭证安全存储 | 同上 |
| v0.6.3 计划 | 安装源追踪+更新 | 同上 |
| v0.6.4 计划 | 扩展同步 13+ IDE | 同上 |
| v0.7.0 旧计划 | Tunnel 共享 + TUI | 同上（实际 0.7.0 已改做规范适配）|
| v0.8.0 旧计划 | 语义搜索 + 容器隔离 | 同上 |
| v0.9.0/v1.0.0 | 审计/OTel、RBAC、K8s Operator、Gateway | 企业向，与 CLI-first 冲突 |

*重新提议门槛：必须论证"如何直接提升曝光、转化或小白上手"，且经用户批准。*

---

## 📝 更新日志

### 2026-09-08
- ✅ 0.7.7 热修发版：0.7.6 轮子元数据 0.7.6 但 `mcptoon --version` 打 0.7.5
  （`__init__.py` 硬编码漏改，venv 冒烟测试抓的）；新守卫把四处版本钉在一起。
  发布链踩坑两连：publish/publish-mcp 竞态（两个版本都撞，按预案补推全绿）、
  本机 ALL_PROXY=socks5 弄坏干净 venv（写进 AGENTS.md 仪式）。
- ✅ 0.7.6 双首发：GA 服务端面桥 + 官方 Claude Code 插件（下方两条）。
- ✅ 2026-07-28 GA 服务端面补齐（B2 承诺兑现）：serve 桥无状态优先（initialize 不再必需、
  `_meta` 自描述请求、不支持版本 -32022 拒绝）、`server/discover` RPC、SEP-2549
  CacheableResult（ttlMs/cacheScope，env 可调）、全部普通结果 `resultType: "complete"`；
  19 个新测试，759 passed 全绿。
- ✅ Claude Code 插件包（`claude-code-plugin/` + 根 marketplace.json）：SessionStart
  钩子自动装 CLI、`.mcp.json` 接 serve 桥、SKILL.md 教学、`/mcptoon-setup` 兜底；
  10 个守卫测试钉 schema/口径/Windows 变体。0.7.6 随桥改造合并发版。
- ✅ 官方插件市场竞品核查：291 个插件中压缩/管理类为 0（空位实证），邻近竞品
  squeez/headroom/token-saver 均不占 MCP 管理器位置。

### 2026-09-02
- ✅ Product Hunt 产品页发布 + 首条讨论型评论（config drift 话题切入）
- ✅ Dev.to 第 6 篇：v0.7.2 一行安装 + quickstart 庆祝 + 官方 skills 插件（ID 4551846）
- ✅ MCPCLI GitHub 令牌轮换完成（mcp-cli-agent-v2 最小权限 repo+workflow，旧肥卡删除，本地明文残留清零）
- ✅ 渠道状态表刷新（mcpb #299 仓库已删除，从待审中移除）

### 2026-09-01
- ✅ skills→prompts：serve 把插件 SKILL.md 暴露为 MCP prompts（f7f6381，已入 main，CI 全绿）
- ✅ Glama Dockerfile 构建检查通过（buildSteps=uv pip + CMD `python -m mcptoon serve`）
- ✅ GitHub Topics 15 个布点；目录盘点：mcp.so/PulseMCP 观察中、付费目录不投
- ✅ 官方示例插件 `plugin/mcptoon-skills`（connect/authoring/triage）建好并全链路验证

### 2026-08-30
- ✅ v0.7.0 三渠道同步发布：GitHub main / PyPI（带 mcp-name 标记）/ MCP Registry 官方收录
- ✅ GitHub Actions 12 矩阵全绿；隐私审计通过（95 文件零泄漏，serve.py 内部词清理）
- ✅ servers#4700 政策性关闭 → 官方指路 Registry，已上架（正路打通）
- ✅ 营销物料包完成（本地待审）：插排 hero 双语 SVG + README 首屏改造方案 + 4 篇长文草稿
- ✅ 本路线图按 08-27 战略重写（否决项显式归档）

### 2026-08-29
- ✅ v0.7.0 功能完成：MCP 2026-07-28 规范适配（server/discover 协商、无状态 _meta、
  Mcp-Method/Mcp-Name 头、MRTR requestState 回显、-32022 回退）
- ✅ 21 个新测试（569 总），双语 README 规范矩阵、CHANGELOG

### 2026-08-27
- ✅ 战略重定位（用户决策）：CLI-first，推广优先于堆功能
- ✅ v0.6.1 发布：MCP 2025-06-18 规范兼容（structuredContent / call_tool_full）

### 2026-08-26
- ✅ 竞品深度调研 + 16 维矩阵；v0.6.0 发布（stats/toggle）；dev.to 首文；5 目录收录提交
