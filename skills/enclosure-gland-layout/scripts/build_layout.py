"""Build a reviewable drawing package from a proposed enclosure and gland layout."""
import argparse
import csv
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from layout_model import analyse, bore_label, purchase_rows, shared_patterns


def load_job(path):
    with path.open(encoding="utf-8-sig") as stream:
        return json.load(stream)


def entry_records(views, kits):
    records = []
    for view in views:
        if view.kind != "plate":
            continue
        for i in view.items:
            kit = kits.get(i["kit"], {})
            x, y = i["xy"] or (None, None)
            od_min, od_max = i["od"] or (None, None)
            records.append(dict(
                box=view.box, plate=view.name, entry=i["id"], slot=i["slot"], use=i["use"],
                service=i["service"], cable_or_purpose=i["route"], kit=i["kit"], x_mm=x, y_mm=y,
                jacket_min_mm=od_min, jacket_max_mm=od_max, thread=kit.get("thread"),
                clamp_min_mm=(kit.get("clamp") or (None, None))[0], clamp_max_mm=(kit.get("clamp") or (None, None))[1],
                hole_status=i["hole_status"], hole_nom_mm=i["hole"][0] if i["hole"] else None,
                hole_nom_minus_plus_mm=bore_label(i["hole"]),
                candidate_bore_nom_minus_plus_mm=bore_label(kit.get("bore")), cut_selection_ref=i["cut_ref"],
                idle_seal=kit.get("seal") if i["use"] == "reserved" else None,
                face_and_edge=view.face, plate_size_mm=" x ".join(f"{v:g}" for v in view.size) if view.size else "",
                entry_basis=i["source"], fitting_basis=kit.get("source"),
            ))
    return records


def part_records(views):
    records = []
    for view in views:
        if view.kind != "panel":
            continue
        for p in view.items:
            x, y, w, h = p["placement"]
            mount, body, plug = p["stack"]
            required = sum(p["stack"]) if None not in p["stack"] else None
            clear = p["clear_depth"]
            records.append(dict(box=view.box, tag=p["id"], equipment=p["label"],
                                x_mm=x, y_mm=y, width_mm=w, height_mm=h, mount_mm=mount,
                                body_depth_mm=body, connector_bend_mm=plug, required_depth_mm=required,
                                clear_depth_mm=clear, depth_balance_mm=clear-required if clear is not None and required is not None else None,
                                source=p["source"]))
    return records


def revision_rows(old, new):
    fields = ("slot", "x_mm", "y_mm", "face_and_edge", "plate_size_mm", "use", "kit",
              "service", "cable_or_purpose", "candidate_bore_nom_minus_plus_mm", "cut_selection_ref",
              "jacket_min_mm", "jacket_max_mm", "hole_status", "hole_nom_minus_plus_mm")
    def indexed(rows):
        return {(r["box"], r["plate"], r["entry"]):r for r in rows}
    before, after = indexed(old), indexed(new)
    changes = []
    for key in sorted(before.keys() | after.keys()):
        prev, cur = before.get(key), after.get(key)
        common = dict(box=key[0], plate=key[1], entry=key[2])
        if prev is None or cur is None:
            changes.append(dict(**common, change="added" if cur else "removed", field="entry",
                                previous=(prev or {}).get("slot"), current=(cur or {}).get("slot")))
            continue
        for field in fields:
            if prev[field] != cur[field]:
                changes.append(dict(**common, change="changed", field=field, previous=prev[field], current=cur[field]))
    return changes


def write_csv(path, rows, headings):
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=headings)
        writer.writeheader()
        for row in rows:
            # Treat identifiers and free descriptions as text when a spreadsheet opens the register.
            safe = {k: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
                    for k, v in row.items()}
            writer.writerow(safe)


