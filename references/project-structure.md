# Project Structure Templates

Two project shapes. Pick based on the Decision Matrix in SKILL.md.

---

## Shape A — Bare-tsc (default)

Mirrors the official Figma quickstart 1:1. Use this whenever React/bundling isn't needed.

### Files

```
plugin-name/
├── manifest.json
├── package.json
├── tsconfig.json
├── code.ts
├── ui.html         (omit if no UI)
├── .eslintrc.json
├── .gitignore
└── README.md
```

### `package.json`

```json
{
  "name": "plugin-name",
  "version": "1.0.0",
  "description": "One-line description.",
  "scripts": {
    "build": "tsc",
    "watch": "tsc --watch",
    "lint": "eslint .",
    "lint:fix": "eslint . --fix",
    "typecheck": "tsc --noEmit"
  },
  "devDependencies": {
    "@figma/plugin-typings": "^1.100.0",
    "@figma/eslint-plugin-figma-plugins": "^0.16.0",
    "@typescript-eslint/eslint-plugin": "^7.18.0",
    "@typescript-eslint/parser": "^7.18.0",
    "eslint": "^8.57.0",
    "typescript": "^5.4.0"
  }
}
```

Pin to specific versions if reproducibility matters; `*` is fine for an initial scaffold and matches what the Figma "New plugin" wizard generates.

> **Important:** ESLint v9 dropped support for `.eslintrc.json` in favor of flat config (`eslint.config.js`), but `@figma/eslint-plugin-figma-plugins` still ships for the legacy format. Pin to `eslint: "^8.57.0"` until Figma's plugin updates to flat config. If you don't pin, `npm install` will pull v9 and lint will fail with "ESLint couldn't find an eslint.config.(js|mjs|cjs) file".

### `tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "es6",
    "module": "commonjs",
    "lib": ["es6"],
    "strict": true,
    "typeRoots": ["./node_modules/@types", "./node_modules/@figma"],
    "types": ["plugin-typings"]
  }
}
```

Note: `lib` is `["es6"]`, NOT `["es6", "dom"]`. The sandbox has no DOM. If you add `dom`, TypeScript will let you write `document.querySelector` in `code.ts` and it will fail at runtime. Don't.

### `manifest.json` (no UI)

```json
{
  "name": "Plugin Name",
  "id": "REPLACE_AFTER_FIRST_LOAD",
  "api": "1.0.0",
  "main": "code.js",
  "editorType": ["figma"]
}
```

The `id` field is auto-assigned by Figma the first time you import the manifest. Leave the placeholder; do not invent an id.

### `manifest.json` (with UI)

```json
{
  "name": "Plugin Name",
  "id": "REPLACE_AFTER_FIRST_LOAD",
  "api": "1.0.0",
  "main": "code.js",
  "ui": "ui.html",
  "editorType": ["figma"]
}
```

### `manifest.json` (with network)

```json
{
  "name": "Plugin Name",
  "id": "REPLACE_AFTER_FIRST_LOAD",
  "api": "1.0.0",
  "main": "code.js",
  "ui": "ui.html",
  "editorType": ["figma"],
  "networkAccess": {
    "allowedDomains": ["https://api.example.com"],
    "reasoning": "Used to fetch X for Y."
  }
}
```

`reasoning` is required when publishing to Community; include it from day one.

### `code.ts` (no UI — single-shot action)

```ts
// Runs in Figma's plugin sandbox. No DOM, no fetch (unless declared in manifest).

const selection = figma.currentPage.selection;

if (selection.length === 0) {
  figma.notify("Please select something first.", { error: true });
  figma.closePlugin();
} else {
  // ... do the thing ...
  figma.notify(`Did the thing to ${selection.length} item(s).`);
  figma.closePlugin();
}
```

### `code.ts` (with UI)

```ts
figma.showUI(__html__, { width: 280, height: 200, themeColors: true });

figma.ui.onmessage = async (msg: { type: string; [k: string]: unknown }) => {
  if (msg.type === "do-thing") {
    // ... do the thing using msg fields ...
    figma.notify("Done.");
  } else if (msg.type === "close") {
    figma.closePlugin();
  }
};

// Optional: send initial state to the UI
figma.ui.postMessage({
  type: "init",
  selectionCount: figma.currentPage.selection.length,
});

