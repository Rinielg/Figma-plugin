# QA and Debugging

## Pre-handoff validation checklist

Run through this every time before handing the plugin off. The `scripts/validate.sh` automates steps 2–5; step 1 is manual review.

### 1. Manifest sanity (eyeball)

- [ ] `name` is human-readable
- [ ] `id` is the placeholder, not invented
- [ ] `api` is `"1.0.0"`
- [ ] `main` points to a `.js` file (not `.ts`) and that file's path resolves
- [ ] `ui` (if present) points to an `.html` file that exists
- [ ] `editorType` is an array
- [ ] `networkAccess` present iff the plugin makes external requests
- [ ] `networkAccess.reasoning` written (required for Community publishing later)

### 2. Type check

```bash
npx tsc --noEmit
```

Must exit 0. Fix every error — don't `// @ts-ignore`.

### 3. Lint

```bash
npx eslint .
```

Must exit 0. The `@figma/eslint-plugin-figma-plugins` rules catch Figma-specific bugs that TypeScript can't:

- `await-require-async` — calling an `Async` API without await
- `body-text-node` — using deprecated text mutation patterns
- `dynamic-page-find-method-advice` — using sync find methods when dynamic-page is enabled
- `prefer-load-fonts-async` — loading multiple fonts inefficiently
- `monitor-naming-conventions-for-variants` — component variant naming
- `no-removed-node-deletion` — calling `.remove()` on already-removed nodes

When in doubt about a lint error, read the rule's documentation rather than disabling it.

### 4. Build

For bare-tsc:
```bash
npx tsc
```
Confirm `code.js` exists after the build.

For esbuild:
```bash
npm run build
```
Confirm `dist/code.js` and `dist/ui.html` exist.

### 5. Manifest path resolution

After build, re-confirm: do the files at `manifest.json`'s `main` and `ui` paths actually exist on disk? A common bug is `main: "code.js"` in the manifest but the actual output going to `dist/code.js` because the user copied an esbuild-shaped manifest into a bare-tsc project.

### 6. Message contract (UI plugins only)

If the plugin has a UI, every `msg.type` the UI sends must have a sandbox handler, and vice versa. Mismatches fail silently — neither tsc nor eslint catches them. Run:

```bash
grep -nE "pluginMessage:.*type" ui.html src/ui/*.tsx 2>/dev/null
grep -nE "msg\.type ===" code.ts src/code.ts 2>/dev/null
grep -nE "ui\.postMessage.*type" code.ts src/code.ts 2>/dev/null
grep -nE "msg\.type ===" ui.html src/ui/*.tsx 2>/dev/null
```

Read the four lists, confirm they line up. If any type appears on the "sends" side without a matching "handles" entry on the other side, fix it before handoff.

---

## Manual test plan (give to user)

After validation passes, the user runs the plugin in Figma desktop. Provide a test plan of 3–5 concrete things they should try, always including:

1. **Happy path** — the main thing the plugin does, with the expected input.
2. **Empty selection** — what happens if nothing is selected? Should be a friendly error notification, not a crash.
3. **Wrong type selected** — select a node type the plugin doesn't handle. Should be a friendly error.
4. **Multiple selected** — does it apply to all of them, or just one? Confirmed correct?
5. **Cancel/dismiss** — closing the plugin window mid-action should not corrupt the document.

If the plugin has a UI, also test:
- Theme switching (Figma → Settings → Theme → light/dark) should work if you used `themeColors: true` and CSS variables.
- Resizing the plugin window (if `figma.ui.resize()` is exposed).

---

## Reading the Figma plugin console

The single most useful debugging tool. Most users don't know it exists.

**To open it:** in the Figma desktop app, with a plugin running, go to `Plugins → Development → Show/Hide Console`. A standard Chrome DevTools panel opens scoped to the plugin. You get:

- `console.log` output from `code.ts` and from `ui.html`
- Uncaught exceptions with stack traces
- Network tab showing the plugin's `fetch` requests (and any blocked-by-`networkAccess` requests, with the reason)
- A REPL — you can type `figma.currentPage.selection` and inspect it live

When asking the user to report a bug, always include "open `Plugins → Development → Show/Hide Console` and paste any red text" in the request.

### Figma desktop console noise to ignore

The Figma desktop app's DevTools console is full of background warnings and errors that have nothing to do with your plugin. When triaging a user's screenshot or paste, **filter these out first** — they will appear in every Figma session whether a plugin is running or not:

- `Access to image at 'https://www.gravatar.com/...' has been blocked by CORS policy` — Figma trying to load avatar images, harmless
- `Failed to load resource: net::ERR_FAILED` (when the URL is gravatar.com) — same thing
- `Blocked aria-hidden on an element because its descendant retained focus` — Figma's own UI accessibility warning
- `[Violation] Potential permissions policy violation: camera/microphone/clipboard-write/display-capture is not allowed` — Figma's iframe sandbox boilerplate
- `Unrecognized feature: 'local-network-access'` — browser feature flag warning
- `Canvas2D: Multiple readback operations using getImageData are faster with the willReadFrequently attribute set to true` — Figma's canvas rendering hint
- `Statsig is not ready to log exposures, will retry` — Figma's analytics warmup
- `Uncaught (in promise) C: XHR for "/api/folders/..." failed with status 403` — Figma file permissions check
- `[Livegraph] / [MultiplayerSession] / [Local fonts] using agent` — Figma's internal infrastructure logs
- `[Fullscreen] loadtime=...` — Figma startup metric
- `Sentry event id: ...` — Figma's own error reporting
- `The resource <URL> was preloaded using link preload but not used within a few seconds` — Figma's resource hint warning

