# Enclosure and gland layout

Plan where the parts go inside an electrical box and where each cable comes in.

<picture>
  <source media="(max-width: 600px)" srcset="docs/picture-guide/box-and-lists-small.png">
  <img src="docs/picture-guide/box-and-lists.png" alt="Illustration of an open control box and its removable cable plate. Start with a measured sketch, a parts list, and a cable list.">
</picture>

[Install the skill](#install) · [See sample output](#sample-output) · [First-use form in English and 繁體中文](skills/enclosure-gland-layout/assets/first-use-brief.md)

## Install

Run this in your project folder and choose your agent. It works with Claude Code, Codex, Cursor, GitHub Copilot, and Gemini CLI.

```sh
npx skills@latest add Kylefan725/enclosure-gland-layout --skill enclosure-gland-layout
```

Attach your sketch and lists, then try this request.

> Use the enclosure-gland-layout skill to show where my parts fit and where the cables go.

## What the skill checks

<picture>
  <source media="(max-width: 600px)" srcset="docs/picture-guide/equipment-fit-small.png">
  <img src="docs/picture-guide/equipment-fit.png" alt="Side view of a switch. Its mount, body and plug need 128 mm. The closed door leaves 14 mm to spare.">
</picture>

A **gland** is the fitting that grips a cable where it enters the box. Once you know the cable’s outside diameter, you can pick a gland and use its specified hole size.

<picture>
  <source media="(max-width: 600px)" srcset="docs/picture-guide/cable-holes-small.png">
  <img src="docs/picture-guide/cable-holes.png" alt="An example 7.1–7.6 mm cable fits a gland with a 5–10 mm sealing range. The example gland needs a 16.1 mm hole in the plate.">
</picture>

## Sample output

Click a drawing to open the actual PDF.

<a id="for-the-workshop"></a>

| [Basic layout](skills/enclosure-gland-layout/references/example-drawings.pdf) | [Workshop pack](skills/enclosure-gland-layout/references/workshop-drawings.pdf) |
| --- | --- |
| [![Basic output showing a measured plate, its holes and the cable list.](docs/layout-overview.png)](skills/enclosure-gland-layout/references/example-drawings.pdf) | [![Workshop output showing all 16 cable-entry positions and their matching cable list on one full-size A3 sheet.](docs/workshop-overview.png)](skills/enclosure-gland-layout/references/workshop-drawings.pdf) |
| Check where the parts and cables fit. | Compare box sizes and check the first plate before drilling the rest. |

<details>
<summary>Other install options and editable files</summary>

For a scripted install, add `--agent` and one of `claude-code`, `codex`, `cursor`, `github-copilot`, or `gemini-cli`. [Installer options](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

With GitHub CLI, substitute your agent ID in this command.

```sh
gh skill install Kylefan725/enclosure-gland-layout enclosure-gland-layout --agent codex --scope user
```

You can edit the DXF drawings in CAD and open the CSV lists in a spreadsheet. [Drawing helper and example inputs](skills/enclosure-gland-layout/references/drawing-helper.md) · [Skill instructions](skills/enclosure-gland-layout/SKILL.md)

</details>
