---
name: messages
description: "Only for Apple Messages (iMessage/SMS) on this Mac: read, search, watch, and send texts and attachments via imsg CLI and cua-driver GUI (tapback/edit)."
license: MIT
metadata:
  version: "0.5.0"
  openclaw:
    requires:
      bins:
      - imsg
      - cua-driver
---

# messages — `imsg` CLI + `cua-driver` GUI

操作本机 macOS 信息（iMessage / SMS）。混合引擎：**读取 / 搜索 / 统计 / 监视 / 发送走 `imsg` CLI**；**tapback / 编辑已发送走 `cua-driver` GUI**；GUI 读取仅在 Full Disk Access 被拒且用户不授权时作为后备。`cua-driver` 是可选的外部 CLI 依赖：只有 GUI 路线（tapback / edit / 发送降级 / FDA 被拒读取）需要它，`imsg` 路线不依赖；未安装时 GUI 路线按边界第 8 条拒绝。

## 规范词约定

本 skill 及参考文档中，全大写 `MUST`、`MUST NOT`、`SHOULD`、`SHOULD NOT`、`MAY` 遵循 BCP 14（[RFC 2119](https://www.rfc-editor.org/rfc/rfc2119)、[RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)），每一条均对应真实安全或交付边界。常规步骤使用普通陈述。

## 架构不变量与安全边界（Single Source of Truth）

1. **数据库只读**：你 MUST 保持本机 `~/Library/Messages/chat.db` 严格只读（MUST NOT 直接写入数据库或调用需 SIP-off 注入的 private API / IMCore bridge，如 `imsg launch` / `tapback` / `edit` / `unsend` / `--bb-events`），以保护系统消息库；发送经 `imsg send` 的 AppleScript surface；本 skill 持久化的配置文件仅限 `~/.config/messages-skill/send-approvals.json`（权限 `700/600`；长驻 watch 日志按 [`references/watch-mode.md`](references/watch-mode.md) 落盘）。
2. **只读免审批与最小暴露**：Route 0 读取（`chats` / `history` / `read` / `search` / `stats` / `attachments` / `check`）、GUI 后备读取、`allowlist list` 直接执行。只摘录与当前问题相关的消息；`watch` 捕获新消息仅触发读取事件，不授予回复权限。
3. **发送与变异授权 + 发前负载展示**：
   - 用户已明确指定收件人及具体文本/附件并要求发送，即构成该次授权；agent 拟写文案须先获同意，用户改写则以用户版本为准。
   - **执行前你 MUST 展示完整负载**（防误发或发错对象）：纯文本展示**解析后的最终收件人 + 完整文本**；附件额外展示**绝对路径 + 字节数 + caption（如有）**；`tapback` / `edit` 展示**目标消息引用 + 拟执行动作**（默认单次审批限一个动作，明确批量范围才覆盖批量）。
   - 你 MUST NOT 仅凭 `guid` 或 `send_allowed:true` 视为对任意内容的发送授权，因为缺少具体范围与内容确认会造成越权误发。
4. **单次授权与 `allowlist` 持续范围**：默认授权仅限当次请求。仅在用户明确授予持续范围时，执行 `allowlist add --chat <guid> --scope "<会话、内容类型与条件>"`（幂等，无 `scope` 的旧条目不构成持续内容授权）。命中 `scope` 的后续发送免重复询问，但你仍 MUST 展示完整负载并做发后验证；发送授权仅覆盖发送本身（不含 `tapback` / `edit` / `watch` 自动回复）。`allowlist remove` 立即撤销；群聊成员变动后复核 `guid`。
5. **调用额度计量**：每次调用 `imsg send`（含 `--file`）消耗 1 次额度，返回 `not_started` 或参数/权限报错同样计入；GUI 降级共用剩余额度；调用前只读检查不扣额度。用户限定“只试一次”时，首次调用返回后额度归零，你 MUST 直接报告结果并结束，重试、改参或切 GUI 须另获授权。
6. **发送后三态验证（`imsg send` 内建 ≤8s `chat.db` outgoing 回读 + macOS 26 ghost-row 检测）**：

| 返回状态 | 证据含义 | 允许的下一步（限 `send` / `send_attachment`） |
|---|---|---|
| `sent` | DB 检出对应 outgoing 行（重要附件补跑 `imsg history --chat-id <id> --limit 1 --attachments --json` 确认附件行） | 交付完成 |
| `not_started` | 确认未进入发送通道 | 原授权仍覆盖且剩余额度 > 0 时，你 MAY 重试或切 GUI 降级；否则停止并报告 |
| `may_have_completed` / `still_in_flight` / ghost-row | 交付结果不确定 | 你 MUST NOT 自动重试或切 GUI 重发（防重复发送）；如实上报并请用户在 Messages.app 目视确认 |

7. **变异操作（`tapback` / `edit` / `undo_send`）**：`tapback`（经典 6 种，⌘T）与 `edit`（15 分钟内、每条 ≤5 次、仅 iMessage，⌘E）按「审批 → 执行 → 快照 + DB 复核」执行；验证失败或不确定时如实上报“无法确认是否完成，重试可能造成重复/误删”。变异类不适用 `send` 的重试/降级规则，未经用户明确指示你 MUST NOT 重试（防误删 tapback 或消耗编辑上限）。SMS 会话直接拒绝 `edit` / `undo_send`；`undo_send`（2 分钟窗）仅提供手动指引。
8. **零前台焦点纪律**：执行 GUI 动作时，你 MUST NOT 抢占用户 frontmost 应用，因为用户正在进行的操作会被焦点切换打断；默认 `background` 交付，`delivery_mode:"foreground"` 仅限单次证据后反应，持续性前台面板（如 `Send File…`）须先获用户同意。操作阶梯见 [`references/gui-modes.md`](references/gui-modes.md)「焦点纪律」。若 `cua-driver` 不可用，直接拒绝 GUI 路线并说明原因。

## 路由总览

| 任务 | 路径 | 工具 |
|---|---|---|
| 会话列表 / 查找（未读数、`guid`） | Route 0 | `imsg chats --json` |
| 读历史（reactions / reply 链 / 附件元数据） | Route 0 | `imsg history --json` |
| 全库搜索 / 统计 | Route 0 | `imsg search` / `imsg stats` |
| 编辑标记 / 送达回执（`imsg` 缺失字段） | Route 0 补充 | `scripts/messages_db.py read` |
| 放行表管理（纯 JSON） | Route 0 补充 | `scripts/messages_db.py allowlist` |
| 实时监视 | Route 0 | `imsg watch --json`（长驻见 [`references/watch-mode.md`](references/watch-mode.md)） |
| 发送纯文本 / 附件 | `imsg send` | headless AppleScript + DB 回读 |
| 发送降级 / `tapback` / `edit` / FDA 被拒读取 | GUI | `cua-driver`（执行前必读 [`references/gui-modes.md`](references/gui-modes.md)） |

读取与 `watch` 直连 DB，无需 Messages.app 运行；发送依赖 Messages.app 与 iMessage 账号（AppleScript 后台拉起）。

## Route 0 读取面

前置权限：读取需 **Full Disk Access**（`~/Library/Messages/chat.db`）；发送另需 **Automation → Messages**。先跑 `imsg chats --limit 1 --json` 自检。下表 `scripts/messages_db.py` 相对本 skill 目录解析。

| 需求 | 命令 |
|---|---|
| 会话列表 | `imsg chats --limit 20 --json`（按名/号模糊查用 `python3 "<SKILL_ROOT>/scripts/messages_db.py" chats --query <词>`） |
| 读历史 | `imsg history --chat-id <rowid> --limit N --json`（支持 `--attachments` / `--start` / `--end`；按 `guid` 读或取 `date_edited`/`date_delivered` 用 `python3 "<SKILL_ROOT>/scripts/messages_db.py" read --chat <guid> --limit N`） |
| 搜索 / 统计 | `imsg search --query <词> --json` / `imsg stats --json` |
| 放行表 | `python3 "<SKILL_ROOT>/scripts/messages_db.py" allowlist list\|add\|remove` |
| 实时监视 | `imsg watch --json`（支持 `--reactions`、`--participants`、`--since-rowid`、`--convert-attachments`） |

先完成只读查询再打开 GUI——任意设备打开会话都会推进 frontier 使 `unread_count` 归零。

## 发送与变异执行

1. **纯文本发送**：从 `imsg chats --json` 取稳定 `guid`/`id`（多候选列给用户选），新目的地用 `--to <E.164/iMessage 邮箱>`。过边界第 3–5 条后执行：
   ```bash
   imsg send --chat-guid "iMessage;+;chatXXXXXXXX" --text "<批准文本>" --json
   # 新联系人：imsg send --to "+15550100123" --text "<批准文本>" --json
   # 可选：--service imessage|sms、--no-sms-fallback
   ```
   按三态决策表校验（换默认发送号码需在 Messages 设置修改）。
2. **附件发送**：发送前你 MUST 校验附件存在、非零字节且为绝对路径（否则拦截报错，避免发出空附件或浪费额度）。过边界第 3–5 条后执行：
   ```bash
   imsg send --chat-id <id> --file /abs/path.png --text "<caption>" --json
   ```
   `imsg` 自动 staging 至 `~/Library/Messages/Attachments/imsg/`；音频作普通附件发送（不做原生语音条）。重要附件补跑 `imsg history --chat-id <id> --limit 1 --attachments --json` 确认。
3. **`tapback` / `edit`**：执行前必读 [`references/gui-modes.md`](references/gui-modes.md)。`tapback` 限经典 6 种；气泡动作数组不含 `edit`（超 15 分钟或 5 次上限）时如实拒绝。

## 完成标准

- **只读任务**：已从 `imsg` / `messages_db.py` 返回与问题直接相关的消息证据，未修改数据库或抢占前台窗口。
- **发送或变异任务**：执行前已展示完整负载并获授权，执行后已按三态表完成 `chat.db` / 快照回读，并明确回报状态（不确定时停止重试并请用户目视确认）。

## 排障与参考

先读工具 stderr，按类查表：① 发送三态与额度见边界第 5–6 条；② GUI/降级见 [`references/gui-modes.md`](references/gui-modes.md)；③ ghost-row、SMS 转发、frontier 语义与字段对照见 [`references/watch-mode.md`](references/watch-mode.md)；④ AX/驱动速查见 [`references/cua-cheatsheet.md`](references/cua-cheatsheet.md)、[`references/messages-app-ax-map.md`](references/messages-app-ax-map.md)。
