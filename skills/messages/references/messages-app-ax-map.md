# 信息 App（macOS Messages）主窗口 AX 结构辨认指南

> 基于 macOS 信息 App 的典型 AX 结构整理，供在 `get_window_state` 的
> `tree_markdown` 里快速定位区域。**实际结构以当次快照为准**——不同
> macOS 版本、窗口状态（搜索激活/新消息窗口/独立会话窗口）会改变树形；
> 找不到下述特征时，结合截图按布局位置辨认，不要硬套。

## 主窗口总览

主窗口是一个 `AXWindow`，标题通常为"信息"（或当前选中会话的名称；
独立打开的会话窗口标题就是对方姓名/群名）。其下一般是工具栏
（`AXToolbar`）+ 一个 `AXSplitGroup`（左右分栏：侧栏 + 详情区）。
信息 App 是原生 AppKit 应用，AX 树通常完整可靠；但转录区在部分版本里
以合并文本区暴露，需按下述两种形态分别处理。

```
AXWindow "信息"
├─ AXToolbar                       # 顶部工具栏
│   ├─ AXTextField (搜索字段)       # ← search
│   └─ AXButton (新信息 / New Message, 图标按钮)  # ← compose
└─ AXSplitGroup
    ├─ 侧栏 (AXScrollArea / AXOutline / AXList)   # ← sidebar
    │   └─ 每个会话一行 (AXRow / AXGroup)
    │       ├─ AXStaticText  会话名（联系人姓名/电话/群名）
    │       ├─ AXStaticText  最近消息预览（一行截断）
    │       ├─ AXStaticText  时间戳（"上午9:41"、"周三"等相对格式）
    │       └─ 未读指示（蓝点，常为 AXImage 或带未读描述的元素）
    └─ 详情区
        ├─ 转录区 (AXScrollArea)                   # ← transcript
        └─ 输入区                                  # ← composer
```

## 1. 侧栏会话列表（find_chats 的数据源）

**辨认特征**：位于窗口左栏的滚动容器（`AXScrollArea` 内套 `AXOutline`、
`AXList` 或 `AXTable`），子项为重复结构的行（`AXRow` 或同构 `AXGroup`），
每行含 2–3 个 `AXStaticText`：第一个是会话名，随后是预览与时间。
列首/容器可能有"姓名"之类的表头文本。

**读取要点**：
- 会话名 = 行内第一个/加粗的 `AXStaticText`；预览文本通常较长且被截断。
- 时间戳是相对格式（"刚刚"、"上午10:02"、"周二"），跨天粒度会变粗，
  需要精确时间时进入会话读转录区的悬停时间。
- 未读会话行通常带一个圆形蓝色指示（AXImage/无文本元素），或在行的
  description/标识里体现；辨认不了就如实不报未读数。
- 侧栏只显示最近会话；找更旧的会话改用搜索，避免长滚动侧栏。
- 会话行本身就是 `click` 的目标（`element_token` 选行或行内会话名文本）。

## 2. 搜索字段（search_messages 的入口）

**辨认特征**：工具栏（`AXToolbar`）内的 `AXTextField`，占位/描述文本
类似"搜索"（英文系统为 "Search"）。有的版本它是收起的搜索按钮
（`AXButton`，描述含"搜索"），此时先 ax `click` 展开成字段再输入。

**操作序列**：`click` 字段（或 `hotkey ["cmd","f"]`）→ `type_text` 查询词
→ **重新快照**：结果通常以列表/浮层出现在搜索字段下方，按会话分组，
每项是"会话名 + 命中片段（常带高亮标记）"。点某结果 → 再快照 → 转录区
定位到命中位置。

**注意**：输入后等快照稳定再读；清空重搜用字段本身的清除按钮
（描述常为"清除文本"）或选中全部重打。

## 3. 转录区（read_messages 的数据源，也是发送验证的位置）

两种典型形态，先快照确认是哪种：

**形态 A（逐条暴露）**：`AXScrollArea` 内消息按 `AXGroup`/行组织，
每条消息一个或多个 `AXStaticText`（长消息会拆多段）。群聊里每段开头的
发送者姓名（`AXStaticText`）是该段发送者，直到下一个姓名标签。
时间戳不在树里常显——悬停才有，需要时用 `zoom` 裁剪气泡区域从截图读。

**形态 B（合并文本区）**：整个转录是一个大 `AXTextArea`/`AXGroup`，
`AXValue` 里是多行拼接文本。此时逐条结构化信息拿不到，只能按行读文本；
发送者靠气泡对齐方向（我方靠右、对方靠左）从截图判断，判断不了标
`unknown`。

