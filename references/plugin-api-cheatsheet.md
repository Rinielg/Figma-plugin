# Plugin API Cheatsheet

Copy-pasteable patterns for the operations that come up over and over. Lives in `code.ts` (the sandbox). For anything not here, fetch the official docs at https://developers.figma.com/docs/plugins/api/api-reference/.

## The `figma` global

Available everywhere in `code.ts`. Top-level properties you'll use most:

- `figma.currentPage` — the active page node
- `figma.currentPage.selection` — readonly array of selected nodes
- `figma.root` — the document node
- `figma.viewport` — pan/zoom controls
- `figma.ui` — UI iframe controls
- `figma.clientStorage` — async per-user key/value store
- `figma.notify(msg, options?)` — toast
- `figma.closePlugin(msg?)` — terminate the plugin
- `figma.editorType` — `"figma"` | `"figjam"` | `"dev"` | `"slides"` at runtime
- `figma.command` — the menu command that launched the plugin (for plugins with multiple menu entries)

## Reading the selection

```ts
const sel = figma.currentPage.selection;

if (sel.length === 0) {
  figma.notify("Nothing selected.", { error: true });
  figma.closePlugin();
  return; // optional, closePlugin already terminates
}

if (sel.length > 1) {
  figma.notify("Please select exactly one node.", { error: true });
  figma.closePlugin();
  return;
}

const node = sel[0];
```

## Type-narrowing on nodes

Every node has a `.type` discriminant. TypeScript narrows correctly when you check it.

```ts
const node = figma.currentPage.selection[0];

if (node.type === "FRAME" || node.type === "RECTANGLE" || node.type === "GROUP") {
  // node is now typed as FrameNode | RectangleNode | GroupNode
  node.resize(node.width * 0.818, node.height * 0.818);
} else {
  figma.notify(`Can't resize a ${node.type} with this plugin.`, { error: true });
}
```

Common type values: `"DOCUMENT"`, `"PAGE"`, `"FRAME"`, `"GROUP"`, `"COMPONENT"`, `"COMPONENT_SET"`, `"INSTANCE"`, `"RECTANGLE"`, `"ELLIPSE"`, `"POLYGON"`, `"STAR"`, `"VECTOR"`, `"TEXT"`, `"LINE"`, `"BOOLEAN_OPERATION"`, `"SLICE"`, `"STICKY"` (FigJam), `"CONNECTOR"` (FigJam), `"SHAPE_WITH_TEXT"` (FigJam), `"SLIDE"` (Slides).

## Node interfaces — what you can do with what

Mixins worth knowing (a node can implement many):

- `BaseNode` — `id`, `name`, `type`, `parent`, `remove()`
- `SceneNode` — anything visible on the canvas
- `LayoutMixin` — `x`, `y`, `width`, `height`, `rotation`, `resize()`, `resizeWithoutConstraints()`
- `GeometryMixin` — `fills`, `strokes`, `strokeWeight`, `dashPattern`
- `ChildrenMixin` — `children`, `appendChild()`, `insertChild()`, `findOne()`, `findAll()`, `findAllWithCriteria()`
- `ConstraintMixin` — `constraints` (for nodes inside auto-layout/frames)
- `BlendMixin` — `opacity`, `blendMode`, `effects`
- `CornerMixin` — `cornerRadius`
- `TextNode`-specific — `characters`, `fontName`, `fontSize`, `setRangeFontName`, `setRangeFills`

When in doubt, hover over the node in your IDE — Figma's typings file is exhaustive. If you can't see types, run `npm install` first.

## Resizing

```ts
// Proportional resize, preserves aspect ratio of children if it's a frame
node.resize(newWidth, newHeight);

// Resize but ignore layout constraints (faster, no children re-layout)
node.resizeWithoutConstraints(newWidth, newHeight);

// Multiply by a factor (the canonical scale-down example)
const factor = 0.818;
node.resize(node.width * factor, node.height * factor);
```

For multiple selected nodes:

```ts
for (const n of figma.currentPage.selection) {
  if ("resize" in n) {
    n.resize(n.width * 0.818, n.height * 0.818);
  }
}
```

The `"resize" in n` check is the cleanest way to test for `LayoutMixin` without listing every node type.

## Creating nodes

```ts
const rect = figma.createRectangle();
rect.x = 100;
rect.y = 100;
rect.resize(200, 100);
rect.fills = [{ type: "SOLID", color: { r: 1, g: 0.5, b: 0 } }];
figma.currentPage.appendChild(rect);

