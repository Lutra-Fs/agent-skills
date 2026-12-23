---
name: browser-quirks
description: "Verified browser-automation quirks for rich-text editors (Kahoot, Slate/React contenteditable) and slider/WAF walls; complements ego-browser."
license: MIT
---

# Browser quirks

Verified runtime quirks complementing `ego-browser`. Add only empirically confirmed behaviors.

## Rich-text web apps (Kahoot, Slate / React)

- **Slate focus and input:** Slate ignores `execCommand('insertText')` and `innerText` writes. Click for real focus, type with keyboard events, and read the value back before moving on.
- **Kahoot answer fields:** Answer options render as bare `[contenteditable]` divs absent from accessibility textbox snapshots. Tag them with temporary IDs before typing.
- **Kahoot length cap:** Answer fields cap at ~75 characters; exceeding the cap triggers a counter and silently blocks saving.
- **React re-render race:** Rapid click-then-type across multiple fields races React re-renders so the driver reports success while old values return on navigation. Edit one field at a time and verify each value before advancing.
- **Virtualized sidebar:** Offscreen sidebar items are unmounted. Match the target by `innerText` prefix and element height, then call `scrollIntoView`.
- **Preview lag:** Public preview pages lag the editor due to CDN caching; verify edits inside the editor.
- **Autosave badge occlusion:** Autosave badges can cover a field's click point. Call `scrollIntoView` to expose the target rather than hiding page chrome, which alters layout state.

## Slider / WAF walls

- **False HTTP 200:** An HTTP 200 returning a JS shell is a challenge wall, indicated by title `滑动验证页面`, IDs `aliyunCaptcha-*` or `CF_APP_WAF`, or text `请完成以下操作`.
- **Trusted pointer events:** Synthetic DOM clicks and fills carry `isTrusted=false` and are dropped. Use CDP `Input.dispatchMouseEvent`.
- **Drag trajectory:** Ease-in-out over ~2 s with ±2 px wobble, stopping a few px short of max width, dispatched as a single gesture batch.
- **Silent rejection (ESA):** The handle snapping back to the left edge with a new Request ID indicates rejection; confirm pass/fail by screenshot.
- **Retry cap and handoff:** Cap automated attempts at ~3 trajectory variants, then hand off to the user. Repeated rejection confirms that automation failed on this run (server-side fingerprint scoring remains a hypothesis).
- **Post-pass recheck:** Re-run the page check after passing; navigation can re-arm the challenge.
