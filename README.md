# Enclosure and gland layout

**Turn an enclosure sketch, equipment list, and cable schedule into drawings a workshop can review.** Use this Agent Skill with Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, or another tool that loads Agent Skills.

[Install](#install) · [First-use brief in English and 繁體中文](skills/enclosure-gland-layout/assets/first-use-brief.md) · [Example drawings](skills/enclosure-gland-layout/references/example-drawings.pdf) · [Skill source](skills/enclosure-gland-layout/SKILL.md)

[![Training example showing the equipment backplate, switch depth and closed-door clearance, alongside the gland plate with six physical entries and one future position left solid](docs/layout-overview.png)](skills/enclosure-gland-layout/references/example-drawings.pdf)

## What you get

| Deliverable | What to review |
| --- | --- |
| **Equipment backplate and depth section** | Mounted equipment, rails, keep-outs, and the space available with the door closed. |
| **Individual gland plate drawings** | Hole centres and datum for each box, including sealed spare entries and positions kept solid. Print at 1:1 where the plate fits the sheet. |
| **Shared pattern and editable DXFs** | Reuse a master set of slots across matching plates. Edit the geometry in millimetres. |
| **CSV registers** | Reconcile equipment tags, cable entries, gland kits, and optional purchase quantities. Review pending dimensions and clashes. |

Open the [full example PDF](skills/enclosure-gland-layout/references/example-drawings.pdf) or zoom in on the [dimensioned plate and its entry register](docs/gland-plate-preview.png).

## Install

Run this from your project folder with Node.js and npm. The installer can prompt you to select your agent.

```sh
npx skills@latest add Kylefan725/enclosure-gland-layout --skill enclosure-gland-layout
```

For a scripted install, pass the agent ID with `--agent`. This example selects Claude Code.

```sh
npx skills@latest add Kylefan725/enclosure-gland-layout --skill enclosure-gland-layout --agent claude-code --copy -y
```

| Agent | Agent ID |
| --- | --- |
| Claude Code | `claude-code` |
| Codex | `codex` |
| Cursor | `cursor` |
| GitHub Copilot | `github-copilot` |
| Gemini CLI | `gemini-cli` |

GitHub CLI also supports direct installation. Replace `codex` with your agent ID.

```sh
gh skill install Kylefan725/enclosure-gland-layout enclosure-gland-layout --agent codex --scope user
```

For manual installation, copy the [complete skill folder](skills/enclosure-gland-layout) into the skills directory your agent uses. Start a new session in the target project after installing. [Skills CLI options](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

## Start a layout

Attach a dimensioned sketch or supplier drawing, an equipment list, and a list of the cables entering each box. Include the door side and a physical reference edge for the gland plate. Identify shared cable jackets and any standby LAN or other reserved openings. [First-use brief](skills/enclosure-gland-layout/assets/first-use-brief.md)

> Use the enclosure-gland-layout skill to draw the box interior and bottom plate from my attachments. Show the switch clearance with the door closed, reserve a sealed LAN entry, and mark missing gland bore dimensions as pending.

Before setting out holes, confirm the plate datum and the selected fitting’s cut-out and tolerance. Print the 1:1 sheet at actual size and measure the horizontal and vertical scale bars.

## Run the example

The included helper runs with Python 3.10 or later. Run these commands from the skill folder in a Python virtual environment to generate the sample PDF, DXFs and schedules.

```sh
python -m pip install -r requirements.txt
python scripts/build_layout.py assets/example-layout.json --out layout-P01.zip --pdf --dxf
```

Python's standard library is sufficient for geometry checks and CSV output. A PDF viewer is enough to review the drawings. Use a CAD editor to change the DXFs or a spreadsheet application to edit the CSVs. [Drawing helper and input format](skills/enclosure-gland-layout/references/drawing-helper.md)
