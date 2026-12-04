"""Render optional workshop shell comparisons without changing the source enclosure."""

from dataclasses import dataclass, replace
from math import ceil

from layout_model import EPS, View, complete, identifier, panel_view, pretty, rows, sizes, unique


BILINGUAL_LABELS = {
    "Workshop shell comparison": "工場箱體裝配比較",
    "As drawn": "圖紙方案",
    "Trial": "試裝方案",
    "Shell H x W x D": "箱體高闊深",
    "Backplate W x H": "背板闊高",
    "Common scale": "共同比例",
    "Open-door front view": "開門正視圖",
    "GEOMETRY SCREENED": "已作尺寸檢查",
    "PENDING": "待確認",
    "CONFLICT": "有衝突",
    "Unplaced": "未有安裝位置",
    "Known depth balance": "已知深度餘量",
    "Limiting depth balance": "最小深度餘量",
    "Depth balance pending": "深度餘量待確認",
    "Outline pending": "外形待確認",
    "Basis and notes": "依據及備註",
    "Trial note": "試裝備註",
    "Equipment footprints": "設備平面尺寸",
    "Tag / equipment": "編號及設備",
    "Items to resolve": "待處理事項",
    "Side": "方案",
    "Item": "項目",
    "Check": "檢查",
}


@dataclass
class FitSide:
    view: View
    unplaced: set[str]

    def depth(self, ids):
        candidates = []
        for item in self.view.items:
            if item["id"] not in ids:
                continue
            clear = item["clear_depth"]
            required = sum(v for v in item["stack"] if v is not None)
            exact = complete(item["stack"])
            if clear is not None and (exact or clear-required < -EPS):
                candidates.append((clear-required, item["id"], clear, required, exact))
        fully_known = bool(ids) and len(candidates) == len(ids) and all(row[4] for row in candidates)
        return fully_known, min(candidates) if candidates else None


def _side(view, required, inventory_known, explicit=()):
    view = replace(view, checks=list(view.checks))
    present = {item["id"]: item for item in view.items}
    explicit = set(explicit)
    omitted = required - present.keys()
    unplaced = omitted | (required & explicit)
    for pid in sorted(unplaced):
        view.pending(pid, "Source equipment has no placement in this arrangement.")
    if inventory_known:
        for pid in sorted((present.keys() | explicit) - required):
            view.clash(pid, "Equipment ID is outside the as-drawn inventory.")
    for pid in sorted(explicit & present.keys()):
        if present[pid]["rect"] is not None:
            view.clash(pid, "Equipment is listed as unplaced and has a located footprint.")
    if view.shell_hwd is None:
        view.pending("shell", "External shell height, width and depth are needed.")
    return FitSide(view, unplaced)


def _wrap(text, width, font, pt):
    from layout_drawing import clean
    from reportlab.lib.units import mm
    from reportlab.pdfbase.pdfmetrics import stringWidth

    text = clean(text)
    lines = []
    while text and stringWidth(text, font, pt) > width*mm:
        lo, hi = 1, len(text)
        while lo < hi:
            middle = (lo+hi+1)//2
            if stringWidth(text[:middle], font, pt) <= width*mm:
                lo = middle
            else:
                hi = middle-1
        space = text.rfind(" ", 0, lo+1)
        end = space if space > lo//2 else lo
        lines.append(text[:end].rstrip())
        text = text[end:].lstrip()
    if text or not lines:
        lines.append(text)
    return lines


def _bounds(rects):
    if not rects:
        return 0, 0, 0, 0
    return (min(x for x, y, w, h in rects), min(y for x, y, w, h in rects),
            max(x+w for x, y, w, h in rects), max(y+h for x, y, w, h in rects))


def _dimensions(values):
    return " x ".join(pretty(v) for v in values) + " mm" if values else "pending"


def _footprint(item):
    if not item:
        return ""
    x, y, w, h = item["placement"]
    size = _dimensions((w, h)) if w is not None and h is not None else "footprint pending"
    if x is not None and y is not None:
        return f"{size} at ({x:g}, {y:g})"
    return f"{size}, location pending"


