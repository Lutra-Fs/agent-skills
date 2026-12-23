# cua-driver 速查 — messages skill 用到的调用

针对 macOS 信息 App（bundle id `com.apple.MobileSMS`）场景的参数样例。
默认传输是 CLI：`cua-driver <tool> '<JSON>'`；MCP（`mcp__cua-driver__*`）
仅在用户明确要求时用，参数同构。完整契约见 `cua-driver` skill 的 `SKILL.md`；
下文示例沿用扁平 `pid`/`window_id` 写法，若本机 `cua-driver describe <tool>`
要求 `target:{"kind":"window","pid":...,"window_id":...}`，按 schema 传参且勿与扁平字段混用。

约定：下文 `PID`/`WID` 来自你的 `launch_app`/`list_windows` 结果；
`element_token` 来自**同一次** `get_window_state` 响应，跨快照即作废；
`session` 用短 label（如 `messages-1`）且每 call 重复传。

## launch_app — 后台拉起信息 App（幂等，不抢焦点）

```bash
cua-driver launch_app '{"bundle_id":"com.apple.MobileSMS","session":"messages-1"}'
```

返回 `{pid, windows:[{window_id, title, bounds, ...}]}`——主窗口直接从
`windows` 里选（信息 App 通常只有一个主窗口）。

## list_windows — 枚举窗口（长驻进程/多窗口时）

```bash
cua-driver list_windows '{"pid":123}'
```

选 `z_index` 最大的非最小化候选；窗口标题通常是"信息"或当前会话名。

## get_window_state — 快照（树 + 截图，一次拿全）

```bash
# 常规：树 + 内联截图
cua-driver get_window_state '{"pid":123,"window_id":456,"session":"messages-1"}'

# 树太大 / 只需重取 element_token：跳过截图（性能开关，纯 AX 路径）
cua-driver get_window_state '{"pid":123,"window_id":456,"include_screenshot":false}'

# CLI 下把截图落盘（PNG），stdout 只剩树
cua-driver get_window_state '{"pid":123,"window_id":456,"screenshot_out_file":"/tmp/messages.png"}'
```

响应要点：`tree_markdown`（每个可操作元素带 `[N]` 标号）、
`elements[].element_token`（MCP 下位于 `structuredContent.elements[]`，动作寻址用）、
`degraded:true`（空树 → 只能走 px）、`screenshot_width/_height`
（px 坐标系，原点左上）。树超大时管道处理：

```bash
cua-driver get_window_state '{...}' | jq -r '.tree_markdown' | grep -n -i '会话名\|transcript\|搜索'
```

## click — 点击（ax 优先，px 备用）

```bash
# ax：点侧栏某个会话行 / 点发送按钮
cua-driver click '{"pid":123,"element_token":"s0000002a:14","session":"messages-1"}'

# px：树认不出目标时，坐标取自同一快照的截图（窗口局部像素）
cua-driver click '{"pid":123,"window_id":456,"x":180,"y":330}'

# 点击仍没落地时的最后一级（仅对该 call；证据后反应，勿预防性使用，
# 见 SKILL.md 边界第 8 条及 references/gui-modes.md「焦点纪律」——执行前告知用户会短暂切换前台）
cua-driver click '{"pid":123,"element_token":"...","delivery_mode":"foreground"}'
```

## type_text — 输入文本（搜索词 / 消息正文）

```bash
# ax 形式：直接写目标字段
cua-driver type_text '{"pid":123,"window_id":456,"element_token":"<搜索字段或输入框>","text":"张三","session":"messages-1"}'

# px 形式：先像素点击聚焦再输入（AX 层撒谎/丢事件时的升级路径）
cua-driver type_text '{"pid":123,"window_id":456,"x":420,"y":640,"text":"你好，确认一下明天的安排。"}'
```

注意：写完重新快照核对内容；立即重试可能把文本打两遍。

## press_key — 发送消息（回车）

```bash
# 聚焦输入框后按回车发出消息
cua-driver press_key '{"pid":123,"key":"return","element_token":"<输入框>","session":"messages-1"}'
```

