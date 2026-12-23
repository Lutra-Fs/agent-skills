# gui-modes — cua-driver GUI 全流程（条件加载）

> 执行任何 GUI 操作（读取后备 / tapback / edit / 撤回 / 发送降级）**之前**读
> 本文件。安全边界以 `SKILL.md`「架构不变量与安全边界」第 3–8 条为准。
>
> **执行前置**：Screen Recording 缺失则全程 `include_screenshot:false`；
> bundle id 固定 `com.apple.MobileSMS`；多步任务用同一 session label
> （如 `messages-1`）；AX 结构辨认见 `references/messages-app-ax-map.md`
> （实际以当次快照为准），cua-driver 调用速查见 `references/cua-cheatsheet.md`。

## 变异类操作审批细则（`tapback` / `edit` / `undo_send`）

遵循 `SKILL.md` 边界第 3、4、7 条，按三段式执行：

1. **发前展示**：向用户展示
   (a) **目标消息引用**——会话名 + guid、消息日期、发送者、**原文摘录**（含前后各 1 行上下文，防错位）；
   (b) **动作与参数**——`tapback`：数字 1–6 + 名称；`edit`：**新文本全文**（用户改写以用户版为准）；`undo_send`：明确“将从此会话及对方设备移除，不可恢复”。
   默认一次批准覆盖一次动作，明确批量范围才覆盖批量；发送 allowlist 不覆盖 `tapback`/`edit`。
2. **执行**：按下方 `tapback`/`edit` 序列推进，每步做验证点；超窗或菜单不可达立即终止上报。
3. **发后验证**：快照（气泡角标 / "Edited" 标记 / 消息消失）+ **DB 复核**（reactions 变化或 `date_edited` 非空）。验证不确定时如实上报，按 `SKILL.md` 边界第 7 条你 MUST NOT 自动重试（`tapback` 重按 = 误删；`edit` 重试消耗 5 次限额）。SMS 会话直接拒绝 `edit`/`undo_send`。


### 焦点纪律（无前台原则，先于一切 GUI 动作）

本 skill 的 GUI 自动化必须做到"用户正在用的前台应用全程不被打扰"。
AppleScript 的 `activate`/`keystroke` 模式天然抢焦点，因此 **GUI 路线禁用
直接 AppleScript/osascript/`open`/cliclick 驱动 UI**。例外：`imsg send` 的
headless AppleScript surface（Apple Events 调用 Messages，不经 UI、不抢
焦点）是 0.4.0 起的发送主路线，不受此禁。cua 路线内部按以下阶梯约束
自己：

1. **默认 background，零焦点变化**：
   - `launch_app` 是零激活拉起（平台 launch 原语开隐藏窗口）；
   - AX 动作（`click`/`set_value`/`type_text` 的 element_token 形式）
     走 accessibility，后台可交付；
   - 窗口像素路径（px `x,y` 形式）在 macOS 经 SkyLight 窗口作用域派发，
     聚焦目标控件**不改变 frontmost**——粘贴附件的 px `cmd+v` 属于此类；
   - `press_key`/`hotkey` 走 pid 路由（⌘T、⌘E、return），不改前台。
2. **`delivery_mode:"foreground"` 只作为证据后反应**：仅当动作返回
   `escalation.target=="foreground"`、或 background 交付被确认丢弃
   （`suspected_noop`/验证不通过）时，**对那一单次调用**升级；禁止
   以"这个 App 可能会丢事件"为由预防性前台。升级会短暂切换前台并在
   结束后还原——执行前告知用户一句。
3. **持续性前台流程是需用户同意的独立门**：`Conversation → Send File…`
   面板路线、面板内 `cmd+shift+G` 路径栏输入等**多步前台操作**，进入前
   必须明确告知"接下来会临时接管前台几秒"并获得同意，用户拒绝就走
   人工路径（把文件路径给用户让其手动拖入）。
4. **最小化窗口不要用"拿到前台"来解决**：最小化窗口上 `press_key`
   提交会静默无效——改用 AX 等价物（`set_value` 直接写值、或点击提交
   按钮的等价元素），而不是把窗口调到前台再按回车。