def render_fit(doc, job, box, base_view, *, font, sheet, bilingual):
    """Append the box's independent trial comparisons to an open ReportLab canvas."""
    trials = rows(box, "fit_trials")
    if not trials:
        return
    if base_view is None:
        shell = sizes(box.get("shell_hwd_mm"), 3, f"{box['id']} external H/W/D")
        base_view = panel_view(box, {}, shell)
    baseline = {item["id"]: item for item in base_view.items}
    required = set(baseline)
    inventory_known = (box.get("panel") or {}).get("parts") is not None
    base = _side(base_view, required, inventory_known)
    names = set()
    for raw in trials:
        name = identifier(raw.get("name"), "fit trial name")
        unique(names, name, f"{box['id']} fit trial")
        shell = sizes(raw.get("shell_hwd_mm"), 3, f"{name} external H/W/D")
        panel = raw.get("panel")
        if panel is not None and not isinstance(panel, dict):
            raise ValueError(f"{name}: panel must be a record or null")
        view = panel_view(box, panel or {}, shell)
        if not inventory_known:
            view.pending("equipment", "As-drawn equipment inventory is needed to reconcile this trial.")
        unplaced = raw.get("unplaced", [])
        if not isinstance(unplaced, list):
            raise ValueError(f"{name}: unplaced must list source equipment IDs")
        explicit = [identifier(pid, f"{name} unplaced ID") for pid in unplaced]
        trial = _side(view, required, inventory_known, explicit)
        _render_comparison(doc, job, box, baseline, base, trial, name, raw, font, sheet, bilingual)