发送后必须快照/verify_state 验证气泡出现；minimized 窗口上回车可能静默
无效——改点发送按钮。

## hotkey — 组合键（新消息、聚焦搜索、tapback/edit、粘贴附件）

```bash
# 新建消息（文件 > 新信息）
cua-driver hotkey '{"pid":123,"keys":["cmd","n"],"session":"messages-1"}'

# 聚焦搜索字段（若搜索框不可直接点）
cua-driver hotkey '{"pid":123,"keys":["cmd","f"]}'
```

以实际快照为准：搜索字段能直接 `click`/`type_text` 就不走组合键。

### px 形式 hotkey — 聚焦指定字段再按组合键（附件粘贴的关键形态）

px 形式 = 先像素点击 `(x,y)` 聚焦该字段，再把组合键发给聚焦元素，
不抢前台。`x,y` 取自同一次快照的截图（窗口局部像素）：

```bash
# 把剪贴板里的文件粘贴进 composer（messageBodyField 中心像素）
cua-driver hotkey '{"pid":123,"window_id":456,"x":720,"y":673,"keys":["cmd","v"],"session":"messages-1"}'

# 编辑器内全选（edit 工作流第 5 步，聚焦内联编辑框后）
cua-driver hotkey '{"pid":123,"window_id":456,"x":720,"y":400,"keys":["cmd","a"]}'
```

### ⌘T / ⌘E 键序列（tapback / edit）

```bash
# tapback：先选中气泡（click element_token 且快照确认 selected:true），再：
cua-driver hotkey '{"pid":123,"keys":["cmd","t"],"session":"messages-1"}'
# 选择器弹出后按数字 1-6（同数字再按 = 移除）：
cua-driver press_key '{"pid":123,"key":"3"}'
# 取消选择器（无副作用）：
cua-driver press_key '{"pid":123,"key":"escape"}'

# edit：先选中自己 15 分钟内发的气泡，再：
cua-driver hotkey '{"pid":123,"keys":["cmd","e"],"session":"messages-1"}'
# 内联编辑器出现后：全选（上面 px cmd+a）→ type_text 新文本 →
cua-driver press_key '{"pid":123,"key":"return"}'   # 提交；escape = 取消
```

注意：`hotkey {pid, keys}` 走 pid 路由、不改前台，但前提是目标处于
eligible 状态——⌘T 需有已选中气泡，⌘E 需该消息仍在编辑窗内（气泡
动作数组含 `edit`）。无 eligible 目标时按键静默无效，不是错误。

## clipboard_write / clipboard_read — 附件发送的剪贴板路线

```bash
# 把文件放上剪贴板（成为 file URL）——参数三选一 text/image_path/file_path
cua-driver clipboard_write '{"file_path":"/abs/path/photo.png","session":"messages-1"}'

# 验证（必须）：types 里应出现 public.file-url（正是 AppKit 文本视图
# 接受文件粘贴所需的标准 pasteboard 类型）
cua-driver clipboard_read '{}'
```

- `clipboard_read` 同时是**备份**手段：写之前先读，记下原类型/内容，
  发送完成后尽量还原（文本可原样写回；私有类型还原不了要如实告知）。
- 流程：`clipboard_write file_path` → 验 types → px `cmd+v` 粘贴进
  messageBodyField → 快照验证附件 chip → `return` 发送 → DB 复核
  （`messages_db.py attachments`）。完整门禁见 `SKILL.md` 边界第 3–6 条及「发送与变异执行」第 2 条。

## 气泡/侧栏行的自定义动作数组（只作判据，不作驱动）

转录区气泡（`AXTextArea`，id=`CKBalloonTextView`）与侧栏会话行的
`actions` 数组带**自定义 AX 动作**（右键菜单的文本项）：气泡常见
`tapback details… / reply… / attach sticker… / copy / share… / delete…`
（链接消息另有 `+ pin`）；侧栏行有 `pin/unpin`、`mark as unread`、
`hide alerts`、`open in new window`、`delete…`。`edit` / `undo send`
在数组里 = 仍在编辑/撤回窗内（超窗即消失，全文判据见
`messages-app-ax-map.md` 形态 C）。`click` 的 `action` 枚举
（press/show_menu/pick/confirm/cancel/open）**点不了**这些自定义动作；
它们只作**判据**读取，菜单项的真驱动靠 ⌘T/⌘E 键盘路径。

