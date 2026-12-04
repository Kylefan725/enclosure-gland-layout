"""Read a rectangular enclosure job in millimetres and screen its proposed arrangement."""
import math
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_CEILING
from itertools import combinations


EPS = 1e-7


def number(value, label, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label}: expected a finite number")
    if minimum is not None and value < minimum:
        raise ValueError(f"{label}: expected a value of at least {minimum}")
    return value


def values(value, count, label, minimum=0):
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f"{label}: expected {count} values or null")
    return tuple(number(v, label, minimum) for v in value)

def partial_values(value, count, label, minimum=0):
    if value is None:
        return (None,) * count
    if not isinstance(value, list) or len(value) != count:
        raise ValueError(f"{label}: expected {count} values or null")
    return tuple(number(v, label, minimum) if v is not None else None for v in value)


def complete(vector):
    return all(v is not None for v in vector)


def sizes(value, count, label):
    result = values(value, count, label)
    if result is not None and min(result) <= 0:
        raise ValueError(f"{label}: dimensions must be positive")
    return result


def measure(value, label, allow_zero=False):
    if value is None:
        return None
    result = number(value, label)
    if result == 0 and not allow_zero:
        raise ValueError(f"{label}: expected a positive measurement")
    return result


def interval(value, label):
    result = sizes(value, 2, label)
    if result and result[0] > result[1]:
        raise ValueError(f"{label}: minimum exceeds maximum")
    return result


def rectangle(value, label):
    rect = values(value, 4, label, minimum=None)
    if rect is not None and min(rect[2:]) <= 0:
        raise ValueError(f"{label}: width and height must be positive")
    return rect


def identifier(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: a nonempty identifier is required")
    return value.strip()


def unique(seen, key, label):
    if key in seen:
        raise ValueError(f"{label}: duplicate {key}")
    seen.add(key)


def rows(record, key):
    value = record.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key}: expected a list of records")
    return value


def pretty(value):
    return "" if value is None else f"{value:g}"


def bore_label(bore):
    return "" if not bore else f"{bore[0]:g} -{bore[1]:g}/+{bore[2]:g}"


@dataclass
class View:
    box: str
    name: str
    kind: str
    size: object
    face: str
    shell: object = None
    shell_hwd: object = None
    clear_depth: object = None
    pattern: str = ""
    edge_label: str = ""
    plate_notes: list = field(default_factory=list)
    keepouts: list = field(default_factory=list)
    rails: list = field(default_factory=list)
    items: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    def flag(self, status, subject, detail):
        self.checks.append(dict(box=self.box, view=self.name, status=status, item=subject, detail=detail))

    def pending(self, item, detail):
        self.flag("PENDING", item, detail)

    def clash(self, item, detail):
        self.flag("CONFLICT", item, detail)

    @property
    def status(self):
        if any(c["status"] == "CONFLICT" for c in self.checks):
            return "CONFLICT"
        if self.kind == "master":
            return "PATTERN REFERENCE"
        return "PENDING" if self.checks else "GEOMETRY SCREENED"


def obstacles(view, source):
    if source.get("keepouts") is None:
        view.pending("keep-outs", "Obstructions and usable flat area need a drawing or measurement.")
    labels = set()
    for obj in rows(source, "keepouts"):
        label = identifier(obj.get("id"), "keep-out ID")
        unique(labels, label, "keep-out ID")
        rect = rectangle(obj.get("rect_mm"), label)
        if rect:
            view.keepouts.append((label, rect))
        else:
            view.pending(label, "Keep-out dimensions or location are missing.")


def expanded(rect, margin):
    x, y, w, h = rect
    left, bottom, right, top = margin or (0, 0, 0, 0)
    return x-left, y-bottom, w+left+right, h+bottom+top


def overlap(a, b):
    x, y, w, h = a
    u, v, p, q = b
    return min(x+w, u+p)-max(x, u) > EPS and min(y+h, v+q)-max(y, v) > EPS


def inside(rect, size):
    x, y, w, h = rect
    return x >= -EPS and y >= -EPS and x+w <= size[0]+EPS and y+h <= size[1]+EPS


