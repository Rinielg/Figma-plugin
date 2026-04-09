# UI ↔ Sandbox Messaging

The sandbox and UI live in separate JavaScript contexts. They cannot share variables, objects, or function references. They communicate by serialized messages only.

## The contract

**Sandbox → UI:**
```ts
figma.ui.postMessage({ type: "result", count: 5 });
```

**UI receives:**
```js
window.onmessage = (event) => {
  const msg = event.data.pluginMessage; // <-- note the wrapper
  if (!msg) return;
  // handle msg
};
```

**UI → Sandbox:**
```js
parent.postMessage({ pluginMessage: { type: "do-thing", value: 42 } }, "*"); // <-- wrapper
```

**Sandbox receives:**
```ts
figma.ui.onmessage = (msg) => {
  // msg is the inner object — the wrapper is already unwrapped
  if (msg.type === "do-thing") { /* ... */ }
};
```

The `pluginMessage` wrapper is mandatory in both directions when calling `postMessage` or reading `event.data` on the UI side. The sandbox API (`figma.ui.postMessage` / `figma.ui.onmessage`) hides the wrapper for you.

## What can be sent

Plain serializable JSON only:
- ✅ strings, numbers, booleans, null
- ✅ plain objects and arrays of the above
- ❌ functions
- ❌ class instances (lose their prototype)
- ❌ Figma node references (the sandbox handle is meaningless on the UI side)
- ❌ `Map`, `Set`, `Date` (well, `Date` becomes a string)

If you need to send "the selected node" to the UI, send a plain object with the fields the UI cares about:

```ts
const node = figma.currentPage.selection[0];
figma.ui.postMessage({
  type: "selection",
  node: {
    id: node.id,
    name: node.name,
    type: node.type,
    width: "width" in node ? node.width : null,
    height: "height" in node ? node.height : null,
  },
});
```

When the UI later wants the sandbox to act on "that node," it sends back the `id`, and the sandbox does:

```ts
const node = await figma.getNodeByIdAsync(msgFromUI.id);
if (!node || node.removed) {
  figma.notify("That node no longer exists.", { error: true });
  return;
}
```

(The sync `figma.getNodeById` still works in many cases but `getNodeByIdAsync` is the future-proof choice, especially with `documentAccess: "dynamic-page"`.)

## Typed message bus pattern

For non-trivial plugins, define your message types once in a shared file and import them on both sides.

```ts
// src/messages.ts — shared between sandbox and UI
export type SandboxToUI =
  | { type: "init"; selectionCount: number }
  | { type: "selection"; node: SerializableNode | null }
  | { type: "result"; ok: boolean; message?: string };

export type UIToSandbox =
  | { type: "do-thing"; factor: number }
  | { type: "save-key"; key: string }
  | { type: "close" };

export type SerializableNode = {
  id: string;
  name: string;
  type: string;
  width: number;
  height: number;
};
```

Sandbox side:

```ts
import type { UIToSandbox, SandboxToUI } from "./messages";

const post = (msg: SandboxToUI) => figma.ui.postMessage(msg);

figma.ui.onmessage = async (msg: UIToSandbox) => {
  switch (msg.type) {
    case "do-thing": /* ... */ break;
    case "save-key": /* ... */ break;
    case "close": figma.closePlugin(); break;
  }
};
```

UI side:

```ts
import type { UIToSandbox, SandboxToUI } from "../messages";

const post = (msg: UIToSandbox) =>
  parent.postMessage({ pluginMessage: msg }, "*");

window.addEventListener("message", (event) => {
  const msg = event.data.pluginMessage as SandboxToUI | undefined;
  if (!msg) return;
  switch (msg.type) {
    case "init": /* ... */ break;
    case "selection": /* ... */ break;
    case "result": /* ... */ break;
  }
});
```

Discriminated unions on `type` give you exhaustive type checking on both sides — TypeScript flags you if you add a new message type and forget to handle it.

## React-specific pattern

Wrap the message bus in a hook so components don't deal with raw `postMessage`.

```tsx
// useSandbox.ts
import { useEffect, useCallback } from "react";
import type { UIToSandbox, SandboxToUI } from "../messages";

export function useSandbox(onMessage: (msg: SandboxToUI) => void) {
  useEffect(() => {
    const handler = (event: MessageEvent) => {
      const msg = event.data.pluginMessage as SandboxToUI | undefined;
      if (msg) onMessage(msg);
    };
    window.addEventListener("message", handler);
    return () => window.removeEventListener("message", handler);
  }, [onMessage]);

  return useCallback((msg: UIToSandbox) => {
    parent.postMessage({ pluginMessage: msg }, "*");
  }, []);
}
```

Usage:

```tsx
function App() {
  const [count, setCount] = useState(0);
  const post = useSandbox(useCallback((msg) => {
    if (msg.type === "init") setCount(msg.selectionCount);
  }, []));

  return <button onClick={() => post({ type: "do-thing", factor: 0.818 })}>Resize</button>;
}
```

## Common messaging bugs

- **Forgot the `pluginMessage` wrapper.** The other side never receives anything, with no error. Symptom: dead silence.
- **Sent a node reference instead of plain data.** The UI receives `{}` or `null`. Always serialize.
- **Sandbox closed before UI message arrived.** If you `figma.closePlugin()` immediately after `figma.showUI()`, no UI exists. Only close on explicit user action.
- **Message handler re-registered on every render** (React). Use `useEffect` and clean up the listener in the return value.
- **Async work in `figma.ui.onmessage` not awaited.** If the user can trigger a second message before the first finishes, you'll get race conditions. Either disable the button while in flight (UI-side) or guard with a flag in the sandbox.
