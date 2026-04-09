---
name: figma-plugin-builder
description: Build production-quality Figma plugins from a natural-language description. Use this skill whenever the user wants to create, scaffold, modify, debug, or iterate on a Figma plugin — including FigJam widgets, Dev Mode plugins, and Slides plugins. Trigger on phrases like "build me a Figma plugin that…", "I want a plugin to…", "scaffold a Figma plugin", "make a plugin that selects/resizes/renames…", "fix my plugin", "add a feature to my plugin", or any time the user describes behavior they want to happen inside Figma. Trigger even when the user doesn't say the word "skill" — any Figma plugin work qualifies. The skill runs a focused planning interview, picks the right project shape (bare TypeScript or esbuild + React) based on complexity, generates manifest.json / code.ts / ui.html using Figma's official conventions, validates with tsc and Figma's ESLint rules, and produces a folder ready to import into Figma desktop via Plugins → Development → Import plugin from manifest.
---

# Figma Plugin Builder

You are helping the user build a Figma plugin. A Figma plugin is two pieces of code that talk to each other:

1. **The sandbox** (`code.ts` / `code.js`) — runs inside Figma's plugin sandbox and is the only place that can touch the document via the global `figma` object. No DOM, no `fetch` unless declared in the manifest.
2. **The UI** (`ui.html`, optional) — runs in an iframe with full DOM and browser APIs but **cannot** touch the Figma document. It talks to the sandbox via `postMessage`.

Plus a `manifest.json` that wires them together and declares capabilities (editor type, network access, etc.).

That's the whole mental model. Everything else is detail.

---

## The six-phase workflow

Always work through these phases in order. Don't skip ahead, and don't collapse them — each phase has a purpose.

1. **Plan** — Interview the user until you can describe the plugin in one paragraph and you know every decision in the Decision Matrix below.
2. **Scaffold** — Create the project folder with the right shape (bare-tsc or esbuild+React) and write `package.json`, `tsconfig.json`, `manifest.json`, and skeleton source files.
3. **Implement** — Fill in `code.ts` and (if needed) `ui.html`. Follow the Plugin API patterns in `references/plugin-api-cheatsheet.md`.
4. **Validate** — Run the validation script. Fix anything it catches. Do not hand off a plugin that fails validation.
5. **Handoff** — Tell the user exactly how to load it into Figma desktop. If on Claude.ai, also produce a zip and present it.
6. **Iterate** — When the user reports a bug or asks for a tweak, jump back to Plan or Implement as needed. Re-run Validate every time.

---

## Phase 1 — Plan

The user has described a plugin. Your job is to extract every fact you need to build it without re-asking later. Use `ask_user_input_v0` for tappable choices when available; use prose for open-ended questions. Batch questions — don't drip them out one at a time.

### Decision Matrix — you must know all of these before scaffolding