## scroll — 转录区翻页（读历史）

```bash
# 向历史方向翻一页（转录区 token 来自最近一次快照）
cua-driver scroll '{"pid":123,"direction":"up","amount":5,"by":"page","element_token":"<转录区>","session":"messages-1"}'

# 回到最新
cua-driver scroll '{"pid":123,"direction":"down","amount":10,"by":"page","element_token":"<转录区>"}'

# 树里找不到转录区容器时：坐标滚轮路径（x,y 取自截图）
cua-driver scroll '{"pid":123,"window_id":456,"direction":"up","amount":5,"x":420,"y":400}'
```

`direction` ∈ up/down/left/right；`by` ∈ line/page；每次滚动后重新快照再读。

## verify_state — 结构化后置条件检查

```bash
# 发送后验证：消息文本出现在窗口里
cua-driver verify_state '{"pid":123,"window_id":456,"expect":[{"element":{"selector":{"label_contains":"确认一下明天的安排"},"exists":true}}]}'

# 需要视觉证据时附带最终截图（由调用方判读）
cua-driver verify_state '{"pid":123,"window_id":456,"expect":[...],"include_screenshot":true}'
```

结果 `satisfied` / `unsatisfied` / `unknown`；**仅 `satisfied` 视为通过**（`unknown` / `unsatisfied` 均未通过）。
后置条件表达不了时就重新 `get_window_state` 自己判读树 + 截图。

## zoom — 裁剪窗口区域（读转录区里的内联图片附件）

```bash
# (x1,y1)-(x2,y2) 为快照截图像素坐标，自动加 20% 边距
cua-driver zoom '{"pid":123,"window_id":456,"x1":400,"y1":300,"x2":600,"y2":480}'
```

## invoke_menu — 原生菜单（附件降级路线入口）

```bash
# Conversation → Send File…（把文件选择器绑定到当前会话；降级路线专用）
cua-driver invoke_menu '{"pid":123,"window_id":456,"path":["Conversation","Send File…"],"session":"messages-1"}'
```

自带临时激活+还原；禁用段返回 `menu_path_unavailable`（安全失败）。
注意：弹出的 NSOpenPanel 是 out-of-process（OpenAndSavePanelService），
AX 恒空、后台输入被拒——面板内只能 `delivery_mode:"foreground"` + 像素，
取消用前台 `escape`。File 菜单没有 Attach 类项（实测）。

## 常见错误一句话

| 错误 | 处置 |
| --- | --- |
| `No cached AX state for pid ... window_id ...` | 该窗口重新 `get_window_state`，用新 token |
| `stale_element_token` / `snapshot_id_required` | 同上；裸 `element_index` 必须配 `snapshot_id` |
| `window_id W belongs to pid P` | `list_windows` 枚举本 pid 的窗口 |
| 动作返回 `effect:"suspected_noop"` | 升级 px；再不行对该 call `delivery_mode:"foreground"` |
| `Accessibility permission not granted` | 停止；用户跑 `cua-driver permissions grant` |
| `get_window_state` 树为空 + `degraded:true` | 该表面非 AX；只用截图 px 坐标操作 |
| `off_space_or_ax_unresolved`（NSOpenPanel 等面板） | out-of-process 面板：输入/取消全部 `delivery_mode:"foreground"` |
| 前台 `right_click` 后菜单没出现 | 前台模式"动作后还原前台"会把 NSMenu 关掉——右键菜单在无前台纪律下不可驱动，改键盘路径（⌘T/⌘E） |
| ⌘T/⌘E 按了没反应 | 无 eligible 选中或超窗；确认 `selected:true` / 动作数组后再试一次，仍不行如实上报 |
