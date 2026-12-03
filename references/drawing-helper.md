# Drawing helper

The helper plots the coordinates proposed by Codex or supplied by the designer. It handles axis-aligned rectangular equipment, rectangular keep-outs and circular entry envelopes. For shaped plates, rectangular connectors, split transit frames or folded views, use the manufacturer's outline in an appropriate CAD tool. Retain the physical-entry IDs and the same datum in the register.

## Run it

Run these commands from the skill folder, or pass absolute paths to the script and job. The first command uses only Python 3.10 or later. The second also uses ReportLab and ezdxf. A reviewer can open the resulting files without Python.

~~~sh
python scripts/build_layout.py assets/example-layout.json
python scripts/build_layout.py assets/example-layout.json --out layout-P01.zip --pdf --dxf
~~~

On a clean computer, use an available environment first. For an isolated drawing setup, create a virtual environment in the job folder. The Windows example assumes the skill ZIP was extracted there. For an installed skill, set `$layoutSkill` to its installed folder. These commands use the environment’s interpreter directly.

~~~powershell
$layoutSkill = (Resolve-Path -LiteralPath './enclosure-gland-layout').Path
python -m venv .layout-venv
.\.layout-venv\Scripts\python -m pip install -r "$layoutSkill/requirements.txt"
.\.layout-venv\Scripts\python "$layoutSkill/scripts/build_layout.py" "$layoutSkill/assets/example-layout.json" --out layout-P01.zip --pdf --dxf
~~~

On macOS or Linux, set the shell variable `layoutSkill` to the extracted skill folder, use `python3 -m venv .layout-venv`, and invoke `.layout-venv/bin/python` for the install and export commands. For PDF alone install ReportLab and pass `--pdf`. For DXF alone install ezdxf and pass `--dxf`. With `--out` and neither flag, Python writes the model and CSV registers with no additional packages. Add `--font path/to/font.ttf` for Chinese or other text requiring an embeddable TrueType font with matching glyphs. A TrueType collection can supply the first face. Check the actual PDF in a second viewer.

Use `--previous previous-job.json` to write changes in entry IDs, slots, position, use, fitting, bore or plate datum to `changes.csv`. Identify what happens to any previous hole already drilled. Review panel equipment changes against the previous backplate drawing as well. When several boxes or plates share a pattern, `master-slots.csv` and a master reference view identify the selected positions for each. On each individual plate, explicit unpierced positions carry a KEEP SOLID text mark.

The package includes the editable `job.json`, `checks.csv`, relevant equipment and entry schedules, the requested drawings and an optional purchase schedule. Each DXF has its own origin and uses one drawing unit per mm. The PDF includes the equipment front view, a section at the smallest known depth margin (or the largest known stack when door depth is missing), plate set-outs and registers. A plate that exceeds the paper's printable drawing area is labelled with its reduced scale. Choose larger `paper_mm` for a true 1:1 set-out. Print at actual size and measure the 100 mm horizontal and 50 mm vertical bars.

Exit 0 means the requested work completed without a detected clash. Pending information is listed separately. Exit 2 with a package means the proposed geometry has conflicts and the drawings identify them. Invalid input or missing export software gives an error and preserves an existing output package.

## Build the job from the brief

Start from [the worked input](../assets/example-layout.json). All dimensions and fittings in that file are fictional. Replace them with the current job's data. Use millimetres for dimensions, decimal fractions for spare rates and stable text IDs. Use a missing field or JSON `null` for an unknown measurement. Zero is a measured or specified zero.