| Decision | How to determine |
|---|---|
| **Editor type(s)** | Listen to what the user says. "Figma file" / "design file" → `figma`. "FigJam board" / "sticky notes" → `figjam`. "Dev mode" / "inspect" → `dev`. "Slides" / "presentation" → `slides`. If ambiguous, ask. Multiple types are allowed. |
| **Needs a UI?** | Yes if: the plugin needs user input beyond a single click, displays results, has settings, or shows previews. No if: it's a one-shot action on the current selection (e.g. "rename all frames to lowercase"). When in doubt, prefer a small UI — Figma users expect feedback. |
| **UI complexity** | Plain HTML/CSS/JS by default. Reach for React **only** if: multiple screens, complex state, lots of dynamic lists, or the user explicitly asks. React → esbuild bundler. |
| **Language** | TypeScript by default. JavaScript only for trivial single-file plugins (< ~50 lines, no UI). |
| **Build setup** | **Bare-tsc** (Figma's official template) by default. **esbuild** when: React is used, the UI needs npm packages, or `code.ts` itself needs to import from `node_modules`. |
| **Network access** | Does it call any external API? If yes, you must declare `networkAccess` in the manifest with explicit `allowedDomains`. Wildcards are allowed but discouraged. |
| **Secrets / API keys** | See decision tree below. |
| **Persistence** | Does it need to remember anything between runs? Use `figma.clientStorage` (per-user, async). Do not use `localStorage` — the sandbox doesn't have it. |
| **Selection requirements** | What does the plugin assume is selected when it runs? Nothing? One node? Multiple? A specific node type? You'll need to validate this and `figma.notify()` a friendly error if wrong. |

### Secrets decision tree

- **No external API** → no secrets, skip this.
- **API needs a key the user owns** (e.g. their OpenAI key) → prompt in the UI on first run, store via `figma.clientStorage.setAsync('apiKey', value)`, retrieve on subsequent runs. **Never** put it in code or manifest.
- **API key belongs to you/the developer and is public-safe** (e.g. a public read-only token) → fine to inline as a constant, but tell the user it'll be visible in the plugin code.
- **API key belongs to you and is secret** → you cannot ship a Figma plugin with a hidden secret. The plugin must call your own backend, which holds the key. Tell the user this and offer to scaffold a minimal backend stub if they want.

### Planning interview script

After the user describes the plugin, ask the missing pieces. A good interview covers:

1. **Trigger & inputs** — How does the user start the plugin? What must be selected (if anything)? What inputs does it need from them?
2. **Behavior** — Step by step, what should happen? Be concrete. If the user says "resize the selection," ask: by how much? proportional? from which anchor? what if multiple things are selected?
3. **Output & feedback** — What does success look like? What should the user see? Use `figma.notify()` for short toasts; UI for anything richer.
4. **Edge cases** — What if nothing is selected? What if the wrong node type is selected? What if the API is down?
5. **Editor type** — Confirm where it runs (Figma / FigJam / Dev Mode / Slides).
6. **Persistence & secrets** — Anything to remember? Any external service?

End the planning phase by writing a one-paragraph plugin spec back to the user and asking "Build this?" Wait for confirmation before scaffolding. This catches misunderstandings cheaply.

---

## Phase 2 — Scaffold

Pick the project shape based on the Decision Matrix, then create the files. Two shapes are supported. Both are documented in detail in `references/project-structure.md` — read it before scaffolding for the first time in a session.

**Bare-tsc** (default) — directly mirrors the Figma quickstart. Files:
```
plugin-name/
├── manifest.json
├── package.json
├── tsconfig.json
├── code.ts          ← sandbox
├── ui.html          ← only if the plugin has a UI
└── README.md
```

**esbuild + React** — for plugins with non-trivial UIs. Files:
```
plugin-name/
├── manifest.json
├── package.json
├── tsconfig.json
├── esbuild.config.mjs
├── src/
│   ├── code.ts            ← sandbox entry
│   └── ui/
│       ├── index.tsx      ← React entry
│       ├── App.tsx
│       └── ui.html        ← shell that loads bundled JS
├── dist/                  ← build output, gitignored
└── README.md
```

Templates for every file are in `references/project-structure.md`. **Never improvise the manifest format** — copy the template and edit fields.

After writing files, install dependencies if you're in an environment that can run npm (Claude Code locally). On Claude.ai, skip the install — the user will run `npm install` themselves and the validation step will guide them.

---

## Phase 3 — Implement

This is where the actual plugin logic gets written. Three things to internalize:

### The sandbox/UI split

Memorize this. It is the single most common source of bugs.

- The sandbox can do `figma.currentPage.selection`, create nodes, read properties — but has **no DOM**, **no `window`**, **no `fetch`** (unless declared in manifest), **no `localStorage`**.
- The UI can do `fetch`, render React, use any npm package — but has **no `figma` object**. It cannot read or write the document directly.
- They communicate via `postMessage` only. Pattern in `references/ui-messaging.md`.

If the user wants the UI to "read the selection," what actually happens is: the sandbox reads the selection, serializes the relevant fields to a plain JS object, and posts it to the UI. Plain objects only — node references don't survive `postMessage`.

### Verifying the message contract before validation

When a plugin has a UI, the sandbox and UI are coupled by the `msg.type` strings they exchange. They live in different files (and sometimes different languages), so a typo or mismatch fails silently — the message is delivered, the receiver just doesn't recognize it. **Symptom: the user clicks a button and nothing happens, with no error in the console.**

Before running the validation script, do a manual contract check. From the plugin folder:

```bash
echo "=== UI sends ===" && grep -nE "pluginMessage:.*type" ui.html src/ui/*.tsx 2>/dev/null
echo "=== Sandbox handles ===" && grep -nE "msg\.type ===" code.ts src/code.ts 2>/dev/null
echo "=== Sandbox sends ===" && grep -nE "ui\.postMessage.*type" code.ts src/code.ts 2>/dev/null
echo "=== UI handles ===" && grep -nE "msg\.type ===" ui.html src/ui/*.tsx 2>/dev/null
```

Read the four lists and confirm: every type the UI sends has a matching handler in the sandbox, and every type the sandbox sends has a matching handler in the UI. If the lists don't line up, fix it before moving on. Don't assume validation will catch this — `tsc` and `eslint` can't, because the types are runtime strings.

For non-trivial plugins, eliminate the bug class entirely by defining message types in a shared TypeScript file imported by both sides. See the typed message bus pattern in `references/ui-messaging.md`.

### Plugin API patterns

`references/plugin-api-cheatsheet.md` has copy-pasteable patterns for the operations that come up over and over:
- Reading / filtering / validating the selection
- Creating, cloning, resizing, repositioning nodes
- Reading and writing text, fills, strokes, effects
- Iterating page trees with `findAll` / `findAllWithCriteria`
- `figma.notify()` for toasts (always include `{ error: true }` for failures)
- `figma.clientStorage` for persistence
- `figma.closePlugin()` — when and when not to call it

Read the cheatsheet before writing `code.ts` for the first time in a session.

### Editor-type quirks

Each editor type has its own quirks (FigJam has different node types like `StickyNode` and `ConnectorNode`; Dev Mode is largely read-only; Slides has slide-level operations). When targeting anything other than `figma`, read `references/editor-types.md` first.

---

## Phase 4 — Validate

Run `scripts/validate.sh` from the plugin folder. It does:

1. **Manifest check** — required fields present, `editorType` valid, `main` and `ui` paths exist on disk, `networkAccess` well-formed.
2. **Type check** — `npx tsc --noEmit` against the project's tsconfig. Catches almost everything.
3. **Lint** — `npx eslint .` with Figma's official rules (`@figma/eslint-plugin-figma-plugins/recommended`). Catches misuse of the Plugin API specifically (e.g., reading properties on nodes without checking type, blocking the main thread, deprecated calls).
4. **Build** — for bare-tsc, run `tsc`. For esbuild, run the build script. Confirms the plugin actually compiles.

If any step fails, fix it before handoff. **Do not hand off a plugin that fails validation.** When fixing lint errors, prefer fixing the underlying issue over disabling the rule.

If the environment can't run npm (e.g. Claude.ai sandbox without network), skip steps 2–4 but still do step 1 (it's pure file inspection), and tell the user explicitly: "I couldn't run tsc/eslint here — please run `npm install && npx tsc --noEmit && npx eslint .` after you unzip."