// Optional: react to selection changes while the plugin is open
figma.on("selectionchange", () => {
  figma.ui.postMessage({
    type: "selection-changed",
    count: figma.currentPage.selection.length,
  });
});
```

`themeColors: true` gives the UI access to Figma's CSS color variables (`--figma-color-bg`, `--figma-color-text`, etc.) for automatic dark/light mode.

### `ui.html` (plain HTML/CSS/JS)

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {
      font: 12px -apple-system, BlinkMacSystemFont, "Inter", sans-serif;
      background: var(--figma-color-bg);
      color: var(--figma-color-text);
      padding: 12px;
      margin: 0;
    }
    button {
      background: var(--figma-color-bg-brand);
      color: var(--figma-color-text-onbrand);
      border: 0;
      border-radius: 6px;
      padding: 8px 12px;
      font: inherit;
      cursor: pointer;
      width: 100%;
    }
    button:hover { background: var(--figma-color-bg-brand-hover); }
    button.secondary {
      background: var(--figma-color-bg-secondary);
      color: var(--figma-color-text);
    }
    .row { display: flex; gap: 8px; margin-top: 8px; }
  </style>
</head>
<body>
  <p id="status">Ready.</p>
  <div class="row">
    <button id="go">Do the thing</button>
    <button id="cancel" class="secondary">Cancel</button>
  </div>

  <script>
    document.getElementById('go').onclick = () => {
      parent.postMessage({ pluginMessage: { type: 'do-thing' } }, '*');
    };
    document.getElementById('cancel').onclick = () => {
      parent.postMessage({ pluginMessage: { type: 'close' } }, '*');
    };

    window.onmessage = (event) => {
      const msg = event.data.pluginMessage;
      if (!msg) return;
      if (msg.type === 'init') {
        document.getElementById('status').textContent =
          `${msg.selectionCount} item(s) selected.`;
      } else if (msg.type === 'selection-changed') {
        document.getElementById('status').textContent =
          `${msg.count} item(s) selected.`;
      }
    };
  </script>
</body>
</html>
```

Note the wrapping object: `{ pluginMessage: { ... } }` going out, `event.data.pluginMessage` coming in. That's the contract — don't drop the wrapper or messages won't deliver.

### `.eslintrc.json`

```json
{
  "extends": [
    "eslint:recommended",
    "plugin:@typescript-eslint/recommended",
    "plugin:@figma/figma-plugins/recommended"
  ],
  "parser": "@typescript-eslint/parser",
  "parserOptions": { "project": "./tsconfig.json" },
  "root": true,
  "ignorePatterns": ["code.js", "code.js.map", "node_modules/", "dist/"],
  "rules": {
    "@typescript-eslint/no-unused-vars": ["error", {
      "argsIgnorePattern": "^_",
      "varsIgnorePattern": "^_",
      "caughtErrorsIgnorePattern": "^_"
    }]
  }
}
```

`ignorePatterns` is critical: without it, ESLint will try to lint the compiled `code.js` after a build and fail with "TSConfig does not include this file" because `tsconfig.json` only sees `.ts`. The same applies to esbuild projects — ignore `dist/`.

### `.gitignore`

```
node_modules/
code.js
code.js.map
dist/
.DS_Store
```

### `README.md`

Always include one. Minimum sections: what it does, how to install (`npm install`, then import manifest in Figma desktop), how to develop (`npm run watch`), how to use (what to select + which menu item).

---

## Shape B — esbuild + React

Use when: React is needed, the UI imports npm packages, or `code.ts` itself needs to import from `node_modules`.

### Files

```
plugin-name/
├── manifest.json
├── package.json
├── tsconfig.json
├── esbuild.config.mjs
├── src/
│   ├── code.ts
│   └── ui/
│       ├── index.tsx
│       ├── App.tsx
│       └── ui.html
├── dist/                 ← gitignored, build output
├── .eslintrc.json
├── .gitignore
└── README.md
```

### `package.json`

```json
{
  "name": "plugin-name",
  "version": "1.0.0",
  "scripts": {
    "build": "node esbuild.config.mjs",
    "watch": "node esbuild.config.mjs --watch",
    "lint": "eslint .",
    "typecheck": "tsc --noEmit"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0"
  },
  "devDependencies": {
    "@figma/plugin-typings": "^1.100.0",
    "@figma/eslint-plugin-figma-plugins": "^0.16.0",
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@typescript-eslint/eslint-plugin": "^7.18.0",
    "@typescript-eslint/parser": "^7.18.0",
    "esbuild": "^0.20.0",
    "eslint": "^8.57.0",
    "typescript": "^5.4.0"
  }
}
```

### `esbuild.config.mjs`

