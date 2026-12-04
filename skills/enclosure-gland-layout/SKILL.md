---
name: enclosure-gland-layout
description: Create or revise electrical and instrumentation enclosure general arrangements, equipment backplate layouts, and cable gland plate drawings. Use for box fit, repeatable hole patterns, full-size centre templates, and per-box gland takeoffs.
---

# Enclosure and gland layout

Deliver the views and schedules the user needs for the stated project and stage. Keep the equipment layout, entry plate and order tied to the same box IDs and revision.

## First use

Read the user's drawings, photographs, schedules and written decisions first. Identify the units, revision, boxes covered, and whether the user needs an internal arrangement, an entry plate, or both. Ask one short question covering the missing information that would change the layout. Accept a marked sketch, supplier PDF, photo with dimensions, or pasted list. Transcribe the supplied dimensions and labels into the drawing model.

For a new job, offer the [fillable first-use brief](assets/first-use-brief.md). Start with the box and plate sizes, equipment per box and cables crossing each box wall. Ask explicitly about standby LAN, other reserved openings and existing holes. Record whether each is cabled, drilled and sealed, or kept as unpierced metal. Use the previous issue and ask only for the changes on a revision. The [illustrated sample](references/example-drawings.pdf) shows the first layout, depth check, individual plates and shared pattern with fictional data.

External dimensions and rough equipment sizes support a preliminary arrangement. Use labelled zones and a list of missing dimensions where necessary. Once the plate outline and datum are known, a full-size **centre set-out** can be useful while final bore diameters are still pending.

## Software

The person providing inputs can use chat, photos or office files. A PDF viewer is sufficient to review the drawings. A DXF-capable CAD editor such as CADCraft or AutoCAD is useful for changing the geometry. Excel or LibreOffice Calc can open the registers. A printed template needs paper large enough for the drawing, actual-size printing and a ruler to check both axes.

Use the user's existing drawing tools and file format where practical. The bundled [helper and input guide](references/drawing-helper.md) provide a portable option for a rectangular backplate and entry plate. Python 3.10+ runs its checks and writes CSV. ReportLab adds PDF output and ezdxf adds editable DXF output. When using the helper, prepare its input yourself and run it in the available environment. If only one export library is present, produce the available output and use an existing CAD or plotting tool for the other requested format. Reopen a converted DWG or DXF and verify the units and dimensions.

## Lay out the box

1. Give each physical box a unique ID including the area where grid names repeat. Show the open-door front view of the **usable mounting backplate**. Locate the actual mounting face, DIN rails, ducts, fixings, earth terminals, wiring zones and door intrusions from the supplied information. Use an outline labelled with its source if the internal offset is provisional.
2. Place the selected equipment in its installed orientation. Show quantities, tags and the route to its terminals. Allow for manufacturer spacing, heat dissipation, connector exit, cable bend, door travel, tool access and removal. Apply the project's power/data segregation and earthing details. Draw a side/depth check through the limiting item.
3. Compare installed projection with measured depth from the **same mounting datum** to the nearest closed-door obstruction. Account for rail or bracket, body and the fitted plug or cable bend. Record any shortfall and the extent of any unknowns. A positive body-to-door gap alone establishes only that clearance.

## Lay out the entry plate

1. Build one row per physical penetration. Record box, plate, entry ID, service, cable or reserve, use, fitting kit and source. A hybrid power/data jacket uses one entry where it crosses the wall. A cable between two boxes has an entry at each end. Trace ring directions, PLC uplinks, local patches and camera PoE separately. Confirm the sheath/core or multi-entry seal arrangement when several logical links use fewer wall positions.
2. Fix plate face, units, physical datum corner and edge directions before setting out centres. For a removable bottom plate, one workable convention is **outside face up, door edge nearest, origin at the viewed lower-left, X right, Y away**. Mark the installed plate before removal. Draw the usable flat metal, gasket, folds, screws, openings and other keep-outs. For an inside view, transform the geometry and label its physical reference edges.
3. Derive a small repeatable master pattern for each compatible plate family. Locate the densest or most constrained box first. Assign a stable slot to each entry and produce a selective map for each box. Use distinct marks for metal left intact. Preserve prior IDs and centres where possible. If an existing cut must move, identify its old position and the agreed treatment.
4. Select glands against the actual cable jacket OD range, armour or screen, termination method and enclosure/environment rating. Check the largest pre-fitted plug as well as the jacket. Obtain the selected fitting's **panel cut-out and tolerance**, thickness/grip range, seal, washer, locknut and tool envelope. The nominal thread, cable OD and panel hole are different dimensions. For an idle opening, identify the compatible rated blanking assembly and how its seal will be closed.
   For every circular opening, trace **cable outside diameter → compatible gland → supplier's plate bore**. Compare the full OD range against the gland's sealing limits. Use the actual plate thickness to check grip. If the gland is undecided, supply a preference-ordered list of service-compatible kits. Show a matched proposal as a dashed circle. Show the job-selected size as a solid circle and label its nominal diameter in mm. Missing or incompatible sizing data leave a centre mark and a pending size. For an empty reserve, use the documented gland and blank assembly. Record the tolerance and source in the register.
5. Check hole-to-hole, hole-to-edge and keep-out clearances on both faces, including tool access and cable bends. Use equipment and fitting data or mark the assumed envelope. For a new or crowded arrangement, identify the representative first-off box for checking the actual plate, gasket, nuts, tools, door and wiring before repeating the pattern.

## Issue and check

- For a workshop handoff or a multi-box drawing set with first-off checks, use `--workshop` to generate the detailed PDF. Use the lighter `--pdf` output for a preliminary arrangement. [Workshop pack inputs and example](references/drawing-helper.md#workshop-drawing-pack)
- For each box, carry the service mix, actual cable tag and destination, physical-use state, viewing direction and datum onto its plate sheet. Keep the full-size plate and its compact register together when they fit. Identify slots left intact. For a dense plate or lengthy labels, inspect the rendered sheet and select larger paper when needed for a single-sheet set-out.
- Supply wiring paths, termination and loading notes with the relevant box and record reference. Record each alternative shell as a separate trial against the as-drawn inventory. Show its depth balance, unplaced parts and any unresolved dimensions side by side with the baseline. Keep the actual box population as the takeoff basis.
- Include the box/sheet index, fitting and closure sources, minimum modelled gaps and the actual workshop first-off sequence. For English and Traditional Chinese workshop headings, select `en-zh-HK` and supply an embeddable font covering the text. Preserve the project's terms and translate job-specific notes when requested.
- For coordination, provide the box front, the limiting depth section, an oriented plate view and the entry register as relevant. Display the revision, actual scale and outstanding decisions. Keep missing dimensions blank and mark affected cuts as pending.
- For workshop set-out, give each called-up slot an entry ID and X/Y in mm. Plot at 1:1 on suitable paper with independent horizontal and vertical scale bars. A reduced view must carry its scale conspicuously. Obtain the job's selected fitting and cut-out reference before issuing final cutting sizes or profiles. Follow the project’s existing release process.
- For procurement, count cabled and sealed-reserve assemblies once. Keep unpierced future marks and loose store spares distinct. When requested, group by the actual purchase kit, round spares using the user's rule, then deduct compatible stock once. Include any accessory needed to seal an idle entry.
- Reopen the delivered PDF, CAD and schedule. Compare the number of physical entries and their IDs/coordinates by box, including explicit backup entries. Check the actual sheet size and both print bars, a critical depth stack, the densest plate and any changed positions. Deliver the editable sources or job model with the issued views as requested.
