# Enclosure and gland layout

**Show your box. Get a drawing of what fits inside and where the cables go.**

[Install](#install) · [See the example drawings](skills/enclosure-gland-layout/references/example-drawings.pdf) · [Fill in the box details (English and 繁體中文)](skills/enclosure-gland-layout/assets/first-use-brief.md)

[![Show us your box. Send its measurements, a parts list, and a cable list.](docs/picture-guide/box-and-lists.png)](skills/enclosure-gland-layout/assets/first-use-brief.md)

[![See what fits inside. The example leaves 14 mm between the plugged-in switch and the closed door.](docs/picture-guide/equipment-fit.png)](skills/enclosure-gland-layout/references/example-drawings.pdf)

[![See where the cables go. The example shows power, network and sensor cable positions, a sealed spare, and a spot to leave solid.](docs/picture-guide/cable-holes.png)](skills/enclosure-gland-layout/references/example-drawings.pdf)

## Install

Works with Claude Code, Codex, Cursor, GitHub Copilot, and Gemini CLI. Run this from your project folder to choose your agent.

```sh
npx skills@latest add Kylefan725/enclosure-gland-layout --skill enclosure-gland-layout
```

Attach your sketch and lists. You can start with this request.

> Use the enclosure-gland-layout skill to show what fits in my box and where the cables should go.

[See what to measure](skills/enclosure-gland-layout/assets/first-use-brief.md) · [Open the full-size example](skills/enclosure-gland-layout/references/example-drawings.pdf)

<details>
<summary>Other install options and editable files</summary>

Use `--agent` to pick an agent by name. The IDs are `claude-code`, `codex`, `cursor`, `github-copilot`, and `gemini-cli`. [Installer options](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

For GitHub CLI installation, use the command below with your agent ID.

```sh
gh skill install Kylefan725/enclosure-gland-layout enclosure-gland-layout --agent codex --scope user
```

The drawing helper can export editable DXFs and CSV lists alongside the PDF. [Run the example and export files](skills/enclosure-gland-layout/references/drawing-helper.md) · [Read the skill instructions](skills/enclosure-gland-layout/SKILL.md)

</details>