| Field | Meaning |
|---|---|
| `project`, `revision`, `paper_mm` | Drawing identification and paper [width, height]. The example uses landscape A3. Give one physical enclosure per record in `boxes`. |
| `box.id`, `shell_hwd_mm` | Unique box identity and external [height, width, depth]. Use the location and box tag together if needed. |
| `panel.size_mm`, `offset_mm`, `clear_depth_mm` | Usable backplate [width, height]. Optional [x, y] offset from the front shell's lower-left to the backplate origin. Common clear depth is a verified usable depth across the relevant mounting area, measured to the nearest closed-door obstruction. If the offset is unknown, the helper plots the backplate on its own. |
| `panel.parts` | Each item has `id`, `label`, `rect_mm` = [left, bottom, installed width, installed height], `clear_lbrt_mm` = exclusive service margins [left, bottom, right, top], `stack_mm` = [rail/bracket stand-off, body projection, forward plug/bend allowance], and `source`. Partial tuples are accepted here. For example, `[null,55,null]` preserves a 55 mm body with the mount and plug pending. Put a depth measured only at the switch in that part's `clear_depth_mm`. Check other equipment against its own location. |
| `panel.rails`, `keepouts` | Labelled `id` and `rect_mm` rectangles. Rails appear as mounting references. Keep-outs reserve physical space. Use ducts, fittings and door intrusions at their measured projections. A missing keep-out list is unknown. An empty list records a checked clear surface. |
| `patterns` | Keyed plate families with `size_mm`, `face`, `thickness_mm`, `keepouts`, `edge_gap_mm`, `part_gap_mm` and `slots`. `face` identifies the working face and a real reference edge. Optional `bottom_edge_label` puts that reference directly on the drawing. X increases right and Y up from the viewed lower-left. A slot maps a stable label to [x, y] or null while its location is pending. |
| `box.plates` | Each plate has its own `id`, a `pattern` key and `entries`. A box may contain multiple entry plates. Include only the requested panel/plate scope. |
| `entry.id`, `slot`, `service`, `route`, `source` | One row per external penetration or explicitly retained future mark. Identify the cable/sheath, both physical ends where applicable, or the exact reserve purpose. Entry IDs are unique within the box. Unassigned slots in the master stay untouched on that box's plot. |
| `entry.use`, `kit`, `od_mm`, `cut_ref` | Use `cabled`, `reserved` (real sealed opening) or `undrilled`. Kit is a fitting key or null. Cable OD is [min, max], including stated tolerance. A separately identified `cut_ref` records the job's selection of the bore for this position. |
| `fittings` | One key per physically interchangeable purchase kit. Optional fields include `thread`, `clamp_mm` [min, max cable OD], `plate_range_mm` [min, max plate thickness], `bore_mm` [nominal, minus tolerance, plus tolerance], `source` and `idle_seal`. The tolerances are positive magnitudes. Include required seals/locknuts, armour and grounding accessories in the kit description. |
| `hardware_od_mm`, `tool_od_mm` | On the fitting, give the largest installed body, washer or locknut **across corners** as one conservative diameter and the relevant tool sweep diameter. Supply sources and distinguish estimated envelopes. A thread size or spanner width across flats cannot substitute for these dimensions. |
| `order` | Optional `spare_fraction` and `stock` by kit. The helper rounds the spare allowance up separately per kit before deducting verified stock. It counts sealed reserves as installed assemblies and excludes undrilled marks. Unknown stock leaves the net order blank. Adapt the calculation if the project uses a different ordering rule. |

The helper checks solid footprints and supplied exclusive service zones, required depth, centre location, static margins, obstruction clearance, and one tool working beside installed neighbours. Model any obstructing flange as a keep-out if the tool cannot overhang the plate. The rectangular/circular envelopes are a screening approximation. Confirm terminal access, cable bend and withdrawal, seal compression, bonding, circuit segregation, thermal conditions and the first-off with the actual installation. Use bespoke CAD geometry where it changes a decision.

Crosses and DXF points are **centres**. The entry CSV keeps a candidate bore separate from the job's selection reference. The PDF register prints a bore and tolerance only when the fitting data have a source and the entry provides a selection reference. A through-hole tolerance and the choice of drill or punch are different decisions. The helper's drawings carry coordination status. Use the job's checked detail if an actual cutting profile or released manufacturing drawing is requested.