def panel_view(box, panel, shell):
    size = sizes(panel.get("size_mm"), 2, "backplate size")
    view = View(box["id"], "Backplate", "panel", size, "Open door. Origin at lower-left of the mounting backplate.")
    view.shell_hwd = shell
    view.clear_depth = measure(panel.get("clear_depth_mm"), "backplate-to-door depth", allow_zero=True)
    offset = values(panel.get("offset_mm"), 2, "backplate offset")
    if shell and offset:
        sh, sw, _ = shell
        view.shell = (-offset[0], -offset[1], sw, sh)
        if size and not inside((*offset, *size), (sw, sh)):
            view.clash("backplate", "Located backplate extends beyond the external shell.")
    if shell and view.clear_depth is not None and view.clear_depth > shell[2]+EPS:
        view.clash("depth", "Stated clear internal depth exceeds the external shell depth.")
    if not size:
        view.pending("backplate", "Usable mounting width and height are missing.")
    if shell and not offset:
        view.pending("backplate", "Backplate position within the shell is unknown. Only the backplate is located.")
    obstacles(view, panel)
    for rail in rows(panel, "rails"):
        name = identifier(rail.get("id"), "rail ID")
        rect = rectangle(rail.get("rect_mm"), name)
        if rect:
            view.rails.append((name, rect))
            if size and not inside(rect, size):
                view.clash(name, "Rail extends outside the mounting backplate.")
        else:
            view.pending(name, "Rail location or size is pending.")
    if panel.get("parts") is None:
        view.pending("equipment", "Equipment inventory is pending.")
    seen = set()
    for part in rows(panel, "parts"):
        pid = identifier(part.get("id"), "part ID")
        unique(seen, pid, f"{view.box} part ID")
        placement = partial_values(part.get("rect_mm"), 4, f"{pid} placement", minimum=None)
        if any(v is not None and v <= 0 for v in placement[2:]):
            raise ValueError(f"{pid}: known equipment width and height must be positive")
        rect = placement if complete(placement) else None
        margin_values = partial_values(part.get("clear_lbrt_mm"), 4, f"{pid} installation margins")
        margin = tuple(v or 0 for v in margin_values)
        stack = partial_values(part.get("stack_mm"), 3, f"{pid} depth stack")
        if stack[1] is not None and stack[1] <= 0:
            raise ValueError(f"{pid}: body depth must be positive")
        clear = measure(part.get("clear_depth_mm"), f"{pid} local depth", allow_zero=True)
        if clear is None:
            clear = view.clear_depth
        if clear is not None and shell and clear > shell[2]+EPS:
            view.clash(pid, "Local clear depth exceeds the external shell depth.")
        item = dict(id=pid, label=part.get("label", pid), rect=rect, placement=placement, margin=margin,
                    stack=stack, clear_depth=clear, source=part.get("source", ""))
        view.items.append(item)
        if not item["source"]:
            view.pending(pid, "Record the source or estimating basis for this equipment.")
        if not complete(margin_values):
            view.pending(pid, "Installation and service margins are missing.")
        if clear is None:
            view.pending(pid, "Closed-door clear depth at this item is unknown.")
        if not complete(stack):
            view.pending(pid, "Complete the mount, body and connector/bend projection stack.")
        needed = sum(v for v in stack if v is not None)
        if clear is not None and needed > clear+EPS:
            qualifier = "" if complete(stack) else "at least "
            view.clash(pid, f"Needs {qualifier}{needed:g} mm from the mounting face. Clear depth is {clear:g} mm.")
        if size and any(v is not None and v > lim+EPS for v, lim in zip(placement[2:], size)):
            view.clash(pid, "Known equipment footprint exceeds the usable backplate dimensions.")
        if not rect:
            view.pending(pid, "Mounted footprint or location is missing.")
            continue
        space = expanded(rect, margin)
        if size and not inside(space, size):
            view.clash(pid, "Equipment or its exclusive installation zone extends outside the usable backplate.")
        for oid, obstacle in view.keepouts:
            if overlap(space, obstacle):
                view.clash(pid, f"Installation zone intersects {oid}.")
    for a, b in combinations([i for i in view.items if i["rect"]], 2):
        if overlap(expanded(a["rect"], a["margin"]), expanded(b["rect"], b["margin"])):
            view.clash(f"{a['id']} / {b['id']}", "Equipment footprints or exclusive installation zones overlap.")
    return view


