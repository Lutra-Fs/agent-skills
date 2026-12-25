---
name: browser-quirks
description: "Verified browser-automation quirks for rich-text editors (Kahoot, Slate/React contenteditable); a companion to whichever browser driver skill is in use."
license: MIT
---

# Browser quirks

Verified runtime quirks for any browser-automation driver. Add only empirically confirmed behaviors.

## Rich-text web apps (Kahoot, Slate / React)

- **Slate focus and input:** Slate ignores `execCommand('insertText')` and `innerText` writes. Click for real focus, type with keyboard events, and read the value back before moving on.
- **Kahoot answer fields:** Answer options render as bare `[contenteditable]` divs absent from accessibility textbox snapshots. Tag them with temporary IDs before typing.
- **Kahoot length cap:** Answer fields cap at ~75 characters; exceeding the cap triggers a counter and silently blocks saving.
- **React re-render race:** Rapid click-then-type across multiple fields races React re-renders so the driver reports success while old values return on navigation. Edit one field at a time and verify each value before advancing.
- **Virtualized sidebar:** Offscreen sidebar items are unmounted. Match the target by `innerText` prefix and element height, then call `scrollIntoView`.
- **Preview lag:** Public preview pages lag the editor due to CDN caching; verify edits inside the editor.
- **Autosave badge occlusion:** Autosave badges can cover a field's click point. Call `scrollIntoView` to expose the target rather than hiding page chrome, which alters layout state.
