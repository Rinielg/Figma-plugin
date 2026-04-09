# Publishing to the Figma Community

Only read this when the user explicitly asks about publishing. Local development doesn't need any of this.

## Local-only vs published

- **Local-only:** import the manifest in Figma desktop. Only that user, on that machine, can run the plugin. Perfect for personal tools, internal team plugins, or development.
- **Published:** the plugin is listed in the Figma Community and any Figma user can install it. Goes through review.

## Pre-publish checklist

Before submitting to Community:

- [ ] `manifest.json` has a real `name` and a `description` (Figma will ask for one in the publish flow)
- [ ] `networkAccess.reasoning` is written and accurate
- [ ] No hardcoded secret keys, API tokens, or developer credentials anywhere in the code
- [ ] No `localhost` or `devAllowedDomains` references in the main `allowedDomains`
- [ ] No `enableProposedApi: true`
- [ ] No `console.log` calls leaking sensitive data
- [ ] All `figma.notify` messages are user-friendly (no developer jargon, no error codes alone)
- [ ] Tested in a fresh Figma file (not just the dev file)
- [ ] Tested with the wrong selection / no selection
- [ ] Plugin gracefully handles being closed mid-action
- [ ] Icon (128×128 PNG) and cover image (1920×960 PNG) prepared
- [ ] Tagline (under 50 chars) and description written

## Publishing flow

1. In Figma desktop, with the plugin loaded: `Plugins → Development → <plugin name> → Publish new release`.
2. Fill in metadata, upload icon and cover, write a description.
3. Pick a category and tags.
4. Choose visibility (public Community or unlisted org-only, depending on your plan).
5. Submit. Figma reviews — usually within a few days for public plugins.

## Versioning

After the first publish, subsequent updates use **Publish update** from the same menu. Bump your `package.json` version, write release notes (Figma asks for them), and submit. Existing installs auto-update.

## Things that get plugins rejected

- Network requests to undeclared domains.
- Uploading user data to a third-party service without disclosure in the description.
- Hidden or unclear monetization (you can monetize, but disclose it).
- Generic / spammy plugins ("color picker" #847).
- Copy of an existing plugin without meaningful difference.

For full guidelines see https://help.figma.com/hc/en-us/articles/360039958914-Plugin-Publishing-Guidelines.