5. **前台化失败的善后**：任何前台动作后重新快照，确认目标 App 之外
   的窗口状态未被破坏；出现意外对话框按文末「GUI 错误表」处理，不要用
   更多前台操作去"试"。


### 用途 (b)：GUI 读取后备（仅当 FDA 被拒且用户不授权）

```bash
cua-driver launch_app '{"bundle_id":"com.apple.MobileSMS","session":"messages-1"}'
cua-driver get_window_state '{"pid":123,"window_id":456,"session":"messages-1"}'
```

- **find**：快照 → 侧栏行抽会话名/预览/时间戳/未读蓝点，自行按用户条件匹配。
- **read**：点目标行 → **重新快照**（旧快照作废）→ 读转录区（文本/时间戳/
  发送者；我方气泡在右/对方在左，树上有 sender 以树为准，都没有标
  `unknown`）；向历史翻用 `scroll '{"direction":"up","amount":5,"by":"page"}'`
  后重读增量，到顶即尽头。
- **search**：点搜索字段（或 `hotkey cmd+f`）→ `type_text` → 重读结果列表 →
  点进命中 → 按 read 方式读上下文。
- 降级时告知用户：GUI 仅覆盖侧栏可见与滚动可达范围，不含全量历史、
  日期过滤、service 区分或稳定 guid。


### 用途 (d)：tapback — 添加/移除经典 tapback（⌘T 路线）

**为何不走 imsg**：`imsg react` 是 UI automation，要求 **Messages 在前台**
（其文档原话 "Keep Messages in front and avoid interacting with it"），
且只能作用于最新/选中消息、无法精确定位目标——与焦点纪律冲突；`imsg tapback` /
`edit` / `unsend` 依赖 SIP-off IMCore bridge 注入（按 `SKILL.md` 边界第 1 条不用）。
⌘T 路线零前台（pid 路由热键）、可定位任意消息，维持为唯一 tapback 发送路线。
`imsg watch --reactions` 的读取侧照用（见 `references/watch-mode.md`）。

**数字映射（⌘T 后按 1–6，Apple 官方顺序）**——**两引擎 reactions 结构
不同，别混用**：`messages_db.py read` 的 reaction 带 `kind`（0–5 =
数字 − 1，自定义 emoji 在本体字段）；`imsg history` 的 reaction 是
`{id, sender, emoji, type: "custom"|标准名, is_from_me, created_at}`
（2026-09-29 chat 34 实测样本）。数字映射表只服务 ⌘T 发送侧：

| 数字 | tapback | kind | read 输出 type |
| --- | --- | --- | --- |
| 1 | love ❤️ | 0 | love |
| 2 | like 👍 | 1 | like |
| 3 | dislike 👎 | 2 | dislike |
| 4 | laugh（HA HA） | 3 | laugh |
| 5 | emphasize（!!） | 4 | emphasize |
| 6 | question（?） | 5 | question |

**同一数字再按一次 = 移除**该 tapback。

流程（每步验证点必做）：
0. **定位目标（DB 为事实源）**：`imsg history --chat-id <id> --limit N --json`
   （或 `messages_db.py read --chat <guid>`，reactions 字段两边都有）确认
   目标消息的 guid/text/is_from_me/date 及其现有 reactions。
1. **快照找气泡**：转录区每条消息 = `AXTextArea`（id=`CKBalloonTextView`），
   `value` = 消息文本；长消息会拆多段，取首段匹配；虚拟化行先滚动进视口
   （frame `h:1`/屏外即未渲染）。
2. **审批门（变异类，见"变异类操作审批语义"）**：展示目标消息引用
   （会话名+日期+发送者+原文摘录+前后各 1 行上下文）+ 拟执行动作
   （"添加 ❤️ tapback" / "移除 👍 tapback"）。已有明确授权则执行，否则先获同意。
3. **选中气泡**：`click {element_token}` → 重新快照验证该元素
   `selected:true`（AXTextArea 有 selected 字段）。
4. `hotkey '{"pid":P,"keys":["cmd","t"]}'`（pid 路由，不改前台）。
5. **观察选择器**：重新快照找新出现的 popover/菜单（六个 emoji 按钮）；
   树里找不到就 `zoom` 气泡区域从截图判读。**取消路径**：此时
   `press_key escape` 关闭选择器（无副作用）。