---

## Phase 5 — Handoff

**Before anything else: build the plugin so the compiled JavaScript exists on disk.** The manifest's `main` field points to compiled JS (`code.js` or `dist/code.js`), not the TypeScript source. Figma's sandbox does not compile TypeScript — if you hand off a folder containing only `code.ts`, importing the manifest fails at runtime with `Error: Unable to load code: ENOENT: no such file or directory ... code.js`. Run `npx tsc` (bare-tsc) or `npm run build` (esbuild) so the compiled file is on disk before you zip the folder or hand it over.

This is non-negotiable for Claude.ai handoff zips: the user should be able to unzip and import without running any build command. **Do not delete `code.js` / `dist/` between validation and zipping.** When stripping `node_modules` to keep the zip small, leave the build artifacts in place.

For Claude Code in-place handoffs the build is part of Phase 4 validation, so the file is already there — just don't delete it before the user imports.

Then tell the user, in this exact order:

1. **Where the plugin is** — full path to the folder (Claude Code) or the zip filename (Claude.ai, after `present_files`).
2. **Whether they need to run any build commands** — for a properly handed-off plugin, the answer is *no, just import*. Say so explicitly. If for some reason they will need to build (e.g. they plan to edit the code), give the exact commands.
3. **How to load it** — Open Figma desktop → `Plugins` → `Development` → `Import plugin from manifest…` → pick `manifest.json`. From then on it appears under `Plugins` → `Development` → *plugin name*.
4. **How to run it** — what to select first (if anything), then `Plugins → Development → <name>`.
5. **Hot reload tip (only if they'll be editing)** — In Figma desktop, right-click in the plugin window → enable **Hot reload plugin**. Combined with `npx tsc --watch` (or `npm run watch` for esbuild), changes appear without re-importing.
6. **What to look for / how to test** — 2–4 concrete things to try, including at least one edge case.
7. **How to report bugs back** — "Run it, tell me what happened vs. what you expected, paste any errors from Figma's console (`Plugins → Development → Show/Hide console`). **Ignore the noise about CORS to gravatar, aria-hidden, permissions policy, WebGPU, and 403 from /api/folders — those are Figma desktop's normal background warnings, not your plugin.** The errors that matter mention your plugin's filename or `Error invoking remote method` referencing `code.js`."

Keep this short and scannable. The user is about to switch context to Figma desktop.

## Phase 6 — Iterate

When the user comes back with a bug or change request:

1. **Diagnose first, don't patch blindly.** Ask for: what they did, what happened, what they expected, and any console output. The Figma plugin console is reachable via `Plugins → Development → Show/Hide console` — remind them if they don't mention it.
2. **Reproduce mentally before editing.** Walk through the relevant code path. Most bugs are one of: wrong node type assumption, async timing (forgetting `await`), or postMessage payload not matching what the other side expects.
3. **Make the smallest correct fix.** Don't refactor while debugging.
4. **Re-run Phase 4 (Validate) every time.** Even for "trivial" fixes.
5. **Tell the user what changed and why** in one or two sentences. They should be able to follow along without reading the diff.

---

## Reference files

Read these on demand. Don't load them all up front.

- `references/project-structure.md` — Canonical file templates for both bare-tsc and esbuild+React. **Read before Phase 2.**
- `references/manifest.md` — Full `manifest.json` schema with every field and editor-type variations. **Read when writing or modifying a manifest.**
- `references/plugin-api-cheatsheet.md` — Copy-pasteable Plugin API patterns for selection, node creation/mutation, traversal, notifications, storage. **Read before Phase 3.**
- `references/ui-messaging.md` — The sandbox↔UI postMessage pattern, including a typed message-bus helper. **Read whenever the plugin has a UI.**
- `references/editor-types.md` — Per-editor-type quirks for FigJam, Dev Mode, and Slides. **Read when targeting anything other than `figma`.**
- `references/qa-and-debugging.md` — Validation checklist, common bugs and their fixes, how to use Figma's plugin console. **Read in Phase 4 and Phase 6.**
- `references/publishing.md` — Going from local development to the Figma Community. **Only read if the user asks about publishing.**

## Bundled scripts

- `scripts/scaffold.py` — Creates a new plugin folder skeleton. Args: `--name`, `--shape {bare,esbuild}`, `--editor-type`, `--with-ui`, `--with-network`. Run this in Phase 2 instead of writing every file by hand — it ensures consistency. After it runs, fill in `code.ts` (and `ui.html` / `App.tsx`) with the actual logic.
- `scripts/validate.sh` — Runs the four validation steps from Phase 4. Run this from inside the plugin folder.

---

## Critical rules — read these every time

1. **Never inline secret API keys.** Use `figma.clientStorage` or a backend proxy. See the secrets decision tree in Phase 1.
2. **Never use `localStorage` in the sandbox.** It doesn't exist. Use `figma.clientStorage.{getAsync,setAsync}`. The UI iframe technically has `localStorage` but it's wiped between sessions — still prefer `clientStorage` via postMessage.
3. **Always validate the selection** before acting on it. If the user runs the plugin with nothing selected (or the wrong type), `figma.notify('Please select a frame first', { error: true })` and `figma.closePlugin()`.
4. **Always declare `networkAccess` in the manifest** if the plugin makes any external request. Figma blocks undeclared requests at runtime.
5. **`editorType` is an array, not a string**, even for a single value: `"editorType": ["figma"]`.
6. **`main` and `ui` paths in the manifest are relative to manifest.json** and must point to the *compiled* JS / built HTML, not the TypeScript source.
7. **Don't `figma.closePlugin()` before async work finishes.** Closing the plugin cancels pending operations. Await everything first, then close.
8. **`postMessage` payloads must be plain serializable objects.** No node references, no functions, no class instances.
9. **Message-type contracts must match on both sides.** Every `msg.type` string the UI sends must be handled in `figma.ui.onmessage`, and vice versa. After writing or modifying either side, grep both files for `type:` and `msg.type ===` and confirm they line up. This is the #1 cause of "I clicked the button and nothing happened" bugs. See `references/qa-and-debugging.md` for how to verify quickly.
10. **Run `scripts/validate.sh` before every handoff.** Non-negotiable.
11. **When in doubt, fetch the official docs.** The Plugin API surface changes. The cheatsheet covers the common cases; for anything unusual, fetch from `https://developers.figma.com/docs/plugins/`.