```js
import esbuild from "esbuild";
import { copyFileSync, mkdirSync } from "fs";

const watch = process.argv.includes("--watch");

mkdirSync("dist", { recursive: true });
copyFileSync("src/ui/ui.html", "dist/ui.html");

const common = {
  bundle: true,
  minify: !watch,
  sourcemap: watch,
  target: "es2017",
  logLevel: "info",
};

const sandboxBuild = {
  ...common,
  entryPoints: ["src/code.ts"],
  outfile: "dist/code.js",
  // The sandbox runs in a Figma-specific environment, not a browser.
  // Don't bundle browser polyfills.
  platform: "neutral",
};

const uiBuild = {
  ...common,
  entryPoints: ["src/ui/index.tsx"],
  outfile: "dist/ui.js",
  platform: "browser",
  format: "iife",
};

if (watch) {
  const sandboxCtx = await esbuild.context(sandboxBuild);
  const uiCtx = await esbuild.context(uiBuild);
  await Promise.all([sandboxCtx.watch(), uiCtx.watch()]);
  console.log("Watching for changes…");
} else {
  await Promise.all([esbuild.build(sandboxBuild), esbuild.build(uiBuild)]);
}
```

### `manifest.json`

```json
{
  "name": "Plugin Name",
  "id": "REPLACE_AFTER_FIRST_LOAD",
  "api": "1.0.0",
  "main": "dist/code.js",
  "ui": "dist/ui.html",
  "editorType": ["figma"]
}
```

Note `main` and `ui` point into `dist/`, not `src/`.

### `src/ui/ui.html`

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body { margin: 0; background: var(--figma-color-bg); color: var(--figma-color-text); }
  </style>
</head>
<body>
  <div id="root"></div>
  <script src="ui.js"></script>
</body>
</html>
```

### `src/ui/index.tsx`

```tsx
import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";

const container = document.getElementById("root")!;
createRoot(container).render(<App />);
```

### `src/ui/App.tsx`

```tsx
import React, { useEffect, useState } from "react";

type SandboxMessage =
  | { type: "init"; selectionCount: number }
  | { type: "selection-changed"; count: number };

export function App() {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const handler = (event: MessageEvent) => {
      const msg = event.data.pluginMessage as SandboxMessage | undefined;
      if (!msg) return;
      if (msg.type === "init") setCount(msg.selectionCount);
      if (msg.type === "selection-changed") setCount(msg.count);
    };
    window.addEventListener("message", handler);
    return () => window.removeEventListener("message", handler);
  }, []);

  const post = (type: string, payload: object = {}) => {
    parent.postMessage({ pluginMessage: { type, ...payload } }, "*");
  };

  return (
    <div style={{ padding: 12, font: "12px sans-serif" }}>
      <p>{count} item(s) selected.</p>
      <button onClick={() => post("do-thing")}>Do the thing</button>
    </div>
  );
}
```

### `tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "es2017",
    "module": "esnext",
    "moduleResolution": "node",
    "lib": ["es2017", "dom"],
    "jsx": "react-jsx",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "typeRoots": ["./node_modules/@types", "./node_modules/@figma"],
    "types": ["plugin-typings"]
  },
  "include": ["src/**/*"]
}
```

Here `lib` includes `dom` because the UI side needs it. `code.ts` will still be type-checked against the Plugin API typings — but be careful: with `dom` in lib, TypeScript won't catch you accidentally using browser APIs in `code.ts`. Mitigate by keeping sandbox code pure and reviewing carefully.

For stricter separation, you can split into two tsconfigs (`tsconfig.sandbox.json` without `dom`, `tsconfig.ui.json` with `dom`) and reference them from a root `tsconfig.json`. Worth doing for serious projects.

### `.gitignore`

```
node_modules/
dist/
.DS_Store
```

---

## Common scaffolding mistakes to avoid

- **Using `localStorage` in `code.ts`** — doesn't exist. Use `figma.clientStorage`.
- **Adding `"dom"` to `lib` in the bare-tsc tsconfig** — lets you write code that compiles but crashes at runtime.
- **Pointing manifest `main` at `code.ts`** — must be the compiled `.js`.
- **Forgetting `api: "1.0.0"`** — manifest is rejected without it.
- **`editorType` as a string instead of array** — manifest is rejected.
- **`networkAccess` missing when the plugin makes a fetch** — request is silently blocked at runtime; symptom is `fetch` rejecting with a CORS-like error.
- **Inventing an `id`** — let Figma assign it on first import.