def _render_comparison(doc, job, box, baseline, base, trial, name, raw, font, sheet, bilingual):
    from layout_drawing import COLOURS, make_scenes
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfbase.pdfmetrics import stringWidth

    width, height = sheet
    left, right = 12, width-12
    span = right-left
    gap = 9
    col = (span-gap)/2
    sides = (base, trial)
    side_names = ("As drawn", "Trial")
    trial_items = {item["id"]: item for item in trial.view.items}
    ids = dict.fromkeys([*baseline, *trial_items, *sorted(base.unplaced | trial.unplaced)])
    tags = {pid: f"#{i}" for i, pid in enumerate(ids, 1)}
    ink = "#1C3442"
    muted = "#446270"
    accent = "#245B67"

    def t(text):
        return f"{text} / {BILINGUAL_LABELS[text]}" if bilingual else text

    def label(x, y, text, pt=9, colour=ink, align="left"):
        doc.setFont(font, pt)
        doc.setFillColor(HexColor(colour))
        draw = {"left": doc.drawString, "center": doc.drawCentredString, "right": doc.drawRightString}[align]
        draw(x*mm, y*mm, text)

    def line(x, y, u, v, colour=muted, weight=.22):
        doc.setStrokeColor(HexColor(colour))
        doc.setLineWidth(weight*mm)
        doc.line(x*mm, y*mm, u*mm, v*mm)

    def short(text, available, pt):
        first, *rest = _wrap(text, available, font, pt)
        if rest:
            return _wrap(first, available - stringWidth("...", font, pt)/mm, font, pt)[0] + "..."
        return first

    def metric(x, y, heading, value, colour=ink):
        message = f"{t(heading)} {value}"
        if bilingual and stringWidth(message, font, 8) > col*mm:
            message = f"{BILINGUAL_LABELS[heading]} {value}"
        size = min(8, 8*col*mm/stringWidth(message, font, 8))
        label(x, y, message, size, colour)

    def header(continued=False):
        sub = short(f"{job['project']}   /   {job['revision']}", span, 9)
        label(left, height-10, sub, colour=muted)
        line(left, height-13, right, height-13)
        label(left, height-21, short(t("Workshop shell comparison"), span, 15), 15)
        identity = f"{box['id']}   /   {name}" + ("   /   continued" if continued else "")
        label(left, height-28, short(identity, span, 9), colour=muted)
        return height-34

    def page_break():
        doc.showPage()
        return header(continued=True)

    def table(y, title, heads, fractions, data):
        if not data:
            return y
        widths = [span*f for f in fractions]

        def heading(y):
            if y < 29:
                y = page_break()
            label(left, y, t(title), 10, accent)
            y -= 5
            doc.setFillColor(HexColor("#E3EDEE"))
            doc.rect(left*mm, (y-6)*mm, span*mm, 7*mm, fill=1, stroke=0)
            x = left
            for head, w in zip(heads, widths):
                label(x+1, y-3, short(t(head), w-2, 8), 8)
                x += w
            return y-9

        y = heading(y)
        for fields in data:
            wrapped = [_wrap(v, w-2, font, 8) for v, w in zip(fields, widths)]
            row_lines = max(map(len, wrapped))
            for index in range(row_lines):
                if y < 13:
                    y = heading(page_break())
                x = left
                for cell, w in zip(wrapped, widths):
                    if index < len(cell):
                        label(x+1, y, cell[index], 8)
                    x += w
                y -= 3.8
            line(left, y+1.6, right, y+1.6, "#D0DCDD", .15)
            y -= 1.3
        return y-5

    plans = [make_scenes(side.view)[0].rects for side in sides]
    bounds = [_bounds([rect for _, rect in plan]) for plan in plans]
    top = header()
    plot_top = top-20
    plot_height = max(32, min(103, height*.40, plot_top-42))
    plot_bottom = plot_top-plot_height
    denom = max(1, ceil(max(max((x1-x0)/(col-22), (y1-y0)/(plot_height-11))
                          for x0, y0, x1, y1 in bounds)-EPS))

    for i, (side, rects, bound) in enumerate(zip(sides, plans, bounds)):
        view = side.view
        x = left+i*(col+gap)
        label(x, top, t(side_names[i]), 11, accent)
        for dy, title, dimensions in ((5, "Shell H x W x D", view.shell_hwd), (10, "Backplate W x H", view.size)):
            metric(x, top-dy, title, _dimensions(dimensions))
        x0, y0, x1, y1 = bound
        ox = x+(col-(x1-x0)/denom)/2-x0/denom+2
        oy = plot_bottom+(plot_height-(y1-y0)/denom)/2-y0/denom-2
        if rects:
            for layer, (rx, ry, rw, rh) in rects:
                doc.setStrokeColor(HexColor(COLOURS[layer]))
                doc.setLineWidth((.3 if layer in {"OUTLINE", "EQUIPMENT"} else .18)*mm)
                doc.setDash([2, 2] if layer in {"CLEARANCE", "KEEPOUT"} else [])
                doc.rect((ox+rx/denom)*mm, (oy+ry/denom)*mm, rw/denom*mm, rh/denom*mm)
            doc.setDash()
            if view.size and view.size[0]/denom >= 9 and view.size[1]/denom >= 9:
                w, h = (v/denom for v in view.size)
                dim_x, dim_y = ox+x0/denom-3, oy+y1/denom+3
                line(ox, dim_y, ox+w, dim_y)
                line(ox, dim_y-1.1, ox, dim_y+1.1)
                line(ox+w, dim_y-1.1, ox+w, dim_y+1.1)
                label(ox+w/2, dim_y+1.6, pretty(view.size[0]), 7, muted, "center")
                line(dim_x, oy, dim_x, oy+h)
                line(dim_x-1.1, oy, dim_x+1.1, oy)
                line(dim_x-1.1, oy+h, dim_x+1.1, oy+h)
                label(dim_x-1.6, oy+h/2, pretty(view.size[1]), 7, muted, "right")
            for item in view.items:
                if item["rect"]:
                    rx, ry, rw, rh = item["rect"]
                    pid = item["id"]
                    tag = pid if stringWidth(pid, font, 7.5) < (rw/denom-2)*mm else tags[pid]
                    label(ox+(rx+rw/2)/denom, oy+(ry+rh/2)/denom-.8, tag, 7.5, align="center")
        else:
            label(x+col/2, plot_top-plot_height/2, t("Outline pending"), 9, muted, "center")
        status = view.status
        colour = {"CONFLICT": "#A42C26", "PENDING": "#785425"}.get(status, "#216359")
        label(x, plot_bottom-4, t(status), 9, colour)
        fully_known, limiting = side.depth(set(baseline))
        if limiting:
            balance, pid, clear, required, exact = limiting
            balance_label = f"{balance:+g}" if abs(balance) > EPS else "0"
            heading = "Limiting depth balance" if fully_known else "Known depth balance"
            symbol = "" if exact else "<= "
            qualifier = "" if exact else "at least "
            metric(x, plot_bottom-9, heading, f"{symbol}{balance_label} mm", accent)
            amounts = f"{clear:g} clear, {qualifier}{required:g} required"
            reference = f"{tags[pid]}  {pid}  /  {amounts}"
            if stringWidth(reference, font, 8) > col*mm:
                reference = f"{tags[pid]}  /  {amounts}"
            label(x, plot_bottom-13.5, reference, 8)
        else:
            label(x, plot_bottom-9, t("Depth balance pending"), 8, muted)
        if side.unplaced:
            unplaced = ", ".join(sorted(side.unplaced))
            unplaced_label = f"{t('Unplaced')} {unplaced}"
            if stringWidth(unplaced_label, font, 8) > col*mm:
                unplaced_label = f"{t('Unplaced')} ({len(side.unplaced)})"
            label(x, plot_bottom-18, unplaced_label, 8, colour)
    label(right, plot_top+4, f"{t('Common scale')}   1:{denom}", 8, muted, "right")
    label(left, plot_top+4, short(t("Open-door front view"), col, 8), 8, muted)
    line(left, plot_bottom, right, plot_bottom, "#A4B7BD")
    y = plot_bottom-24
    note = ("Check first-off door closure, cable bends, terminals, heat and access. "
            "Dimensions are for workshop coordination.")
    sources = [[t("As drawn"), box.get("source") or f"{job['project']} / {job['revision']}"],
               [t("Trial"), f"{name} / {raw.get('source') or 'Reference pending'}"],
               ["First-off", note]]
    trial_note = raw.get("fit_note")
    if trial_note and len(_wrap(trial_note, .78*span-2, font, 8)) <= 2:
        sources.append([t("Trial note"), trial_note])
        trial_note = None
    y = table(y, "Basis and notes", ("Side", "Check"), (.22, .78), sources)
    footprint_rows = []
    for pid in ids:
        label_text = (baseline.get(pid) or trial_items[pid])["label"]
        left_cell = t("Unplaced") if pid in base.unplaced else _footprint(baseline.get(pid))
        right_cell = t("Unplaced") if pid in trial.unplaced else _footprint(trial_items.get(pid))
        footprint_rows.append([f"{tags[pid]}  {pid}" + (f" / {label_text}" if label_text != pid else ""),
                               left_cell, right_cell])
    findings = []
    for side_name, side in zip(side_names, sides):
        by_check = {}
        for check in side.view.checks:
            key = (check["status"], check["detail"])
            by_check.setdefault(key, []).append(check["item"])
        for (status, detail), items in sorted(by_check.items()):
            findings.append([t(side_name), ", ".join(dict.fromkeys(items)), f"{t(status)}. {detail}"])
    y = table(y, "Items to resolve", ("Side", "Item", "Check"), (.18, .26, .56), findings)
    y = table(y, "Equipment footprints", ("Tag / equipment", "As drawn", "Trial"), (.38, .31, .31), footprint_rows)
    if trial_note:
        table(y, "Trial note", ("Check",), (1,), [[trial_note]])
    doc.showPage()