**形态 C（逐气泡 AXTextArea，2026 版 macOS 实测）**：转录区每条消息
是一个独立的 `AXTextArea`，**`id=CKBalloonTextView`**，`value` = 消息
文本，frame 即气泡矩形。要点：
- **`actions` 数组带自定义 AX 动作**（右键菜单的文本项）：对方消息常见
  `tapback details… / reply… / attach sticker… / copy / share… / delete…`；
  链接消息另有 `+ pin`；自己发的消息在**编辑窗内**会出现 `edit`、
  **撤回窗内**会出现 `undo send`——超窗后这些项会**从动作集消失**，
  因此数组是否含该项本身就是窗口判据（tapback/edit 工作流用）。
- AXTextArea 有 `selected` 字段：`click` 选中气泡后重新快照应见
  `selected:true`，是 ⌘T/⌘E 前的验证点。
- 长消息拆多个 AXTextArea 段，定位取首段；虚拟化行先滚动进视口
  （frame `h:1`/屏外 = 未渲染）。
- tapback 徽标 = 气泡角上的小 `AXImage`/`AXStaticText`；已编辑消息
  气泡下方有 `AXStaticText` "Edited"。

**读取要点**：
- 最新消息在底部；`scroll {"direction":"up","by":"page"}` 向历史翻页，
  每滚一次重新快照读增量，内容不再变化即到顶。
- 发送验证：发完后重新快照，在转录区末尾找消息文本；配合输入框已清空
  一起判断。
- 附件：已渲染的图片是转录区里的图像元素（`AXImage` 或带图像的 `AXGroup`），
  用 `zoom` 按其 frame 裁剪读取；未下载/非图片附件往往只是一个占位元素，
  元数据读不全就如实说。

## 4. 输入区 / composer（send_message / send_attachment 的落笔位置）

**辨认特征**：窗口底部详情区末尾的多行文本字段——`AXTextArea`（或
`AXTextField`），占位文本类似"iMessage"、"文本信息"或"给 … 发信息"。
它旁边/下方通常有发送相关的 `AXButton`（描述含"发送"/箭头图标），
部分版本只在输入框有内容后才出现发送按钮。

**实测结构（2026 版，从左到右）**：
```
AXButton  label="add"           ← "+"（媒体浏览器：Photos/贴纸等，不适合任意文件，勿用作附件入口）
AXTextField label="Message" id=messageBodyField   ← 落笔处；占位 value="iMessage"
AXButton  label="Record audio"
AXButton  label="Emoji picker"
```

**附件 chip（粘贴文件后的验证特征）**：`clipboard_write file_path` +
px `cmd+v` 成功后，重新快照应见 composer 上方出现附件预览元素——
`AXImage`（图片）或含文件名的新 `AXGroup`，且 `messageBodyField` 的
value/占位发生变化。**反例（失败模式）**：value 变成了文件路径字符串
文本 = 该会话/类型不接受文件粘贴 → 全选清空并转降级路线。发送后
转录区附件表现为 `AXImage`/`AXLink`（label/value 含文件名或尺寸）。

**操作序列**：`type_text`（ax 形式直接写）→ 重新快照核对内容与批准文本
一致 → `press_key return`（或 `click` 发送按钮）→ 立即进入发送后验证。

**注意**：
- 新消息窗口（⌘N）的 composer 一样，但上方多一个"To:"收件人字段
  （`AXTextField`，标签/占位为 "To"）——输入姓名/号码后重新快照读
  Contacts 候选列表，点选唯一命中；多候选 = 歧义，交用户选。
- ax 写入返回 `unverifiable`/`suspected_noop` 时按阶梯升 px
  （`type_text` 带输入框的 `x,y`）再 `foreground`，每次升级后重快照核对，
  防止文本重复叠加。

## 5. 会话详情头部（辅助辨认当前会话）

转录区上方通常是头部区域：会话名（**`AXButton`，id=`ConversationTitle`，
label=会话名**，可点击打开详情）、FaceTime/视频/信息按钮。用于**核对当前转录属于哪个会话**——点击侧栏另一会话后，头部
文本（及窗口标题，主窗口标题=当前会话名）应随快照更新，是"切换成功"的
廉价验证锚点。侧栏行是 `AXStaticText`，label 格式
`"名称, 预览文本, 时间"`，置顶行为 `"名称, Pinned"`。

## 通用辨认技巧

- **重名消歧**：树里大量无文本 `AXButton`/`AXImage` 时，用截图的布局
  位置（左栏=侧栏、底部=输入、中间滚动=转录）对应元素 frame，而不是猜
  标签。
- **frame 是线索也是坑**：虚拟化列表里未渲染行的 frame 可能为 `h:1` 或
  屏外坐标——先滚动让目标进入视口再取 token。
- **树与截图冲突时信截图**（cua-driver 纪律）：信息 App 是原生 AppKit，
  一般不撒谎，但升级系统后转录区形态可能变化，一切以当次快照为准。
