"""Full-size workshop plates with a register fitted on the same page."""
import math
import re
from collections import Counter

from layout_model import bore_label, pretty


_ZH = {
    "Sheet": "圖頁",
    "Entry plate": "入線板",
    "Entry register": "入線位置表",
    "Slot": "孔位",
    "Entry ID": "入線編號",
    "Use": "狀態",
    "Service": "用途",
    "Tag / route": "標籤及走線",
    "Kit / OD": "配件及外徑",
    "Bore / status": "開孔及狀態",
    "Face and datum": "面向及基準",
    "Cut-out key": "開孔圖例",
    "Fitting notes": "配件備註",
    "Leave intact": "保留原板",
    "Solid circle  Selected bore": "實線圓：已選孔徑",
    "Dashed circle  Proposed bore": "虛線圓：擬用孔徑",
    "?  Pending bore (centre only)": "問號：孔徑待定，僅定位",
    "KEEP SOLID  Leave intact": "保留原板，勿鑽孔",
    "0,0 at viewed lower-left. +X right and +Y up.": "圖示左下角為原點，X 向右，Y 向上。",
    "Print at 100% actual size. Measure both bars before marking.": "按實際大小列印。劃線前量度兩條比例尺。",
}
BILINGUAL_TEXT = "".join(_ZH.values())

_COLUMNS = (
    ("Slot", 6), ("Entry ID", 14), ("Use", 9), ("Service", 11), ("Tag / route", 22),
    ("X", 5), ("Y", 5), ("Kit / OD", 11), ("Bore / status", 17),
)
_INK = "#173344"
_TEAL = "#285B63"
_RULE = "#ADC2C5"
_MARGIN = 12
_GAP = 8
_REGISTER_PT = 7.2
_REGISTER_LEADING = 3.3


def _entry_fields(item):
    x, y = item["xy"] or (None, None)
    fit = [item["kit"] or ""]
    if item["od"]:
        lo, hi = map(pretty, item["od"])
        fit.append(f"Ø{lo}" if lo == hi else f"Ø{lo}–{hi}")
    bore = [item["hole_status"]]
    if item["hole"]:
        bore.append("Ø" + bore_label(item["hole"]))
    if item["cut_ref"] and item["hole_status"] == "Selected":
        bore.append(item["cut_ref"])
    return (item["slot"], item["id"], item["use"], item["service"], item["route"],
            pretty(x), pretty(y), " ".join(fit), bore)