def build(args):
    job = load_job(args.job)
    kits, views = analyse(job)
    masters = shared_patterns(job, views)
    entries, parts = entry_records(views, kits), part_records(views)
    checks = [c for v in views for c in v.checks]
    changes = []
    if args.previous:
        old_kits, old_views = analyse(load_job(args.previous))
        changes = revision_rows(entry_records(old_views, old_kits), entries)
    order = purchase_rows(job, kits, views) if "order" in job else []
    counts = Counter(row["status"] for row in checks)
    holes = sum(row["use"] != "undrilled" for row in entries)
    print(f"{len(job['boxes'])} box(es), {len(parts)} equipment items, {holes} physical positions "
          f"({sum(r['use']=='reserved' for r in entries)} reserved). "
          f"{counts['CONFLICT']} conflict(s), {counts['PENDING']} pending check(s).")
    if not args.out:
        for row in checks:
            print(f"{row['status']} | {row['box']} / {row['view']} / {row['item']} | {row['detail']}")
        if changes:
            print(f"{len(changes)} revision record(s). Use --out to save the comparison.")
        return 2 if counts["CONFLICT"] else 0
    if args.out.suffix.lower() != ".zip":
        raise ValueError("--out takes a .zip file path")
    if args.out.resolve() in {args.job.resolve(), args.previous.resolve() if args.previous else None}:
        raise ValueError("Choose an output file separate from the source model.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        scratch = Path(tmp)
        stage = scratch / "files"
        stage.mkdir()
        (stage/"job.json").write_text(json.dumps(job, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
        if entries:
            write_csv(stage/"entries.csv", entries, list(entries[0]))
        if parts:
            write_csv(stage/"equipment.csv", parts, list(parts[0]))
        if masters:
            slot_rows = []
            for master in masters:
                for item in master.items:
                    x, y = item["xy"] or (None, None)
                    slot_rows.append(dict(pattern=master.pattern, slot=item["slot"], x_mm=x, y_mm=y,
                                          fitted_or_sealed=" | ".join(item["fitted"]),
                                          leave_intact=" | ".join(item["solid"])))
            write_csv(stage/"master-slots.csv", slot_rows, ["pattern","slot","x_mm","y_mm","fitted_or_sealed","leave_intact"])
        write_csv(stage/"checks.csv", checks, ["box", "view", "status", "item", "detail"])
        if "order" in job:
            write_csv(stage/"purchase.csv", order, ["kit","positions","spares","gross","verified_stock","net_to_order"])
        if args.previous:
            write_csv(stage/"changes.csv", changes, ["box","plate","entry","change","field","previous","current"])
        if args.pdf or args.workshop or args.dxf:
            from layout_drawing import dxf_files, make_scenes, pdf_file
            render_views = views + masters
            scenes = [make_scenes(view) for view in render_views]
            if args.pdf or args.workshop:
                pdf_file(stage, job, render_views, kits, scenes, args.font, workshop=args.workshop)
            if args.dxf:
                cad = stage / "dxf"
                cad.mkdir()
                dxf_files(cad, job, [s for group in scenes for s in group])
        zip_path = scratch / "package.zip"
        with ZipFile(zip_path, "w", ZIP_DEFLATED) as bundle:
            for member in sorted(stage.rglob("*")):
                if member.is_file():
                    bundle.write(member, member.relative_to(stage).as_posix())
        os.replace(zip_path, args.out)
    print(args.out.resolve())
    return 2 if counts["CONFLICT"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="Job model JSON in mm.")
    parser.add_argument("--out", type=Path, help="Output ZIP. Omit to print the geometry checks.")
    parser.add_argument("--pdf", action="store_true", help="Include drawings and registers as a PDF.")
    parser.add_argument("--workshop", action="store_true", help="Include a workshop PDF with a linked index, first-off checks and detailed box sheets.")
    parser.add_argument("--dxf", action="store_true", help="Include one editable millimetre DXF per view.")
    parser.add_argument("--font", type=Path, help="Embeddable TrueType font for PDF labels, including CJK.")
    parser.add_argument("--previous", type=Path, help="Previous job JSON for an entry-by-entry comparison.")
    args = parser.parse_args()
    if (args.pdf or args.workshop or args.dxf) and not args.out:
        parser.error("Provide --out for PDF or DXF export.")
    try:
        return build(args)
    except ModuleNotFoundError as exc:
        print(f"Missing optional export dependency {exc.name}. See references/drawing-helper.md.", file=sys.stderr)
    except (ValueError, OSError, TypeError, AttributeError, KeyError) as exc:
        print(f"Could not build the package: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