6. `press_key '{"pid":P,"key":"<1-6>"}'`。
7. **执行后验证（两层）**：① 快照：气泡角上出现 tapback 徽标（小
   AXImage/AXStaticText）；② **DB 复核（最强）**：重读该消息的
   reactions——新增对应 kind（移除则消失）。tapback 行写入有 1–3 秒
   延迟，稍等或复查一次。
8. **失败模式**：⌘T 无反应（无 eligible 选中）→ 确认 `selected:true`
   后再试一次，仍不行如实上报，**不点右键菜单**（后台不可驱动，实测）；
   DB 复核不到 → 上报不确定性，**不得自动重按**（重按=把刚加的删掉）。

**2006 自定义 emoji tapback（发送侧）**：**不可自动化**——键盘数字只
覆盖经典六种，自定义 emoji 的唯一入口是气泡右键菜单 UI，而该菜单在
cua-driver 无前台纪律下不可观察也不可靠点击（实测）。用户要自定义
emoji tapback 时如实说明，让其手动操作（读取侧已完整支持）。


### 用途 (e)：edit — 编辑已发送消息（⌘E 路线）

**约束（Apple 语义）**：发送后 **15 分钟内**、每条消息最多 **5 次**、
**仅 iMessage**（SMS 会话直接拒绝）。

**窗口判据**：气泡的自定义动作数组**含 `edit`** = 仍在窗口内（实测超窗后该项直接从动作集消失）——不含 `edit` 即如实拒绝“已超编辑窗口”。

流程：
0. **定位目标（DB 为事实源）**：`imsg history --chat-id <id> --json` 或
   `messages_db.py read --chat <guid>` 确认 guid/text/date/is_from_me=1
   （只能编辑自己发的）。
1. 快照找气泡 → **验证点：动作数组含 `edit`**（否则超窗，如实拒绝）。
2. **审批门（变异类）**：展示 原文 + 新文本**全文**（一字不差；用户改写
   以用户版为准）。
3. 点击气泡选中 → `hotkey '{"pid":P,"keys":["cmd","e"]}'`。
4. **验证点**：快照见气泡进入内联编辑态（AXTextArea value 变可编辑/
   出现编辑框元素）。
5. **全选替换**：编辑器内 `hotkey '{"pid":P,"window_id":W,"x":cx,"y":cy,"keys":["cmd","a"]}'`
   （px 形式聚焦编辑框后全选）→ `type_text` 新文本 → 重新快照核对
   编辑框内容与批准文本一致（当次快照可寻址时也可用 `set_value` 整值
   替换，取更可靠者）。
6. `press_key '{"pid":P,"key":"return"}'` 提交（取消 = `escape`）。
7. **执行后验证（两层）**：① 快照：气泡文本已更新、下方出现 "Edited"
   标记（AXStaticText）；② **DB 复核**：用 `scripts/messages_db.py read --chat <guid>`
   确认该 ROWID 的 `date_edited` 非空且 `text` = 新文本（`imsg history` 不输出 `date_edited`）。
8. **失败模式**：⌘E 无反应（超窗/非 iMessage/SMS）→ 如实上报；提交后
   DB 未变 → 上报不确定性，**不自动重试**（15 分钟内只有 5 次，重试
   消耗限额）。编辑历史在 DB 不可直读（原地覆盖），如实告知用户。


### 用途 (f)：undo_send — 不自动化（手动指引替代）

**不实现自动化的原因（实测结论）**：撤销窗口只有 **2 分钟**；无默认
快捷键；唯一入口是气泡右键菜单的 "Undo Send" 项，而右键上下文菜单在
cua-driver 无前台纪律下**无法后台驱动**（后台 `right_click`/AXShowMenu
均 `unverifiable`；前台模式的"动作后还原前台"会把刚弹出的菜单关掉）。

