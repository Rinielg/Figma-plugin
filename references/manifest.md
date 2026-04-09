# manifest.json Reference

The manifest is the contract between your plugin and Figma. Errors here cause silent failures or rejection at import. Copy from a template; don't write from memory.

## Fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | string | yes | What the user sees in the Plugins menu. |
| `id` | string | yes | Auto-assigned by Figma on first import. Leave a placeholder; do not invent. |
| `api` | string | yes | Plugin API version. Currently `"1.0.0"`. |
| `main` | string | yes | Path to compiled sandbox JS, **relative to manifest.json**. |
| `ui` | string \| object | no | Path to UI HTML. Object form maps a name to a path for plugins with multiple UI windows. Most plugins use the string form. |
| `editorType` | string[] | yes | Array, not string. Allowed values: `"figma"`, `"figjam"`, `"dev"`, `"slides"`. Multiple allowed: `["figma", "figjam"]`. |
| `networkAccess` | object | only if making external requests | See below. |
| `permissions` | string[] | depends on features used | E.g. `["currentuser"]` to read `figma.currentUser`. |
| `relaunchButtons` | object[] | no | Lets the plugin add "Relaunch" buttons attached to nodes. Advanced. |
| `parameters` | object[] | no | Quick Action parameters — lets the user pass arguments via Cmd+/ before the plugin even opens. |
| `parameterOnly` | boolean | no | If true, plugin runs *only* via parameter mode (no UI). |
| `enableProposedApi` | boolean | no | Opt into experimental APIs. Don't ship with this true. |
| `documentAccess` | string | no | `"dynamic-page"` to opt into the lazy page-loading model. Required for some newer APIs. |
| `capabilities` | string[] | no | E.g. `["inspect"]` for Dev Mode plugins that contribute to the inspect panel. |

## `networkAccess`

```json
"networkAccess": {
  "allowedDomains": ["https://api.example.com", "https://*.example.com"],
  "reasoning": "Used to fetch translation suggestions from Example's API.",
  "devAllowedDomains": ["http://localhost:3000"]
}
```

- `allowedDomains` — exact origins (with scheme) the plugin may `fetch`. Wildcard subdomains allowed. `["none"]` explicitly forbids all network. `["*"]` allows all (discouraged, will be flagged in Community review).
- `reasoning` — required when publishing to Community. Write it now, not later.
- `devAllowedDomains` — additional domains permitted only during local development. Useful for `localhost`.

## Editor type matrix

| Editor | `editorType` value | Notes |
|---|---|---|
| Figma Design | `"figma"` | The default. Full Plugin API. |
| FigJam | `"figjam"` | Different node types: `StickyNode`, `ConnectorNode`, `ShapeWithTextNode`, `StampNode`, etc. See `editor-types.md`. |
| Dev Mode | `"dev"` | Largely read-only. Often combined with `"capabilities": ["inspect"]` and `"capabilities": ["codegen"]`. |
| Slides | `"slides"` | Slide-level operations. `SlideNode`, `SlideRowNode`. |

A single plugin can list multiple types. The Plugin API exposes `figma.editorType` at runtime so you can branch on it.

## Parameters (Quick Actions)

```json
"parameters": [
  {
    "name": "Count",
    "key": "count",
    "description": "How many rectangles to create",
    "allowFreeform": true
  }
],
"parameterOnly": false
```

In `code.ts`:

```ts
figma.parameters.on("input", ({ key, query, result }) => {
  if (key === "count") {
    result.setSuggestions(["1", "5", "10", "25"].filter(s => s.startsWith(query)));
  }
});

figma.on("run", ({ parameters }) => {
  const count = parseInt(parameters?.count ?? "1", 10);
  // ... do the thing ...
  figma.closePlugin();
});
```

## Common manifest mistakes

- `editorType: "figma"` — must be an array.
- `main: "code.ts"` — must be the compiled JS path.
- Missing `api` field — manifest rejected.
- `networkAccess` missing while `code.ts` calls `fetch` — request fails at runtime with a confusing error.
- Hand-written `id` — replaced by Figma anyway, but if you write a malformed one, import may fail.
- Path uses backslashes on Windows — use forward slashes always.
