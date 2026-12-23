# engineering-notes — Route 0 排障与双引擎细节（条件加载）

> 未读数异常、发送限制、ghost-row、双引擎字段对不上时读本文件。
> 日常命令速查见 `SKILL.md`「Route 0 读取面」。

### 工程细节（排障时看）

- `imsg` 读取走 SQLite 只读模式，`watch` 监听 DB/WAL 文件系统事件（macOS 丢事件或轮转 sidecar 时自动 polling 兜底）。`imsg` 的 IMCore bridge 子命令（`launch` / `tapback` / `edit` / `unsend` / `watch --bb-events`）需要 SIP-off dylib 注入，本 skill 不用。
- **未读 frontier 语义**：`unread_count` = 入站且未在任何设备读过；任何设备打开会话即推进 frontier 使未读归零。
- **Tahoe ghost-row**：macOS 26 上 AppleScript 报成功但落空 SMS 行的 bug，`imsg` 自动检测并在输出里给出诊断——看到 ghost-row 字样按“结果不确定”处理，不重试。
- **SMS 发送前提**：iPhone 开启 Text Message Forwarding；多号码共享 Apple ID 时 AppleScript `send` 无 `--from` 参数，不能强制选发送号码——需要选号时如实告知用户，由用户在 Messages 设置中更改默认号码。
- `messages_db.py` 保留的用途：`date_edited` / `date_delivered` 字段、按 `chat.guid` 或精确显示名读取（`imsg history` 仅支持 `--chat-id <rowid>`）、放行表 `allowlist` 管理、FTS 探测细节、`check` 自检。日期换算、tapback 2000–2006/3000–3006 重放与 WAL 只读打开细节见脚本内注释。

