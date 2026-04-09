#!/usr/bin/env python3
"""
scaffold.py — Scaffold a new Figma plugin folder.

Usage:
  python scaffold.py --name "Resize 0.818" --shape bare --editor-type figma --with-ui
  python scaffold.py --name "Sticky Sorter" --shape esbuild --editor-type figjam --with-ui --with-network
  python scaffold.py --name "Renamer" --shape bare --editor-type figma

Args:
  --name           Display name (also used as the folder name, slugified)
  --shape          'bare' (tsc only) or 'esbuild' (esbuild + React)
  --editor-type    Comma-separated: figma,figjam,dev,slides
  --with-ui        Include a UI HTML file (and React entry for esbuild)
  --with-network   Include networkAccess in the manifest (placeholder domain)
  --out            Output directory. Default: current directory.

After scaffolding, the script prints next steps. The plugin is NOT compiled
or installed yet — Claude should fill in code.ts (and ui.html / App.tsx if
applicable) with the actual logic, then run validate.sh.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s or "figma-plugin"


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"  + {path}")


def manifest(name: str, editor_types: list[str], with_ui: bool, with_network: bool, esbuild: bool) -> dict:
    main_path = "dist/code.js" if esbuild else "code.js"
    ui_path = "dist/ui.html" if esbuild else "ui.html"
    m = {
        "name": name,
        "id": "REPLACE_AFTER_FIRST_LOAD",
        "api": "1.0.0",
        "main": main_path,
        "editorType": editor_types,
    }
    if with_ui:
        m["ui"] = ui_path
    if with_network:
        m["networkAccess"] = {
            "allowedDomains": ["https://api.example.com"],
            "reasoning": "TODO: replace placeholder domain and write a real reason before publishing.",
        }
    return m


def scaffold_bare(out: Path, name: str, editor_types: list[str], with_ui: bool, with_network: bool):
    pkg = {
        "name": slugify(name),
        "version": "1.0.0",
        "description": "",
        "scripts": {
            "build": "tsc",
            "watch": "tsc --watch",
            "lint": "eslint .",
            "lint:fix": "eslint . --fix",
            "typecheck": "tsc --noEmit",
        },
        "devDependencies": {
            "@figma/plugin-typings": "^1.100.0",
            "@figma/eslint-plugin-figma-plugins": "^0.16.0",
            "@typescript-eslint/eslint-plugin": "^7.18.0",
            "@typescript-eslint/parser": "^7.18.0",
            "eslint": "^8.57.0",
            "typescript": "^5.4.0",
        },
    }
    write(out / "package.json", json.dumps(pkg, indent=2) + "\n")

    tsconfig = {
        "compilerOptions": {
            "target": "es6",
            "module": "commonjs",
            "lib": ["es6"],
            "strict": True,
            "typeRoots": ["./node_modules/@types", "./node_modules/@figma"],
            "types": ["plugin-typings"],
        }
    }
    write(out / "tsconfig.json", json.dumps(tsconfig, indent=2) + "\n")

    write(
        out / "manifest.json",
        json.dumps(manifest(name, editor_types, with_ui, with_network, esbuild=False), indent=2) + "\n",
    )

    eslintrc = {
        "extends": [
            "eslint:recommended",
            "plugin:@typescript-eslint/recommended",
            "plugin:@figma/figma-plugins/recommended",
        ],
        "parser": "@typescript-eslint/parser",
        "parserOptions": {"project": "./tsconfig.json"},
        "root": True,
        "ignorePatterns": ["code.js", "code.js.map", "node_modules/", "dist/"],
        "rules": {
            "@typescript-eslint/no-unused-vars": [
                "error",
                {
                    "argsIgnorePattern": "^_",
                    "varsIgnorePattern": "^_",
                    "caughtErrorsIgnorePattern": "^_",
                },
            ]
        },
    }
    write(out / ".eslintrc.json", json.dumps(eslintrc, indent=2) + "\n")

    write(out / ".gitignore", "node_modules/\ncode.js\ncode.js.map\ndist/\n.DS_Store\n")

    if with_ui:
        code_ts = '''// Sandbox entry. Talks to ui.html via postMessage.
figma.showUI(__html__, { width: 280, height: 220, themeColors: true });

figma.ui.postMessage({
  type: "init",
  selectionCount: figma.currentPage.selection.length,
});

figma.on("selectionchange", () => {
  figma.ui.postMessage({
    type: "selection-changed",
    count: figma.currentPage.selection.length,
  });
});

figma.ui.onmessage = async (msg: { type: string; [k: string]: unknown }) => {
  if (msg.type === "do-thing") {
    // TODO: implement the action
    figma.notify("Done.");
  } else if (msg.type === "close") {
    figma.closePlugin();
  }
};
'''
        ui_html = '''<!DOCTYPE html>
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
          msg.selectionCount + ' item(s) selected.';
      } else if (msg.type === 'selection-changed') {
        document.getElementById('status').textContent =
          msg.count + ' item(s) selected.';
      }
    };
  </script>
</body>
</html>
'''
        write(out / "code.ts", code_ts)
        write(out / "ui.html", ui_html)
    else:
        code_ts = '''// Sandbox entry. No UI — runs once and closes.
const sel = figma.currentPage.selection;

if (sel.length === 0) {
  figma.notify("Please select something first.", { error: true });
  figma.closePlugin();
} else {
  // TODO: implement the action
  figma.notify("Done with " + sel.length + " item(s).");
  figma.closePlugin();
}
'''
        write(out / "code.ts", code_ts)


def scaffold_esbuild(out: Path, name: str, editor_types: list[str], with_ui: bool, with_network: bool):
    pkg = {
        "name": slugify(name),
        "version": "1.0.0",
        "description": "",
        "scripts": {
            "build": "node esbuild.config.mjs",
            "watch": "node esbuild.config.mjs --watch",
            "lint": "eslint .",
            "typecheck": "tsc --noEmit",
        },
        "dependencies": {"react": "^18.2.0", "react-dom": "^18.2.0"} if with_ui else {},
        "devDependencies": {
            "@figma/plugin-typings": "^1.100.0",
            "@figma/eslint-plugin-figma-plugins": "^0.16.0",
            "@typescript-eslint/eslint-plugin": "^7.18.0",
            "@typescript-eslint/parser": "^7.18.0",
            "esbuild": "^0.20.0",
            "eslint": "^8.57.0",
            "typescript": "^5.4.0",
            **({"@types/react": "^18.2.0", "@types/react-dom": "^18.2.0"} if with_ui else {}),
        },
    }
    write(out / "package.json", json.dumps(pkg, indent=2) + "\n")

    tsconfig = {
        "compilerOptions": {
            "target": "es2017",
            "module": "esnext",
            "moduleResolution": "node",
            "lib": ["es2017", "dom"],
            "jsx": "react-jsx",
            "strict": True,
            "esModuleInterop": True,
            "skipLibCheck": True,
            "typeRoots": ["./node_modules/@types", "./node_modules/@figma"],
            "types": ["plugin-typings"],
        },
        "include": ["src/**/*"],
    }
    write(out / "tsconfig.json", json.dumps(tsconfig, indent=2) + "\n")

    write(
        out / "manifest.json",
        json.dumps(manifest(name, editor_types, with_ui, with_network, esbuild=True), indent=2) + "\n",
    )

    esbuild_cfg = '''import esbuild from "esbuild";
import { copyFileSync, mkdirSync, existsSync } from "fs";

const watch = process.argv.includes("--watch");
mkdirSync("dist", { recursive: true });
if (existsSync("src/ui/ui.html")) {
  copyFileSync("src/ui/ui.html", "dist/ui.html");
}

const common = { bundle: true, minify: !watch, sourcemap: watch, target: "es2017", logLevel: "info" };

const sandboxBuild = { ...common, entryPoints: ["src/code.ts"], outfile: "dist/code.js", platform: "neutral" };
const uiBuild = { ...common, entryPoints: ["src/ui/index.tsx"], outfile: "dist/ui.js", platform: "browser", format: "iife" };

const builds = [sandboxBuild];
if (existsSync("src/ui/index.tsx")) builds.push(uiBuild);

if (watch) {
  const ctxs = await Promise.all(builds.map(b => esbuild.context(b)));
  await Promise.all(ctxs.map(c => c.watch()));
  console.log("Watching for changes…");
} else {
  await Promise.all(builds.map(b => esbuild.build(b)));
}
'''
    write(out / "esbuild.config.mjs", esbuild_cfg)

    write(out / ".gitignore", "node_modules/\ndist/\n.DS_Store\n")

    eslintrc = {
        "extends": [
            "eslint:recommended",
            "plugin:@typescript-eslint/recommended",
            "plugin:@figma/figma-plugins/recommended",
        ],
        "parser": "@typescript-eslint/parser",
        "parserOptions": {"project": "./tsconfig.json"},
        "root": True,
        "ignorePatterns": ["dist/", "node_modules/", "esbuild.config.mjs"],
        "rules": {
            "@typescript-eslint/no-unused-vars": ["error", {"argsIgnorePattern": "^_", "varsIgnorePattern": "^_"}],
        },
    }
    write(out / ".eslintrc.json", json.dumps(eslintrc, indent=2) + "\n")

    code_ts = '''// Sandbox entry.
figma.showUI(__html__, { width: 320, height: 240, themeColors: true });

figma.ui.postMessage({
  type: "init",
  selectionCount: figma.currentPage.selection.length,
});

figma.on("selectionchange", () => {
  figma.ui.postMessage({
    type: "selection-changed",
    count: figma.currentPage.selection.length,
  });
});

figma.ui.onmessage = async (msg: { type: string; [k: string]: unknown }) => {
  if (msg.type === "do-thing") {
    // TODO: implement
    figma.notify("Done.");
  } else if (msg.type === "close") {
    figma.closePlugin();
  }
};
'''
    write(out / "src" / "code.ts", code_ts)

    if with_ui:
        ui_html = '''<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>body { margin: 0; background: var(--figma-color-bg); color: var(--figma-color-text); font: 12px sans-serif; }</style>
</head>
<body>
  <div id="root"></div>
  <script src="ui.js"></script>
</body>
</html>
'''
        write(out / "src" / "ui" / "ui.html", ui_html)

        index_tsx = '''import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";

const container = document.getElementById("root")!;
createRoot(container).render(<App />);
'''
        write(out / "src" / "ui" / "index.tsx", index_tsx)

        app_tsx = '''import React, { useEffect, useState } from "react";

export function App() {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const handler = (event: MessageEvent) => {
      const msg = event.data.pluginMessage;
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
    <div style={{ padding: 12 }}>
      <p>{count} item(s) selected.</p>
      <button onClick={() => post("do-thing")}>Do the thing</button>
      <button onClick={() => post("close")} style={{ marginLeft: 8 }}>Close</button>
    </div>
  );
}
'''
        write(out / "src" / "ui" / "App.tsx", app_tsx)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--shape", choices=["bare", "esbuild"], default="bare")
    p.add_argument("--editor-type", default="figma", help="Comma-separated: figma,figjam,dev,slides")
    p.add_argument("--with-ui", action="store_true")
    p.add_argument("--with-network", action="store_true")
    p.add_argument("--out", default=".")
    args = p.parse_args()

    editor_types = [e.strip() for e in args.editor_type.split(",") if e.strip()]
    valid = {"figma", "figjam", "dev", "slides"}
    bad = [e for e in editor_types if e not in valid]
    if bad:
        sys.exit(f"Invalid editor types: {bad}. Must be from {valid}.")

    out = Path(args.out) / slugify(args.name)
    if out.exists() and any(out.iterdir()):
        sys.exit(f"Refusing to scaffold into non-empty directory: {out}")
    out.mkdir(parents=True, exist_ok=True)

    print(f"Scaffolding {args.shape} plugin into {out}")
    if args.shape == "bare":
        scaffold_bare(out, args.name, editor_types, args.with_ui, args.with_network)
    else:
        scaffold_esbuild(out, args.name, editor_types, args.with_ui, args.with_network)

    readme = f"""# {args.name}

A Figma plugin.

## Develop

```bash
npm install
npm run watch        # rebuild on save
```

Then in Figma desktop: **Plugins → Development → Import plugin from manifest…** → select `manifest.json`.

Run via **Plugins → Development → {args.name}**.

## Validate

```bash
npm run typecheck
npm run lint
npm run build
```
"""
    write(out / "README.md", readme)

    print("\nDone. Next steps:")
    print(f"  1. cd {out}")
    print( "  2. npm install")
    print( "  3. Fill in code.ts (and UI files) with the actual logic")
    print( "  4. Run validate.sh from the plugin folder")
    print( "  5. Import manifest.json in Figma desktop")


if __name__ == "__main__":
    main()