const frame = figma.createFrame();
const text = figma.createText();
const ellipse = figma.createEllipse();
const line = figma.createLine();
const star = figma.createStar();
const polygon = figma.createPolygon();
const component = figma.createComponent();
```

Created nodes are not on the page until you `appendChild` them somewhere.

Colors are objects: `{ r, g, b }` with each channel in `[0, 1]`, not `[0, 255]`. Add `a` for opacity, OR set `opacity` on the fill object.

## Text

Text requires loading the font first. This is the #1 source of plugin bugs.

```ts
const text = figma.createText();
await figma.loadFontAsync({ family: "Inter", style: "Regular" });
text.fontName = { family: "Inter", style: "Regular" };
text.characters = "Hello";
text.fontSize = 16;
figma.currentPage.appendChild(text);
```

To modify existing text, load **its** font:

```ts
if (node.type === "TEXT") {
  // Text can mix fonts across ranges. For safety, load every font in use.
  const fonts = node.getRangeAllFontNames(0, node.characters.length);
  await Promise.all(fonts.map(f => figma.loadFontAsync(f)));
  node.characters = "New text";
}
```

## Traversing the tree

```ts
// All descendants matching a predicate
const allFrames = figma.currentPage.findAll(n => n.type === "FRAME");

// Faster, indexed search (uses Figma's internal index)
const allText = figma.currentPage.findAllWithCriteria({ types: ["TEXT"] });

// First match only
const hero = figma.currentPage.findOne(n => n.name === "Hero");
```

Prefer `findAllWithCriteria` over `findAll` when filtering by type — it's much faster on large pages.

For documents with many pages, opt into the dynamic-page model in `manifest.json` (`"documentAccess": "dynamic-page"`) and `await figma.loadAllPagesAsync()` before traversing across pages.

## Notifications

```ts
figma.notify("Saved.");
figma.notify("Something went wrong.", { error: true });
figma.notify("Working…", { timeout: Infinity }); // sticky toast
const handler = figma.notify("Click to undo", {
  button: { text: "Undo", action: () => doUndo() },
  timeout: 8000,
});
handler.cancel(); // dismiss programmatically
```

Always notify on errors. Silent failures confuse users.

## Persistent storage

`figma.clientStorage` is per-user, async, and the only sandbox-side persistence. Data is scoped to your plugin.

```ts
await figma.clientStorage.setAsync("apiKey", "sk-…");
const key = await figma.clientStorage.getAsync("apiKey"); // string | undefined
await figma.clientStorage.deleteAsync("apiKey");
const allKeys = await figma.clientStorage.keysAsync();
```

Storage limit: ~5MB per plugin per user. For larger data, use a backend.

For data scoped to a specific node (e.g. plugin-specific metadata on a frame), use `setPluginData`/`getPluginData`:

```ts
node.setPluginData("color-token", "primary-500");
const token = node.getPluginData("color-token"); // "" if not set
```

This survives across users and is saved in the document. For data shared across plugins by namespace, use `setSharedPluginData(namespace, key, value)`.

## Network requests

Only works if `networkAccess` is declared in the manifest. `fetch` lives in the **sandbox** in modern Plugin API versions, but if you hit issues, do the request from the UI (which always has `fetch`) and post the result to the sandbox.

```ts
// In code.ts (preferred when manifest declares networkAccess)
const res = await fetch("https://api.example.com/items");
const data = await res.json();
```

Or from the UI:

```ts
// ui.html
const res = await fetch("https://api.example.com/items");
const data = await res.json();
parent.postMessage({ pluginMessage: { type: "items-loaded", data } }, "*");
```

## Closing the plugin

```ts
figma.closePlugin();             // silent close
figma.closePlugin("Done!");      // close with a final toast
```

**Critical:** never call `closePlugin()` before `await`-ing pending async work. The plugin process terminates immediately and any in-flight operations are cancelled. Pattern:

```ts
async function run() {
  await figma.loadFontAsync({ family: "Inter", style: "Regular" });
  // ... do work ...
  figma.closePlugin("Done!");
}
run();
```

For UI-driven plugins, only close in response to an explicit user action (a "Done" button or `msg.type === "close"`), not at the end of `code.ts` initialization — that would close before the UI even appears.

## Undo grouping

Multiple operations are grouped into a single undo step automatically per plugin run. To explicitly commit a step mid-run:

```ts
figma.commitUndo();
```

## Viewport

```ts
figma.viewport.scrollAndZoomIntoView([node]);
figma.viewport.center = { x: 0, y: 0 };
figma.viewport.zoom = 1;
```

Useful after creating new nodes — scroll the user to where the action happened.

## Reading the current user

Requires `"permissions": ["currentuser"]` in the manifest.

```ts
const user = figma.currentUser;
console.log(user?.name, user?.id, user?.photoUrl);
```

## Common gotchas

- **`fills` and `strokes` are readonly arrays.** To modify, clone and reassign:
  ```ts
  const fills = JSON.parse(JSON.stringify(node.fills));
  fills[0].color.r = 1;
  node.fills = fills;
  ```
- **Coordinates are in the parent's coordinate space**, not absolute. Use `absoluteTransform` / `absoluteBoundingBox` for global positioning.
- **`node.parent` can be `null`** for nodes you just created and haven't appended.
- **Removed nodes throw on access.** Check `node.removed` before reading properties of nodes you cached earlier.
- **Auto-layout frames ignore manual `x`/`y` on children.** Reorder via `parent.insertChild(index, child)` instead.
