# watch-mode — imsg watch 实时监视（条件加载）

> 搭长驻通知管线（如 MAA 看门狗到达确认）或被动响应新消息时读。
> `watch` 是读取层，免审批；回复走 `SKILL.md` 边界第 3–6 条的完整发送审批门。

### 实时监视新消息 / tapback

`imsg watch` 监听 `chat.db`/WAL 文件系统事件（丢事件时自动 polling 兜底），
无需 Messages.app 运行：

```bash
# 全库流（NDJSON，长驻进程）
imsg watch --json --reactions --attachments
# 单会话 + 参与者过滤 + 断点续传
imsg watch --chat-id <id> --participants "+8613xxxxxxxxx" --since-rowid <rowid> --json
# 附件转模型可读缓存（CAF→wav/m4a、GIF 处理，LLM 消费友好）
imsg watch --convert-attachments --json
```

选项：`--debounce 250ms`（事件去抖）、`--start`/`--end`（ISO8601 时间窗）、
`--reactions`（tapback add/remove 事件入流）、`--since-rowid`（从某行之后
开始，天然断点续传）。

**Alma 场景用法**：
- **通知管线到达确认**（如 MAA 看门狗经 iMessage 发的状态通知）：tmux
  长驻 `imsg watch --chat-id <id> --json >> ~/.config/messages-skill/imsg-watch.log`，
  heartbeat 读增量后记录 `--since-rowid` 游标。
- **被动响应新消息**：watch 流触发后先过发送审批门（读取免审批，回复走
  `SKILL.md` 边界第 3–6 条——捕获新消息仅触发读取事件，不授予回复权限）。
- 长驻进程属于本机状态：起停前告知用户；日志写入 `~/.config/messages-skill/`
  或用户指定位置。

**注意**：`watch` 只读不改 DB；`--bb-events`（typing 指示器等 dylib 推送事件）
需要 SIP-off 注入，按 `SKILL.md` 边界第 1 条不用。

