# Enclosure and gland layout

A Codex skill for drawing an equipment backplate, checking clearance to the closed door, and setting out cable entries on a gland plate. It produces dimensioned PDFs, editable millimetre DXFs and per-box CSV registers. Boxes with the same plate can share a master pattern while keeping individual drilling maps.

[Skill source](skills/enclosure-gland-layout/SKILL.md) · [First-use brief in English and 繁體中文](skills/enclosure-gland-layout/assets/first-use-brief.md) · [View the six-page example PDF](skills/enclosure-gland-layout/references/example-drawings.pdf)

[![Example bottom plate with fibre, hybrid, PoE, sealed standby LAN and AC positions, and a separate position marked KEEP SOLID](docs/gland-plate-preview.png)](skills/enclosure-gland-layout/references/example-drawings.pdf)

## Use it in Codex

With Node.js and npm, run this inside your project to install into `.agents/skills/`.

```sh
npx skills@latest add Kylefan725/enclosure-gland-layout --skill enclosure-gland-layout --agent codex --copy -y
```

With GitHub CLI, this installs the skill for your user account.

```sh
gh skill install Kylefan725/enclosure-gland-layout enclosure-gland-layout --agent codex --scope user
```

For a project installation with GitHub CLI, use `--scope project` inside that project's Git checkout. You can also copy the complete [skill folder](skills/enclosure-gland-layout) into `.agents/skills/` in your project. Open a new Codex session to use it.

Attach a dimensioned sketch or supplier drawing, an equipment list and the cables entering each box. For a first layout, include the box dimensions, door side, gland plate dimensions and a physical reference edge. Identify shared cable jackets, sealed spare openings and positions where the metal should stay intact.

> Use $enclosure-gland-layout to draw the box interior and bottom plate from my attachments. Show the switch clearance with the door closed, reserve a sealed LAN entry, and mark any missing gland bore dimensions as pending.

A PDF viewer is sufficient for drawing review. Open the DXFs in a CAD editor and the CSVs in a spreadsheet application when you need to edit them.

## Run the example

The included helper runs with Python 3.10 or later. Run these commands from the skill folder in a Python virtual environment to generate the sample PDF, DXFs and schedules.

```sh
python -m pip install -r requirements.txt
python scripts/build_layout.py assets/example-layout.json --out layout-P01.zip --pdf --dxf
```

For geometry checks and CSV output, Python's standard library is sufficient. The fictional sample leaves the fibre fitting selection open. Its crosses identify centres, and the register tracks the selected cut-out and tolerance separately. For physical set-out, print the 1:1 PDF sheet at actual size and measure both scale bars. [Drawing helper and input format](skills/enclosure-gland-layout/references/drawing-helper.md)