**The errors that actually matter** mention your plugin by name or by file path, OR contain phrases like:
- `Error invoking remote method 'web:getLocalFileExtensionSource'` followed by your plugin's path
- `Plugin error:` or `Plugin code error:`
- A stack trace pointing to your `code.js` or `ui.html`
- Anything inside a `figma.notify(..., { error: true })` you wrote yourself

Tell the user this filter so they can self-triage next time.

---

## Common bugs and their fixes

### "Unable to load code" / "ENOENT: no such file or directory ... code.js"
The manifest's `main` points to a compiled `.js` file that doesn't exist on disk. Figma doesn't compile TypeScript — it loads the JS file you point at, which has to already exist. Either the user never ran a build, or the build artifacts were deleted (e.g. when stripping the project before zipping).

**Fix:** From the plugin folder run `npm install && npx tsc` (bare-tsc) or `npm install && npm run build` (esbuild). Confirm `code.js` (or `dist/code.js`) exists. Then re-run the plugin in Figma — hot reload will pick it up, or just relaunch it from `Plugins → Development → <name>`. No need to re-import the manifest unless the manifest itself changed.

**Prevention:** never hand off a plugin folder or zip without the compiled output. Validate.sh catches this, but only if you run validate after the most recent code change. The Phase 5 handoff rule: build last, then zip, never strip the build artifacts.

### "Cannot read properties of undefined (reading 'fontName')"
You called a font-mutating API on a text node without loading the font first.
**Fix:** `await figma.loadFontAsync(...)` for every font in use before mutating.

### Plugin runs, button click does nothing, no errors
The #1 cause: a `msg.type` mismatch between the UI and the sandbox. The message delivers, the receiver just doesn't recognize the type string and silently skips it. Example: UI sends `{ type: "do-thing" }`, sandbox handles `msg.type === "resize"`. No error, no toast, no behavior.

**Fix:** grep both files and confirm every type the UI sends has a sandbox handler:

```bash
grep -nE "pluginMessage:.*type" ui.html src/ui/*.tsx 2>/dev/null
grep -nE "msg\.type ===" code.ts src/code.ts 2>/dev/null
```

Run this any time you've edited either side. For non-trivial plugins, define the message types in a shared `messages.ts` and import on both sides — TypeScript will then catch mismatches at compile time. Pattern in `references/ui-messaging.md`.

A close second: a `postMessage` wrapper bug:
- UI sends `{ type: "x" }` instead of `{ pluginMessage: { type: "x" } }` → sandbox never receives
- UI reads `event.data.type` instead of `event.data.pluginMessage.type` → UI never receives

### Plugin opens, UI is blank
The UI HTML couldn't load. Usually:
- `ui` path in manifest is wrong
- For esbuild, `dist/ui.html` doesn't exist because the build wasn't run
- The UI script has a syntax error (check the plugin console)

### `fetch` rejects with a CORS-like error
You forgot `networkAccess` in the manifest, or the domain isn't in `allowedDomains`.

### Plugin closes immediately after opening
You called `figma.closePlugin()` before/during async work, or you called it at the bottom of `code.ts` while a UI was supposed to stay open. Only close in response to explicit user action.

### TypeScript compiles, plugin crashes with `document is not defined`
You used a browser API (`document`, `window`, `localStorage`) inside `code.ts`. The sandbox has none of these. Move that code to the UI side.

### Plugin works on small files, hangs on big ones
You're using `findAll` on a large document. Switch to `findAllWithCriteria({ types: [...] })`, or opt into `documentAccess: "dynamic-page"` and use the async traversal APIs.

### Selection appears empty in code but isn't in Figma
`figma.currentPage.selection` only contains the selection on the *currently active page*. If your plugin needs to work across pages, iterate `figma.root.children` and check each page's `selection`. With `documentAccess: "dynamic-page"`, `await figma.loadAllPagesAsync()` first.

### "Cannot modify a removed node"
You cached a node reference and the user (or your own code) deleted it before you used it. Always check `node.removed` for cached references, or re-fetch via `getNodeByIdAsync`.

### Plugin works in development, fails in published version
Almost always one of:
- `networkAccess` not declared (or `devAllowedDomains` used in place of `allowedDomains`)
- A hardcoded `localhost` URL
- A `console.log` of sensitive data left in
- Use of `enableProposedApi: true` in the manifest

---

## When you can't reproduce the user's bug

1. Ask for the exact selection state (node types, count, names).
2. Ask for any console output, screenshots of the plugin window, and the version of Figma desktop they're running.
3. Add more `console.log`s in the suspect code path and ask the user to re-run and paste the output.
4. If still stuck, write a minimal repro plugin that isolates the suspected behavior and ask the user to try it.

Don't speculatively rewrite code without a hypothesis. Most "fixes by guessing" introduce new bugs.
