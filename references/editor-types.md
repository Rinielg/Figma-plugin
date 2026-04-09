# Editor Type Quirks

The Plugin API is mostly the same across editor types, but each has differences worth knowing. Read this section for the specific editor type(s) your plugin targets.

## Detecting at runtime

```ts
if (figma.editorType === "figma") { /* ... */ }
else if (figma.editorType === "figjam") { /* ... */ }
else if (figma.editorType === "dev") { /* ... */ }
else if (figma.editorType === "slides") { /* ... */ }
```

A multi-editor plugin (`"editorType": ["figma", "figjam"]`) should branch like this for any logic that uses editor-specific APIs.

---

## Figma Design (`"figma"`)

The default. Full Plugin API. Everything in `plugin-api-cheatsheet.md` applies. No special considerations.

---

## FigJam (`"figjam"`)

FigJam has its own node types not present in Figma Design. Don't assume the design-side types exist.

### FigJam-specific node types

- **`StickyNode`** — sticky notes. Properties: `text` (a sub-`TextSublayerNode` with `characters`), `authorVisible`, `authorName`. Created via `figma.createSticky()`.
- **`ConnectorNode`** — arrows/lines connecting two endpoints. Properties: `connectorStart`, `connectorEnd`, `connectorLineType`, `connectorStartStrokeCap`, `connectorEndStrokeCap`. Created via `figma.createConnector()`.
- **`ShapeWithTextNode`** — labeled shapes (squares, circles, etc. with text inside). Properties: `shapeType`, `text`. Created via `figma.createShapeWithText()`.
- **`StampNode`** — voting stamps.
- **`HighlightNode`** — text highlight marks.
- **`WashiTapeNode`** — decorative tape.
- **`TableNode`** with `TableCellNode` children.
- **`CodeBlockNode`** — code snippets.
- **`SectionNode`** — region groupings (also exists in Figma Design now).

### Creating a sticky note

```ts
const sticky = figma.createSticky();
await figma.loadFontAsync({ family: "Inter", style: "Medium" }); // sticky text needs a font
sticky.text.characters = "Hello FigJam!";
sticky.x = 0;
sticky.y = 0;
figma.currentPage.appendChild(sticky);
```

Sticky text uses a sub-node — set `sticky.text.characters`, not `sticky.characters`.

### Creating a connector

```ts
const connector = figma.createConnector();
connector.connectorStart = { endpointNodeId: nodeA.id, magnet: "AUTO" };
connector.connectorEnd = { endpointNodeId: nodeB.id, magnet: "AUTO" };
connector.connectorLineType = "ELBOWED"; // or "STRAIGHT"
```

Magnets: `"AUTO"`, `"TOP"`, `"BOTTOM"`, `"LEFT"`, `"RIGHT"`, `"CENTER"`.

### Things that don't work in FigJam

- Auto-layout (`layoutMode`) — FigJam frames don't have it.
- Components — there are no `ComponentNode` / `InstanceNode` in FigJam.
- Variables — FigJam has limited variable support; check `figma.variables` availability before using.

---

## Dev Mode (`"dev"`)

Dev Mode plugins are largely **read-only**. They're meant for inspecting designs and generating handoff artifacts, not for editing.

### Capabilities

```json
"editorType": ["dev"],
"capabilities": ["inspect", "codegen"]
```

- `"inspect"` — plugin contributes a tab to the right-side inspect panel.
- `"codegen"` — plugin contributes a code block to the inspect panel for the selected node (e.g. "show me this Figma frame as Tailwind").

### Codegen plugins

Register a codegen handler:

```ts
figma.codegen.on("generate", async (event) => {
  const node = event.node;
  const code = generateCodeFor(node); // your logic
  return [
    {
      title: "MyFramework",
      code,
      language: "TYPESCRIPT", // or HTML, CSS, JSON, JAVASCRIPT, ...
    },
  ];
});
```

### What you can't do in Dev Mode

- Mutate nodes (`node.x = 5` will throw or be ignored).
- Create nodes (`figma.createRectangle()` will throw).
- Open a UI in the standard sense (Dev Mode plugins use the inspect panel surface).

If you need to support both Design and Dev Mode, branch on `figma.editorType` and skip the mutating code paths in dev.

---

## Slides (`"slides"`)

Slides plugins target Figma Slides presentations. New surface as of recent Figma releases.

### Slides-specific node types

- **`SlideNode`** — a single slide. Has `name`, `backgroundColor`, etc.
- **`SlideRowNode`** — a row of slides in the slide grid view.

### Iterating slides

```ts
for (const slide of figma.currentPage.children) {
  if (slide.type === "SLIDE") {
    console.log(slide.name);
  }
}
```

Slides plugins can also create regular shapes/text inside a slide (the slide itself is a frame-like container).

### Things to check

The Slides API surface is newer and smaller than Design's. For anything beyond basic slide operations, check the official docs at https://developers.figma.com/docs/plugins/api/api-reference/ before assuming an API exists.

---

## Multi-editor plugins

When your plugin targets more than one editor:

1. Always branch on `figma.editorType` before calling editor-specific APIs.
2. Test in each editor — bugs in one don't show up in another.
3. Use feature detection (`"createSticky" in figma`) over editor type checks when possible — it's robust to editor type evolution.
4. The manifest's `editorType` array determines where the plugin appears in the menu; runtime branching determines what it does.