def render_plate(doc, job, view, scene, *, font, sheet, bilingual):
    """Render one unscaled page, or leave the canvas untouched if it cannot fit."""
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics

    from layout_drawing import COLOURS, clean

    if view.kind != "plate" or not view.size or not view.items:
        return False

    width, height = job.get("paper_mm", (420, 297))
    left = _MARGIN
    right = width - 18
    span = right - left

    def local(label):
        return f"{label} / {_ZH[label]}" if bilingual and label in _ZH else label

    def measure(value, point_size):
        return pdfmetrics.stringWidth(value, font, point_size) / mm

    def wrap(value, limit, point_size):
        value = clean(value)
        lines = []
        while value:
            first, last = 1, len(value)
            while first < last:
                middle = (first + last + 1) // 2
                if measure(value[:middle], point_size) <= limit:
                    first = middle
                else:
                    last = middle - 1
            end = first
            if end < len(value):
                space = value.rfind(" ", 0, end + 1)
                end = space if space > end // 2 else end
            lines.append(value[:end])
            value = value[end:].lstrip()
        return lines or [""]

    sequence = f"{sheet:02}" if isinstance(sheet, int) else clean(sheet)
    sheet_name = f"{local('Sheet')} {sequence}"
    project = f"{job['project']} / {job['revision']}"
    project_span = span - measure(sheet_name, 9) - _GAP
    if project_span < 25:
        return False
    project_lines = wrap(project, project_span, 9)
    title_lines = wrap(f"{view.box} / {view.name}", span, 19)
    count = Counter(item["use"] for item in view.items)
    cabled, reserved, intact = (count[key] for key in ("cabled", "reserved", "undrilled"))
    occupied = {item["slot"] for item in view.items}
    unused = [slot for slot in job.get("patterns", {}).get(view.pattern, {}).get("slots", {}) if slot not in occupied]
    intact += len(unused)
    w, h = view.size
    detail = (f"{local('Entry plate')}  •  {w:g} × {h:g} mm  •  {view.pattern}  •  "
              f"1:1 at {width:g} × {height:g} mm  •  {view.status}")
    if not scene.holes and scene.centres:
        detail += "  •  CENTRE SET-OUT ONLY"
    physical = cabled + reserved
    quantity = (f"{physical} {'opening' if physical == 1 else 'openings'} scheduled  •  "
                f"{cabled} cabled / {reserved} reserved / {intact} leave intact")
    detail_lines = wrap(detail, span, 9) + wrap(quantity, span, 9)
    plot_top = height - 17 - len(project_lines)*4 - len(title_lines)*8 - len(detail_lines)*4.5

    face = view.face or "Working face and physical reference edge pending."
    notes = [("Face and datum", [face, local("0,0 at viewed lower-left. +X right and +Y up.")]),
             ("Cut-out key", [local(key) for key in ("Solid circle  Selected bore", "Dashed circle  Proposed bore",
                                                     "?  Pending bore (centre only)", "KEEP SOLID  Leave intact")])]
    fitting_notes = []
    if any(re.search(r"\b(?:fib(?:re|er)|optical)\b", item["service"], re.I) for item in view.items):
        fitting_notes.append("Confirm physical fibre sheaths and gland allocation.")
    fittings = job.get("fittings", {})
    closures = {}
    for item in view.items:
        if item["use"] == "reserved":
            seal = fittings.get(item["kit"], {}).get("idle_seal") or "Fit a compatible rated seal when idle."
            closures.setdefault(seal, []).append(item["slot"] or item["id"])
    fitting_notes.extend(f"{', '.join(slots)}  {seal}" for seal, slots in closures.items())
    fitting_notes.extend(view.plate_notes)
    if fitting_notes:
        notes.append(("Fitting notes", fitting_notes))
    if unused:
        notes.append(("Leave intact", [", ".join(unused)]))

    x0, y0, x1, y1 = scene.bounds
    geometry_text = []
    for layer, x, y, value, size, align in scene.texts:
        if layer in ("ORIGIN_NOTE", "DATUM"):
            continue
        value, size = clean(value), max(6.5, size*mm)
        length = measure(value, size)
        shift = {"left": 0, "center": length/2, "right": length}[align]
        x0, x1 = min(x0, x-shift), max(x1, x-shift+length)
        y0, y1 = min(y0, y-size*.25/mm), max(y1, y+size/mm)
        geometry_text.append((layer, x, y, value, size, align))
    for layer, (x, y, rw, rh) in scene.rects:
        x0, x1 = min(x0, x), max(x1, x+rw)
        y0, y1 = min(y0, y), max(y1, y+rh)
    for layer, (x, y, u, v) in scene.lines:
        x0, x1 = min(x0, x, u), max(x1, x, u)
        y0, y1 = min(y0, y, v), max(y1, y, v)
    for layer, x, y, radius, _, _ in scene.holes:
        x0, x1 = min(x0, x-radius), max(x1, x+radius)
        y0, y1 = min(y0, y-radius), max(y1, y+radius)
    plot_width = x1 - x0
    if plot_width > span - 2:
        return False
    aside = span - plot_width - _GAP >= 70
    plot_left = left + 1 if aside else left + (span - plot_width) / 2
    ox, oy = plot_left - x0, plot_top - y1
    note_left = plot_left + plot_width + _GAP if aside else left
    note_top = plot_top - 3 if aside else oy + y0 - 8
    edge = clean(view.edge_label)
    if edge and measure(edge, 8) > plot_width:
        return False
    note_lines = []
    note_bottom = note_top
    note_span = right - note_left if aside else (span - _GAP*(len(notes)-1))/len(notes)
    note_x, note_y = note_left, note_top
    for heading, paragraphs in notes:
        for value in wrap(local(heading), note_span, 9):
            note_lines.append((note_x, note_y, value, 9, _TEAL))
            note_y -= 4.3
        for paragraph in paragraphs:
            for value in wrap(paragraph, note_span, 8):
                note_lines.append((note_x, note_y, value, 8, _INK))
                note_y -= 3.8
        note_y -= 2.8
        note_bottom = min(note_bottom, note_y)
        if not aside:
            note_x, note_y = note_x + note_span + _GAP, note_top

    table_top = min(oy + y0 - 10, note_bottom)
    columns = 2 if len(view.items) > 1 else 1
    table_width = (span - _GAP*(columns - 1))/columns
    col_widths = [table_width*fraction/100 for _, fraction in _COLUMNS]
    if min(col_widths) < 5:
        return False
    header_cells = [wrap(local(name), col-2, _REGISTER_PT) for (name, _), col in zip(_COLUMNS, col_widths)]
    header_height = max(map(len, header_cells))*_REGISTER_LEADING + 2.1

    def row_cells(item):
        fields = _entry_fields(item)
        return [wrap(value, col-2, _REGISTER_PT) for value, col in zip(fields[:-1], col_widths[:-1])] + [
            [line for part in fields[-1] for line in wrap(part, col_widths[-1]-2, _REGISTER_PT)]
        ]

    rows = [row_cells(item) for item in view.items]
    heights = [max(map(len, cells))*_REGISTER_LEADING + 1.6 for cells in rows]
    split = len(rows)
    if columns == 2:
        half = sum(heights) / 2
        total, best = 0, math.inf
        for index, row_height in enumerate(heights[:-1], 1):
            total += row_height
            if abs(total-half) < best:
                split, best = index, abs(total-half)
    table_bottom = table_top - 5 - header_height - max(sum(heights[:split]), sum(heights[split:]))
    footer = local("Print at 100% actual size. Measure both bars before marking.")
    footer_lines = wrap(footer, span-110, 8)
    if table_bottom < max(20, 15 + 4*len(footer_lines)):
        return False

    def label(x, y, value, size=8, colour=_INK, align="left"):
        doc.setFillColor(HexColor(colour))
        doc.setFont(font, size)
        painter = {"left": doc.drawString, "center": doc.drawCentredString, "right": doc.drawRightString}
        painter[align](x*mm, y*mm, value)

    def line(x, y, u, v, colour=_RULE, weight=.22):
        doc.setStrokeColor(HexColor(colour))
        doc.setLineWidth(weight*mm)
        doc.line(x*mm, y*mm, u*mm, v*mm)

    def fill(x, y, box_width, box_height, colour):
        doc.setFillColor(HexColor(colour))
        doc.rect(x*mm, y*mm, box_width*mm, box_height*mm, stroke=0, fill=1)

    y = height - 12
    label(right, y, sheet_name, 9, _TEAL, "right")
    for value in project_lines:
        label(left, y, value, 9, _TEAL)
        y -= 4
    line(left, y+1, right, y+1)
    y -= 7.5
    for value in title_lines:
        label(left, y, value, 19)
        y -= 8
    for value in detail_lines:
        label(left, y+2, value, 9)
        y -= 4.5

    for layer, (x, y, rw, rh) in scene.rects:
        doc.setStrokeColor(HexColor(COLOURS[layer]))
        doc.setLineWidth((.32 if layer == "OUTLINE" else .2)*mm)
        doc.setDash([2, 2] if layer == "KEEPOUT" else [])
        doc.rect((ox+x)*mm, (oy+y)*mm, rw*mm, rh*mm, fill=0)
    doc.setDash()
    for layer, (x, y, u, v) in scene.lines:
        line(ox+x, oy+y, ox+u, oy+v, COLOURS[layer])
    for layer, x, y, radius, _, _ in scene.holes:
        doc.setStrokeColor(HexColor(COLOURS[layer]))
        doc.setLineWidth(.3*mm)
        doc.setDash([3, 2] if layer == "HOLE_PROPOSED" else [])
        doc.circle((ox+x)*mm, (oy+y)*mm, radius*mm, stroke=1, fill=0)
    doc.setDash()
    for layer, x, y, value, size, align in geometry_text:
        label(ox+x, oy+y, value, size, COLOURS[layer], align)
    label(ox, oy+y0-4, "0,0", 8, _TEAL)
    if edge:
        label(ox+w/2, oy+y0-4, edge, 8, _TEAL, "center")
    for x, y, value, size, colour in note_lines:
        label(x, y, value, size, colour)

    label(left, table_top, local("Entry register"), 11, _TEAL)
    label(right, table_top, "X / Y / Ø (mm)", 8, _TEAL, "right")

    def draw_cells(x, y, cells):
        for cell, col in zip(cells, col_widths):
            for i, value in enumerate(cell):
                label(x+1, y-3.5-i*_REGISTER_LEADING, value, _REGISTER_PT)
            x += col

    for panel, (start, end) in enumerate(((0, split), (split, len(rows)))[:columns]):
        x, y = left + panel*(table_width+_GAP), table_top - 5
        fill(x, y-header_height, table_width, header_height, "#E3EDEE")
        draw_cells(x, y, header_cells)
        y -= header_height
        for index in range(start, end):
            draw_cells(x, y, rows[index])
            y -= heights[index]
            line(x, y, x+table_width, y, weight=.12)

    line(left, 11, left+100, 11, _TEAL)
    for x in (left, left+100):
        line(x, 9, x, 13, _TEAL)
    label(left+50, 14, "100 mm", 8, _TEAL, "center")
    bar = width-10
    line(bar, 11, bar, 61, _TEAL)
    for y in (11, 61):
        line(bar-2, y, bar+2, y, _TEAL)
    doc.saveState()
    doc.translate((bar+4)*mm, 36*mm)
    doc.rotate(90)
    label(0, 0, "50 mm", 8, _TEAL, "center")
    doc.restoreState()
    for i, value in enumerate(reversed(footer_lines)):
        label(left+110, 11+i*4, value, 8, _TEAL)
    doc.showPage()
    return True
