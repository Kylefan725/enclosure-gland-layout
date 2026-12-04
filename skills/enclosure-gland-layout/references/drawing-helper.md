# Drawing helper

The helper plots the coordinates you supply or your agent proposes. It handles axis-aligned rectangular equipment, rectangular keep-outs and circular entry envelopes. For shaped plates, rectangular connectors, split transit frames or folded views, use the manufacturer's outline in an appropriate CAD tool. Retain the physical-entry IDs and the same datum in the register.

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

For a detailed workshop set, use the options under [Workshop drawing pack](#workshop-drawing-pack).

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
| `entry.use`, `kit`, `od_mm`, `cut_ref` | Use `cabled`, `reserved` (sealed opening) or `undrilled`. Give jacket OD in mm as [min, max] including any stated tolerance, or a single measured value. Use an explicit `kit` and `cut_ref` to identify the job-selected opening. An empty sealed reserve can use the documented fitting and closure without a cable OD. |
| `entry.kit_options` | Optional list of fitting keys, in project preference order. Prequalify each for cable construction, connector passage, environment and installation method. With no explicit kit, the helper proposes the first sourced option whose clamp range covers the entire cable OD, whose grip range covers the plate thickness and whose bore is documented. For a reserve the kit must also specify a closure. An explicit kit takes precedence and is checked for compatibility. |
| `fittings` | One key per physically interchangeable purchase kit. Optional fields include `thread`, `clamp_mm` [min, max cable OD], `plate_range_mm` [min, max plate thickness], `bore_mm` [nominal, minus tolerance, plus tolerance], `source` and `idle_seal`. The tolerances are positive magnitudes. Include required seals/locknuts, armour and grounding accessories in the kit description. |
| `hardware_od_mm`, `tool_od_mm` | On the fitting, give the largest installed body, washer or locknut **across corners** as one conservative diameter and the relevant tool sweep diameter. Supply sources and distinguish estimated envelopes. A thread size or spanner width across flats cannot substitute for these dimensions. |
| `order` | Optional `spare_fraction` and `stock` by kit. The helper rounds the spare allowance up separately per kit before deducting verified stock. It counts sealed reserves as installed assemblies and excludes undrilled marks. Unknown stock leaves the net order blank. Adapt the calculation if the project uses a different ordering rule. |

The helper checks solid footprints and supplied exclusive service zones, required depth, centre location, static margins, obstruction clearance, and one tool working beside installed neighbours. Model any obstructing flange as a keep-out if the tool cannot overhang the plate. The rectangular/circular envelopes are a screening approximation. Confirm terminal access, cable bend and withdrawal, seal compression, bonding, circuit segregation, thermal conditions and the first-off with the actual installation. Use bespoke CAD geometry where it changes a decision.

Each individual plate shows the nominal mounting-hole diameter at drawing scale. Solid circles identify selected sizes and dashed circles identify proposals in the PDF. DXF circles use separate `HOLE_SELECTED` and `HOLE_PROPOSED` layers. A question mark identifies a pending size. The entry CSV records jacket OD, gland clamp range, hole status, nominal bore and tolerance. For example, the training job's 6.8–7.2 mm cable fits the 5–10 mm Signal-kit, which calls for a 16.1 mm bore with ±0.1 mm tolerance. Use the current supplier data for an actual installation. Master slot views locate centres across plate variants. The individual plate carries its own hole sizes.

## Workshop drawing pack

Run from the skill folder using the same Python environment as the standard helper.

```sh
python scripts/build_layout.py assets/workshop-example.json --out workshop.zip --workshop --dxf
```

The [worked job](../assets/workshop-example.json) produces a [workshop sample PDF](workshop-drawings.pdf). Its index links each box to its drawings. The larger plate has 16 entries, including a sealed LAN reserve. The drawing and its two-column hole register fit on one A3 landscape sheet. The fitting table and first-off procedures apply across the pack.

| Optional input | What to enter |
|---|---|
| `workshop.language` | `en` (default) or `en-zh-HK` for bilingual workshop headings and legends. Pass `--font` with a compatible embeddable TrueType font for Chinese. Enter source notes in the languages required on site. |
| `workshop.first_off` | List of project-specific instructions for the first physical plate, added to the standard identification, bench-fit, sealing and batch-drilling steps. |
| `workshop.service_classes` | Map the exact service names to `ac` or `signal` where the classification is known. This enables the minimum AC-to-signal centre spacing check. |
| `box.workshop_notes`, `box.wiring`, `box.record_ref` | Lists of notes and wiring/termination instructions, plus the associated drawing, work package or circuit schedule reference. Include actual supplies, branch allocation, reserved closures and unresolved hub connections as applicable. |
| `plate.workshop_notes` | Short instructions for this plate's installer, such as the allocation of two hub entries or a first-off hold. Long notes can continue on a separate sheet. |
| `box.fit_trials` | List of alternative shell arrangements. Each has a unique `name`, `shell_hwd_mm`, and a complete trial `panel` using the normal panel schema. Optional `source`, `fit_note` and `unplaced` (list of source equipment IDs) record the basis. The original `box.source` can identify the as-drawn arrangement. |

The comparison checks both arrangements at a common drawing scale. Missing source IDs remain unplaced and incomplete geometry remains pending. Trial outcomes appear on the comparison sheets. The normal equipment registers, purchasing totals and command exit status describe the as-drawn job.

The first-off sheet reports the governing plate and entries for each spacing minimum. Measurements are calculated between entries on the same physical plate. An unknown envelope remains an open check. A gap calculated using only the upper bore diameter is an upper bound on hardware clearance.

For individual plates, include the cable tag and other end in `entry.route`. If a plate or its full register exceeds the printable area, the helper uses the paginated layout and states the drawing scale. For a 1:1 paper template, verify the sheet size and **both** print bars before marking. A proposed or pending bore still requires the job's fitting decision.