def kits_from(job):
    kits = {}
    for key, raw in job.get("fittings", {}).items():
        bore = values(raw.get("bore_mm"), 3, f"{key} bore and tolerances")
        if bore and bore[0]-bore[1] <= 0:
            raise ValueError(f"{key}: nominal bore minus tolerance must be positive")
        kits[key] = dict(
            thread=raw.get("thread", ""), hardware=measure(raw.get("hardware_od_mm"), key),
            tool=measure(raw.get("tool_od_mm"), key), clamp=interval(raw.get("clamp_mm"), key),
            plate=interval(raw.get("plate_range_mm"), key), bore=bore,
            source=raw.get("source", ""), seal=raw.get("idle_seal", ""))
    return kits


def to_rect(point, rect):
    x, y = point
    u, v, w, h = rect
    return math.hypot(max(u-x, x-u-w, 0), max(v-y, y-v-h, 0))


def covers(limits, required):
    return bool(limits and required and limits[0]-EPS <= required[0] and required[1] <= limits[1]+EPS)


def sizing_kit(entry, kits, od, thickness, view):
    key = entry.get("kit")
    options = entry.get("kit_options", [])
    if not isinstance(options, list) or any(not isinstance(k, str) or k not in kits for k in options):
        raise ValueError(f"{entry['id']}: kit_options must list known fitting keys")
    if key or entry["use"] == "undrilled":
        return key
    if not options:
        matches = [name for name, kit in kits.items() if covers(kit["clamp"], od)]
        if matches:
            view.pending(entry["id"], "OD range matches " + ", ".join(matches) +
                         ". Identify the service-compatible kit options for sizing.")
        return None
    if od and thickness:
        for key in options:
            kit = kits[key]
            if (covers(kit["clamp"], od) and covers(kit["plate"], (thickness, thickness))
                    and kit["source"] and kit["bore"] and (entry["use"] != "reserved" or kit["seal"])):
                return key
    view.pending(entry["id"], "No documented option could be matched to the cable OD and plate. Confirm fitting data.")
    return None


def fit_entry(view, item, kit, thickness):
    eid = item["id"]
    if not kit:
        view.pending(eid, "Select a complete fitting or blanking kit.")
        return
    if not kit["source"]:
        view.pending(eid, "Fitting data source is missing.")
    if item["use"] == "reserved" and not kit["seal"]:
        view.pending(eid, "Identify the rated closure for this drilled reserve.")
    if item["use"] == "cabled" and not item["route"]:
        view.pending(eid, "Physical cable or sheath reference is missing.")
    needs_clamp = item["use"] == "cabled" or item["od"] is not None
    if needs_clamp:
        if not item["od"] or not kit["clamp"]:
            view.pending(eid, "Delivered jacket or selected sealing range is unknown.")
        elif not covers(kit["clamp"], item["od"]):
            view.clash(eid, "Cable OD range extends outside the selected gland's clamp range.")
    if thickness and kit["plate"]:
        if not kit["plate"][0]-EPS <= thickness <= kit["plate"][1]+EPS:
            view.clash(eid, "Plate thickness falls outside the selected fitting grip range.")
    elif not kit["plate"]:
        view.pending(eid, "Fit to plate thickness needs the supplier's grip range.")
    grip_ok = thickness is not None and covers(kit["plate"], (thickness, thickness))
    if (grip_ok and kit["source"] and kit["bore"] and (not needs_clamp or covers(kit["clamp"], item["od"]))
            and (item["use"] != "reserved" or kit["seal"])):
        item["hole"] = kit["bore"]
        item["hole_status"] = "Selected" if item["cut_ref"] and item["explicit_kit"] else "Proposed"
    if item["hole_status"] == "Pending":
        view.pending(eid, "Set out the centre only until a compatible, documented mounting hole is established.")
    elif item["hole_status"] == "Proposed":
        view.pending(eid, "Check the proposed gland and record the job's fitting selection before cutting.")
    if not kit["hardware"] or not kit["tool"]:
        view.pending(eid, "Hardware or tool envelope is missing. Available space is only partly checked.")