**替代（给用户的手动指引）**：在信息 App 中找到该消息（须为 2 分钟内、
自己经 iMessage 发送的），右键点气泡 → 选"撤销发送"（Undo Send）。
之后可用 `imsg history --chat-id <id> --json`（或 `messages_db.py read`）复核该消息是否消失（撤回在 DB 侧要么置
`date_retracted`、要么行进 `deleted_messages`——本机无样本，首次实际
撤回后以 DB 复核确认形态）。


## 发送降级路线（仅 imsg 返回 `not_started`）

进入本节先核对 `SKILL.md` 边界第 5–6 条：原授权仍覆盖同一收件人、内容/附件、渠道和副作用，且剩余尝试额度 > 0（失败的 `imsg send` 包括 `not_started` 已消耗 1 次；用户限定“只试一次”或追加 1 次后已再调用 `imsg send` 时额度归零，切 GUI 须另获明确授权）。`may_have_completed`、`still_in_flight` 或 ghost-row 按 `SKILL.md` 边界第 6 条禁换通道重发。GUI 路线继续遵守负载展示、焦点纪律与发后验证。

- **纯文本降级（满足上述 `not_started` 门禁后）**：cua-driver 流程（快照 →
  `type_text` → `return` → `verify_state`，每步验证），适用于 AppleScript
  通道被系统策略禁用；走降级前告知用户一句。换发送号码不属于降级（`imsg send`
  无 `--from` 参数，也不会因此返回 `not_started`）：如实告知限制，由用户在 Messages
  设置改默认号码后再用 `imsg send`。
- **附件降级（满足上述 `not_started` 门禁后）**：cua-driver 剪贴板
  file-URL 路线——备份剪贴板 → `clipboard_write` → 验证 `public.file-url` →
  composer 粘贴 → 粘贴验证（预览出现且 value 未变纯路径文本）→ caption →
  发送（只按一次）→ 双层验证（快照 + DB 复核）→ 还原剪贴板。再降级到
  `Conversation → Send File…` 面板属持续前台流程，先过「焦点纪律」第 3 条的用户同意门。
  调用细节见 `references/cua-cheatsheet.md`。

**弃用路线**：`+` 按钮媒体浏览器（只覆盖 Photos 库/贴纸，不适合任意本地文件）；
跨窗口 `drag`（纯像素手势、需两窗口可见）；File 菜单（实测无 Attach 类项）；
`imsg react` / IMCore bridge（见用途 d）。


## GUI 错误表

以下症状按本表处理；`imsg` 与通用报错见 `SKILL.md`「排障与参考」及边界第 5–6 条。

| 症状 | 判断 | 动作 |
| --- | --- | --- |
| `No cached AX state` / `stale_element_token` | 跨快照复用 token | 重新 `get_window_state` 取新 token |
| type_text 后树/像素显示没写进去 | AX 层撒谎或后台丢事件 | 阶梯升级 px → foreground，重验证 |
| 发送后验证不通过（cua-driver 降级路线） | 结果不确定 | 上报不确定性，不得自动重发 |
| 粘贴后无附件预览 / value 变纯路径文本（降级路线） | 该会话/类型不接受文件粘贴 | 全选清空 composer（恢复操作）→ 转降级 `Conversation → Send File…`（前台像素，最后手段） |
| `clipboard_read` 无 `public.file-url` | clipboard_write 未生效 | 中止；重试一次仍失败则上报 |
| 文件选择器 `degraded:true` / 后台输入被拒 | NSOpenPanel out-of-process，AX 恒空 | 面板内操作全部 `delivery_mode:"foreground"` + 像素；取消用前台 `escape` |
| ⌘T 无反应（tapback） | 无 eligible 选中 / 超窗 | 确认 `selected:true` 再试一次；仍不行如实上报，不点右键菜单 |
| ⌘E 无反应（edit） | 超 15 分钟窗 / 非 iMessage | 动作数组无 `edit` 即如实拒绝，不猜 |
| tapback/edit 后 DB 复核不到 | 结果不确定（写入有 1–3 秒延迟） | 稍等复查一次；仍不到则如实上报，**不自动重试**（重按=误删/消耗 5 次限额） |

其他通病（`ambiguous_window_target`、minimized 窗口按键无效等）按
`cua-driver` skill 的 `SKILL.md` 错误表处理。
