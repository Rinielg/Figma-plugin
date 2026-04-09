# Figma Plugin Builder

A Claude skill that builds Figma plugins from a natural-language description. Tell Claude what you want the plugin to do, answer a few clarifying questions, and get back a folder you can import directly into Figma desktop. Manifest, TypeScript, UI, and all.

The skill runs a focused planning interview, picks the right project shape (bare TypeScript or esbuild + React), generates the manifest and source files using Figma's official conventions, and validates everything with `tsc`, ESLint (Figma's plugin rules), and a manifest sanity check before handing off.

Supports all Figma editor types:
1. Figma Design
2. FigJam
3. Dev Mode
4. Slides

It handles API keys safely via `figma.clientStorage`, and bundles references for the Plugin API, sandbox/UI messaging, and common bugs. So when something breaks, Claude can iterate with you instead of starting over.

Works in Claude Code and Claude.ai.

> ⚠️ This is a proof of concept and still under active testing. Expect rough edges. Feedback and PRs welcome.

---

## What you can build with it

Anything the Figma Plugin API supports, described in natural language.

A few examples:

- *"When I select an object, scale it down by 0.818 and show me the new dimensions before I confirm."*
- *"Find every text layer using Inter Regular and replace it with Inter Medium."*
- *"Rename all selected frames to lowercase with dashes instead of spaces."*
- *"For each selected sticky note in FigJam, create a connector to the central node."*
- *"Export the selected frame's design tokens as a JSON file I can download."*
- *"Add a Dev Mode codegen panel that outputs the selected component as Tailwind classes."*

If the plugin needs to talk to an external API, the skill asks how to handle authentication and either prompts the user at runtime (storing the key in `figma.clientStorage`) or wires up a backend proxy stub.
Sensitive data is never included in the plugin code.

---

## Installation

### Claude.ai (web or desktop)

1. Download the latest `Figma-plugin-builder.zip` (or clone this repo).
2. In Claude.ai, go to **Settings → Capabilities → Skills** and upload the zip.
3. Start a new chat and describe a plugin. The skill triggers automatically when you mention building a Figma plugin.

### Claude Code

1. Clone this repo (or download and unzip).
2. Copy the `Figma-plugin-builder/` folder into your skills directory:
   ```bash
   cp -r Figma-plugin-builder ~/.claude/skills/
   ```
3. Start Claude Code in any directory where you want the plugin folder created. The skill triggers on the first plugin-related prompt.

### Prerequisites for the generated plugins

To run a plugin Claude builds for you, you'll need:

- **Figma desktop app** (the browser version can't load development plugins)
- **Node.js + npm** (only if you plan to edit and rebuild — pre-built plugins from the skill can be imported as-is)

---

## Usage

Once the skill is installed, just describe the plugin:

> *"Build me a Figma plugin that, when I select an object, scales it down by 0.818 and shows me the new dimensions with a Resize button."*

Claude will:

1. **Plan** — ask a few clarifying questions (editor type, edge cases, UI needs, anything ambiguous)
2. **Scaffold** — pick the right project shape and generate `manifest.json`, `code.ts`, `ui.html`, and the toolchain config
3. **Implement** — fill in the actual logic
4. **Validate** — run `tsc --noEmit`, ESLint with Figma's plugin rules, and a manifest sanity check
5. **Hand off** — give you a built folder with compiled `code.js` ready to import
6. **Iterate** — when you hit a bug, paste the Figma console output back and Claude fixes it

To load the resulting plugin into Figma desktop:

**Plugins → Development → Import plugin from manifest…** → pick `manifest.json`

Then run it from **Plugins → Development → *plugin name***.

---

## What's in the skill

```
Figma-plugin-builder/
├── SKILL.md                              # Workflow + decision matrix + critical rules
├── references/
│   ├── project-structure.md              # File templates for both project shapes
│   ├── manifest.md                       # Full manifest.json schema
│   ├── plugin-api-cheatsheet.md          # Common Plugin API patterns
│   ├── ui-messaging.md                   # Sandbox ↔ UI postMessage contract
│   ├── editor-types.md                   # FigJam, Dev Mode, Slides quirks
│   ├── qa-and-debugging.md               # Validation checklist + named bugs
│   └── publishing.md                     # Going to Figma Community
└── scripts/
    ├── scaffold.py                       # Generates new plugin folders
    └── validate.sh                       # Manifest + tsc + ESLint + build pipeline
```

The references load on demand — Claude only reads them when relevant, so the skill doesn't bloat your context window.

---

## Design decisions

A few choices worth knowing about:

- **TypeScript by default**, JavaScript only for trivial single-file plugins. Matches Figma's official recommendation.
- **Bare `tsc` by default**, esbuild only when React or npm packages in the UI are actually needed. Most plugins don't need a bundler, and the bare setup matches the Figma quickstart 1:1.
- **Plain HTML/CSS by default**, React only when the UI complexity warrants it. Keeps simple plugins simple.
- **ESLint pinned to v8**, because `@figma/eslint-plugin-figma-plugins` doesn't support v9's flat config yet.
- **Built artifacts always shipped with handoffs** — Figma can't compile TypeScript, so the compiled `code.js` has to be on disk before import.
- **Validation is non-negotiable** — every handoff goes through type check, lint, and build.

---

## Known limitations

- **Runtime testing happens in Figma desktop**, not in the skill. Claude validates statically (types, lint, manifest, build) but can't actually run the plugin. You import it into Figma and report back.
- **Plugin API surface evolves** — the bundled cheatsheet covers common cases but the skill will fetch official docs for anything unusual.
- **POC quality** — the skill works on the cases I've tested, but you will probably find edge cases. Open an issue.

---

## Contributing

Issues and PRs welcome. Especially useful:

- Bug reports with the Figma console output and the prompt you used
- New patterns for `references/plugin-api-cheatsheet.md` if you find yourself doing something the cheatsheet doesn't cover
- Editor-type quirks for FigJam / Dev Mode / Slides that the skill gets wrong
- Improvements to `scripts/validate.sh`

Before opening a PR, please run the skill on a couple of plugin requests and confirm the output still validates cleanly.

---

## License

MIT. Do whatever you want with it.

---

## Credits

Built on top of [Anthropic's Claude](https://claude.ai) and Figma's [Plugin API](https://developers.figma.com/docs/plugins/). The skill structure follows the skill-creator pattern used by Anthropic's own first-party skills.