def plate_view(box, plate, patterns, kits, entry_ids):
    pattern = plate.get("pattern")
    if pattern not in patterns:
        raise ValueError(f"{box['id']} / {plate['id']}: unknown plate pattern {pattern!r}")
    p = patterns[pattern]
    size = sizes(p.get("size_mm"), 2, f"{pattern} plate")
    face = p.get("face") or ""
    view = View(box["id"], plate["id"], "plate", size, face)
    view.pattern = pattern
    notes = plate.get("workshop_notes", [])
    if not isinstance(notes, list) or any(not isinstance(note, str) for note in notes):
        raise ValueError(f"{view.box}/{view.name}: workshop_notes must be a list of strings")
    view.plate_notes = notes
    view.edge_label = p.get("bottom_edge_label", "")
    thickness = measure(p.get("thickness_mm"), "plate thickness")
    edge = measure(p.get("edge_gap_mm"), "edge allowance", allow_zero=True)
    gap = measure(p.get("part_gap_mm"), "hardware gap", allow_zero=True)
    slots = {s: values(pt, 2, f"{pattern}/{s}", minimum=None) for s, pt in p.get("slots", {}).items()}
    if not size or not face:
        view.pending(pattern, "Identify exact plate outline, working face and reference edge.")
    if not thickness or edge is None or gap is None:
        view.pending(pattern, "Confirm thickness and specified edge and inter-fitting allowances.")
    obstacles(view, p)
    if plate.get("entries") is None:
        view.pending("entries", "Cable and reserve inventory is pending.")
    assigned = set()
    for entry in rows(plate, "entries"):
        eid = identifier(entry.get("id"), "entry ID")
        unique(entry_ids, eid, f"{view.box} entry ID")
        use = entry.get("use")
        if use not in {"cabled", "reserved", "undrilled"}:
            raise ValueError(f"{eid}: use must be cabled, reserved or undrilled")
        slot = entry.get("slot")
        if slot is not None:
            if slot not in slots:
                raise ValueError(f"{eid}: unknown slot {slot!r} on {pattern}")
            unique(assigned, slot, f"{view.box}/{view.name} slot")
        jacket = entry.get("od_mm")
        if isinstance(jacket, (int, float)):
            jacket = [jacket, jacket]
        od = interval(jacket, eid)
        kit_id = sizing_kit(entry, kits, od, thickness, view)
        if kit_id and kit_id not in kits:
            raise ValueError(f"{eid}: unknown fitting key {kit_id!r}")
        cut_ref = entry.get("cut_ref") or ""
        if use == "undrilled" and cut_ref:
            raise ValueError(f"{eid}: undrilled metal cannot carry a cut selection")
        item = dict(id=eid, slot=slot, xy=slots.get(slot), use=use, service=identifier(entry.get("service"), eid),
                    route=entry.get("route", ""), kit=kit_id, od=od, cut_ref=cut_ref,
                    explicit_kit=bool(entry.get("kit")), hole=None, hole_status="Leave intact" if use == "undrilled" else "Pending",
                    source=entry.get("source", ""), hardware=None, tool=None)
        view.items.append(item)
        if use == "undrilled":
            continue
        if not item["source"]:
            view.pending(eid, "Record the drawing, schedule or instruction for this opening.")
        kit = kits.get(kit_id)
        fit_entry(view, item, kit, thickness)
        if kit:
            item["hardware"], item["tool"] = kit["hardware"], kit["tool"]
            if item["hole"]:
                item["hardware"] = max(item["hardware"] or 0, item["hole"][0]+item["hole"][2])
        pt = item["xy"]
        if pt is None:
            view.pending(eid, "Centre has not been located on the physical plate.")
            continue
        x, y = pt
        radius = (item["hardware"] or 0)/2
        if size and min(x, y, size[0]-x, size[1]-y) < radius+(edge or 0)-EPS:
            view.clash(eid, "Centre or hardware falls outside the usable plate edge allowance.")
        for oid, rect in view.keepouts:
            if to_rect(pt, rect) <= EPS or to_rect(pt, rect) < max(radius, (item["tool"] or 0)/2)-EPS:
                view.clash(eid, f"Hardware or tool intersects {oid}.")
    located = [i for i in view.items if i["xy"] is not None]
    for a, b in combinations(located, 2):
        key = f"{a['id']} / {b['id']}"
        distance = math.dist(a["xy"], b["xy"])
        if distance <= EPS:
            view.clash(key, "Two assigned slots share a centre. Check any instruction to leave metal intact.")
            continue
        if "undrilled" in (a["use"], b["use"]):
            continue
        if a["hardware"] and b["hardware"]:
            clear = distance-(a["hardware"]+b["hardware"])/2
            if clear < (gap or 0)-EPS:
                view.clash(key, f"Static gap {clear:.2f} mm is below the model allowance.")
        for tool, neighbour in ((a, b), (b, a)):
            if tool["tool"] and neighbour["hardware"] and distance < (tool["tool"]+neighbour["hardware"])/2-EPS:
                view.clash(key, f"Tool at {tool['id']} overlaps installed hardware at {neighbour['id']}.")
    return view


