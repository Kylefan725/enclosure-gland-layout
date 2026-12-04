# Enclosure and gland layout

**Show your box. Get a drawing of what fits inside and where the cables go.**

[Install](#install) · [Sample output](#sample-output) · [Fill in the box details (English and 繁體中文)](skills/enclosure-gland-layout/assets/first-use-brief.md)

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

[See what to measure](skills/enclosure-gland-layout/assets/first-use-brief.md)

## Sample output

These drawings show where the equipment fits and how large each cable hole should be. The cable’s outside diameter determines which glands fit. The chosen gland specifies the hole to draw in the plate.

[![Sample equipment backplate and bottom plate drawings. The switch has 14 mm of space to the closed door. The plate shows six entries and one position to leave solid.](docs/layout-overview.png)](skills/enclosure-gland-layout/references/example-drawings.pdf)

[Open the basic layout PDF](skills/enclosure-gland-layout/references/example-drawings.pdf) · [Zoom in on the plate and its cable list](docs/gland-plate-preview.png)

### For the workshop

Ask for a **workshop pack** when the crew needs to build several boxes. The example shows all 16 holes and their cable list on one full-size A3 sheet. It also compares two box sizes and shows what to check on the first plate before drilling the rest.

[![Workshop example with 16 labelled openings and the matching cable list on the same A3 sheet](docs/workshop-plate.png)](skills/enclosure-gland-layout/references/workshop-drawings.pdf)

[Open the workshop PDF](skills/enclosure-gland-layout/references/workshop-drawings.pdf) · [Use the example inputs](skills/enclosure-gland-layout/assets/workshop-example.json)

<details>
<summary>Other install options and editable files</summary>

Use `--agent` to pick an agent by name. The IDs are `claude-code`, `codex`, `cursor`, `github-copilot`, and `gemini-cli`. [Installer options](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

For GitHub CLI installation, use the command below with your agent ID.

```sh
gh skill install Kylefan725/enclosure-gland-layout enclosure-gland-layout --agent codex --scope user
```

The drawing helper can export editable DXFs and CSV lists alongside the PDF. [Run the example and export files](skills/enclosure-gland-layout/references/drawing-helper.md) · [Read the skill instructions](skills/enclosure-gland-layout/SKILL.md)

</details>
