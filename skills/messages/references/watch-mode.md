# watch-mode — 实时监视与 Route 0 工程细节（条件加载）

> 搭长驻通知管线（如看门狗或定时任务经 iMessage 发状态通知后确认到达）、被动响应新消息，或排查未读数异常、发送限制、ghost-row、双引擎字段对不上时读本文件；日常命令速查见 `SKILL.md`「Route 0 读取面」。
> `watch` 是读取层，免审批：捕获新消息仅触发读取事件，回复走 `SKILL.md` 边界第 3–6 条的完整发送审批门。

## 实时监视新消息 / tapback

`imsg watch` 监听 `chat.db`/WAL 文件系统事件（丢事件或轮转 sidecar 时自动
polling 兜底），无需 Messages.app 运行：

```bash
# 全库流（NDJSON，长驻进程）
imsg watch --json --reactions --attachments
# 单会话 + 参与者过滤 + 断点续传
imsg watch --chat-id <id> --participants "+1555xxxxxxx" --since-rowid <rowid> --json
# 附件转模型可读缓存（CAF→wav/m4a、GIF 处理，LLM 消费友好）
imsg watch --convert-attachments --json
```

选项：`--debounce 250ms`（事件去抖）、`--start`/`--end`（ISO8601 时间窗）、
`--reactions`（tapback add/remove 事件入流）、`--since-rowid`（从某行之后
开始，天然断点续传）。

**典型用法**：
- **通知管线到达确认**（如看门狗或定时任务经 iMessage 发的状态通知）：tmux
  长驻 `imsg watch --chat-id <id> --json >> ~/.config/messages-skill/imsg-watch.log`，
  heartbeat 读增量后记录 `--since-rowid` 游标。
- **被动响应新消息**：watch 流触发读取；回复另过 `SKILL.md` 边界第 3–6 条的
  发送审批门。
- 长驻进程属于本机状态：起停前告知用户；日志写入 `~/.config/messages-skill/`
  或用户指定位置。

**注意**：`watch` 只读不改 DB；`--bb-events`（typing 指示器等 dylib 推送事件）
需要 SIP-off 注入，按 `SKILL.md` 边界第 1 条不用。

## Route 0 工程细节（排障时看）

- **未读 frontier 语义**：`unread_count` = 入站且未在任何设备读过；任何设备打开会话即推进 frontier 使未读归零。
- **Tahoe ghost-row**：macOS 26 上 AppleScript 报成功但落空 SMS 行的 bug，`imsg` 自动检测并在输出里给出诊断——看到 ghost-row 字样按"结果不确定"处理，不重试。
- **SMS 发送前提**：iPhone 开启 Text Message Forwarding；多号码共享 Apple ID 时 AppleScript `send` 无 `--from` 参数，不能强制选发送号码——需要选号时如实告知用户，由用户在 Messages 设置中更改默认号码。
- `messages_db.py` 保留的用途：`date_edited` / `date_delivered` 字段、按 `chat.guid` 或精确显示名读取（`imsg history` 仅支持 `--chat-id <rowid>`）、放行表 `allowlist` 管理、FTS 探测细节、`check` 自检。日期换算、tapback 2000–2006/3000–3006 重放与 WAL 只读打开细节见脚本内注释。