def analyse(job):
    identifier(job.get("project"), "project")
    identifier(job.get("revision"), "revision")
    if not sizes(job.get("paper_mm", [420, 297]), 2, "paper size"):
        raise ValueError("Supply paper width and height or omit paper_mm to use A3 landscape.")
    kits = kits_from(job)
    patterns = job.get("patterns", {})
    views, seen = [], set()
    if not rows(job, "boxes"):
        raise ValueError("List the physical enclosures in boxes.")
    for box in job["boxes"]:
        bid = identifier(box.get("id"), "box ID")
        unique(seen, bid, "physical box ID")
        shell = sizes(box.get("shell_hwd_mm"), 3, f"{bid} external H/W/D")
        panels = box.get("panel")
        face_ids, entry_ids = set(), set()
        if panels is not None:
            face_ids.add("Backplate")
            views.append(panel_view(box, panels, shell))
        for plate in rows(box, "plates"):
            unique(face_ids, identifier(plate.get("id"), "plate ID"), f"{bid} view")
            views.append(plate_view(box, plate, patterns, kits, entry_ids))
        if not face_ids:
            raise ValueError(f"{bid}: include a panel or a plate to identify the requested scope")
    return kits, views


def shared_patterns(job, views):
    masters = []
    for family, pattern in job.get("patterns", {}).items():
        used = [v for v in views if v.kind == "plate" and v.pattern == family]
        if len(used) < 2:
            continue
        first = used[0]
        view = View("Master pattern", family, "master", first.size, first.face)
        view.keepouts, view.edge_label, view.pattern = first.keepouts, first.edge_label, family
        for slot, point in pattern.get("slots", {}).items():
            fitted, solid = [], []
            for plate in used:
                entry = next((i for i in plate.items if i["slot"] == slot), None)
                unit = f"{plate.box} / {plate.name}"
                if entry and entry["use"] != "undrilled":
                    fitted.append(unit + " / " + entry["id"])
                else:
                    solid.append(unit)
            view.items.append(dict(id=slot, slot=slot, xy=point, fitted=fitted, solid=solid))
        masters.append(view)
    return masters


def purchase_rows(job, kits, views):
    counts = Counter(i["kit"] for v in views if v.kind == "plate" for i in v.items if i["use"] != "undrilled")
    order = job.get("order") or {}
    rate = order.get("spare_fraction")
    if rate is not None:
        number(rate, "spare fraction")
    stock = order.get("stock", {})
    for key, units in stock.items():
        if key not in kits or type(units) is not int or units < 0:
            raise ValueError(f"{key}: stock needs a known kit and a non-negative whole quantity")
    result = []
    for key, installed in sorted(counts.items(), key=lambda x: x[0] or ""):
        spare = gross = net = None
        if key and rate is not None:
            spare = int((Decimal(installed)*Decimal(str(rate))).to_integral_value(rounding=ROUND_CEILING))
            gross = installed+spare
            if key in stock:
                net = max(gross-stock[key], 0)
        result.append(dict(kit=key or "Unselected", positions=installed, spares=spare, gross=gross,
                           verified_stock=stock.get(key), net_to_order=net))
    return result
