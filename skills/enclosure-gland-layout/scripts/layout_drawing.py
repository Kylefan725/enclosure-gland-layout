"""Render the same millimetre geometry to PDF and separate, locally referenced DXF views."""
import math
import re
from collections import defaultdict
from dataclasses import dataclass, field

from layout_model import bore_label, complete, expanded, pretty


COLOURS = {
    "SHELL": "#687983", "OUTLINE": "#172E42", "KEEPOUT": "#996635",
    "EQUIPMENT": "#245B67", "CLEARANCE": "#8DA5A9", "RAIL": "#719397",
    "CENTRES": "#216359", "RESERVED": "#755080", "LABELS": "#172E42",
    "DATUM": "#32656C", "DEPTH": "#346977", "UNDRILLED": "#70695E",
    "DIMENSIONS": "#536B78", "MASTER_REF": "#50728A", "ORIGIN_NOTE": "#32656C",
    "HOLE_SELECTED": "#216359", "HOLE_PROPOSED": "#986432",
}
DXF_COLOURS = dict(SHELL=8, OUTLINE=7, KEEPOUT=30, EQUIPMENT=4, CLEARANCE=8,
                   RAIL=140, CENTRES=3, RESERVED=6, LABELS=7, DATUM=5, DEPTH=4, UNDRILLED=8,
                   DIMENSIONS=8, MASTER_REF=5, ORIGIN_NOTE=5, HOLE_SELECTED=3, HOLE_PROPOSED=30)


@dataclass
class Scene:
    title: str
    info: str
    bounds: tuple
    view: object
    rects: list = field(default_factory=list)
    lines: list = field(default_factory=list)
    texts: list = field(default_factory=list)
    centres: list = field(default_factory=list)
    holes: list = field(default_factory=list)

    def text(self, layer, x, y, text, height=3, align="left"):
        self.texts.append((layer, x, y, text, height, align))


def make_scenes(view):
    w, h = view.size or (0, 0)
    info = "Outline dimensions pending."
    if view.size:
        info = f"{w:g} x {h:g} mm"
    if view.kind == "panel" and view.shell_hwd:
        sh, sw, sd = view.shell_hwd
        info += f"  |  Shell H x W x D {sh:g} x {sw:g} x {sd:g} mm"
    scene = Scene(view.name, info, (0, 0, w, h), view)
    if view.size:
        scene.rects.append(("OUTLINE", (0, 0, w, h)))
    if view.shell:
        x, y, width, height = view.shell
        scene.rects.append(("SHELL", view.shell))
        scene.bounds = (min(0, x), min(0, y), max(w, x+width), max(h, y+height))
    for label, rect in view.keepouts:
        scene.rects.append(("KEEPOUT", rect))
        rx, ry, rw, rh = rect
        if rw > 3*rh:
            scene.text("KEEPOUT", rx+rw/2, ry+rh/2, label, 2.6, "center")
        else:
            scene.text("KEEPOUT", rx+1, ry+rh/2, label, 2.6)
    for label, rect in view.rails:
        scene.rects.append(("RAIL", rect))
        scene.text("RAIL", rect[0]+1, rect[1]+1, label, 2.6)
    if view.size:
        x0, y0, x1, y1 = scene.bounds
        ydim, xdim = y1+5, x0-6
        scene.lines.extend(("DIMENSIONS", seg) for seg in [
            (0,ydim,w,ydim), (0,ydim-1.8,0,ydim+1.8), (w,ydim-1.8,w,ydim+1.8),
            (xdim,0,xdim,h), (xdim-1.8,0,xdim+1.8,0), (xdim-1.8,h,xdim+1.8,h)])
        scene.text("DIMENSIONS", w/2, ydim+1.4, f"{w:g}", 3, "center")
        scene.text("DIMENSIONS", xdim-1.5, h/2, f"{h:g}", 2.6, "right")
        scene.bounds = (xdim-2, min(-6,y0), x1, ydim+5)
    scene.text("ORIGIN_NOTE", 1, -5, "0,0   +X right / +Y up", 2.8)
    if view.edge_label and view.size:
        scene.text("DATUM", w*.53, 2, view.edge_label, 2.8)
    if view.kind == "master":
        scene.info += "  |  Select slots from the individual box sheet. This sheet indexes the common jig."
        for item in view.items:
            if item["xy"] is not None:
                x, y = item["xy"]
                scene.rects.append(("MASTER_REF", (x-.9, y-.9, 1.8, 1.8)))
                scene.text("MASTER_REF", x+2, y+1, item["slot"])
        return [scene]
    if view.kind == "plate":
        scene.info += "  |  Pattern " + view.pattern
        for item in view.items:
            if item["xy"] is None:
                continue
            x, y = item["xy"]
            if item["use"] == "undrilled":
                scene.text("UNDRILLED", x+1, y+1, f"{item['slot']} KEEP SOLID", 2.7)
                continue
            layer = "RESERVED" if item["use"] == "reserved" else "CENTRES"
            scene.centres.append((layer, x, y, item["id"], item["slot"]))
            scene.lines.extend([(layer, (x-2, y, x+2, y)), (layer, (x, y-2, x, y+2))])
            if item["hole"]:
                nominal = item["hole"][0]
                radius = nominal/2
                profile_layer = "HOLE_" + item["hole_status"].upper()
                scene.holes.append((profile_layer, x, y, radius, item["id"], item["slot"]))
                scene.text(profile_layer, x, y+radius+1.4, f"{item['slot']} Ø{nominal:g}", 2.8, "center")
            else:
                scene.text(layer, x+2.6, y+1.6, f"{item['slot']} ?", 3)
        return [scene]
    for item in view.items:
        if item["rect"]:
            x, y, width, height = item["rect"]
            if item["margin"] and any(item["margin"]):
                scene.rects.append(("CLEARANCE", expanded(item["rect"], item["margin"])))
            scene.rects.append(("EQUIPMENT", item["rect"]))
            scene.text("LABELS", x+1.6, y+height/2, item["id"])
    known = [i for i in view.items if complete(i["stack"])]
    if not known:
        return [scene]
    comparable = [i for i in known if i["clear_depth"] is not None]
    limiting = (min(comparable, key=lambda i: i["clear_depth"]-sum(i["stack"])) if comparable
                else max(known, key=lambda i: sum(i["stack"])))
    stack = limiting["stack"]
    required = sum(stack)
    clear = limiting["clear_depth"]
    message = f"{limiting['id']}: mount {stack[0]:g} + body {stack[1]:g} + plug/bend {stack[2]:g} = {required:g} mm."
    message += f" Available {clear:g} mm. Balance {clear-required:g} mm." if clear is not None else " Available closed-door depth pending."
    side = Scene("Depth section", message, (0, 0, max(required, clear or 0), 45), view)
    position = 0
    for name, span in zip(("Mount", "Body", "Plug/bend"), stack):
        if span > 0:
            side.rects.append(("EQUIPMENT" if name == "Body" else "CLEARANCE", (position, 12, span, 18)))
            if span >= 24 and (clear is None or not position <= clear <= position+span):
                side.text("LABELS", position+1.5, 19, name)
        position += span
    side.lines.append(("DATUM", (0, 5, 0, 39)))
    side.text("DATUM", 1, 40, "Mounting face")
    if clear is not None:
        side.lines.append(("DEPTH", (clear, 5, clear, 37)))
        side.text("DEPTH", max(0, clear-29), 1, "Closed door")
    return [scene, side]


def safe_piece(text):
    return re.sub(r"[^\w-]+", "-", text).strip("-")[:45] or "view"


def dxf_files(directory, job, scenes):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment
    for index, scene in enumerate(scenes, 1):
        doc = ezdxf.new("R2010")
        doc.units = 4
        for name, colour in DXF_COLOURS.items():
            doc.layers.new(name, dxfattribs={"color": colour})
        doc.appids.new("GLAND_LAYOUT")
        msp = doc.modelspace()
        for layer, (x, y, w, h) in scene.rects:
            msp.add_lwpolyline([(x,y), (x+w,y), (x+w,y+h), (x,y+h)], close=True, dxfattribs={"layer":layer})
        for layer, (x1, y1, x2, y2) in scene.lines:
            msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer":layer})
        for layer, x, y, eid, slot in scene.centres:
            point = msp.add_point((x,y), dxfattribs={"layer":layer})
            point.set_xdata("GLAND_LAYOUT", [(1000, scene.view.box), (1000, scene.view.name), (1000, eid), (1000, slot)])
        for layer, x, y, radius, eid, slot in scene.holes:
            circle = msp.add_circle((x,y), radius, dxfattribs={"layer":layer})
            circle.set_xdata("GLAND_LAYOUT", [(1000, scene.view.box), (1000, scene.view.name), (1000, eid), (1000, slot)])
        y_top = scene.bounds[3]
        notes = [
            ("LABELS", 0, y_top+21, f"{job['project']} / {job['revision']} / {scene.view.box} / {scene.title}", 4, "left"),
            ("LABELS", 0, y_top+15, f"mm / {scene.view.status} / {scene.info}", 2.8, "left"),
            ("LABELS", 0, y_top+10, view_direction(scene), 2.8, "left"),
        ]
        if scene.view.kind == "plate":
            notes.append(("LABELS", 0, y_top+5, "Nominal mounting holes in mm. See hole layer and register for status and tolerance. ? = pending.", 2.8, "left"))
        for layer, x, y, content, height, align in scene.texts+notes:
            entity = msp.add_text(content, dxfattribs={"layer":layer, "height":height})
            entity.set_placement((x,y), align=TextEntityAlignment[align.upper()])
        name = f"{index:03}-{safe_piece(scene.view.box)}-{safe_piece(scene.title)}.dxf"
        doc.saveas(directory / name)


def view_direction(scene):
    if scene.title == "Depth section":
        return "Depth check at the named item. Horizontal direction is projection from the mounting face."
    return scene.view.face or "Working face and physical reference edge pending."


def register_data(view, kits):
    if view.kind == "master":
        data = []
        for item in view.items:
            x, y = item["xy"] or (None, None)
            data.append([item["slot"], pretty(x), pretty(y), " | ".join(item["fitted"]), " | ".join(item["solid"])])
        return "Master slot index", ["Slot", "X", "Y", "Fitted or sealed on", "Leave intact on"], [.10,.08,.08,.40,.34], data
    if view.kind == "plate":
        data = []
        for i in view.items:
            x, y = i["xy"] or (None, None)
            cut = i["hole_status"]
            if i["hole"]:
                cut += " Ø" + bore_label(i["hole"])
                if i["cut_ref"] and cut.startswith("Selected"):
                    cut += " / " + i["cut_ref"]
            size = "–".join(map(pretty, i["od"])) if i["od"] else ""
            data.append([i["slot"], i["id"], i["service"], i["route"], i["use"], pretty(x), pretty(y), size, i["kit"], cut])
        return (f"{view.name} | Entry register",
                ["Slot","Entry","Service","Cable / purpose","Use","X","Y","Cable OD","Kit","Mounting hole / ref."],
                [.055,.075,.12,.145,.08,.05,.05,.085,.13,.21], data)
    data = []
    for item in view.items:
        rect, stack, clear = item["placement"], item["stack"], item["clear_depth"]
        delta = clear-sum(stack) if clear is not None and complete(stack) else None
        data.append([item["id"],item["label"], ", ".join(pretty(v) or "?" for v in rect),
                     " + ".join(pretty(v) or "?" for v in stack),pretty(clear) or "Pending",
                     pretty(delta) or "Pending",item["source"]])
    return ("Equipment register",["Tag","Equipment","X, Y, W, H","Depth stack","Clear depth","Balance","Source"],
            [.09,.17,.18,.14,.10,.09,.23],data)


def pdf_file(directory, job, views, kits, scenes_by_view, font_path=None, *, workshop=False):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    width, height = job.get("paper_mm", [420, 297])
    if width < 145 or height < 140:
        raise ValueError("This PDF sheet needs 145 x 140 mm for its title and two print bars. Choose larger paper or export DXF.")
    font = "Helvetica"
    chars = set()
    def gather(obj):
        if isinstance(obj, str):
            chars.update(obj)
        elif isinstance(obj, dict):
            for key, value in obj.items():
                gather(key)
                gather(value)
        elif isinstance(obj, list):
            for value in obj:
                gather(value)
    gather(job)
    bilingual = False
    fallback_key = "入線板定位圖：實線為已選孔徑，虛線為擬用孔徑，問號為待確認。按圖示比例核對兩向校尺。"
    fallback_heads = ["Slot 位","ID 編號","Service 用途","Route 線路","Use 狀態","X","Y","OD 外徑","Kit 配件","Bore / ref 孔徑依據"]
    if workshop:
        from workshop_fit import BILINGUAL_LABELS, render_fit
        from workshop_front import BILINGUAL_TEXT as front_labels, render_front
        from workshop_plate import BILINGUAL_TEXT as plate_labels, render_plate
        options = job.get("workshop", {})
        if not isinstance(options, dict):
            raise ValueError("workshop must be an object")
        language = options.get("language", "en")
        if language not in ("en", "en-zh-HK"):
            raise ValueError("workshop.language must be en or en-zh-HK")
        bilingual = language == "en-zh-HK"
        if bilingual:
            gather(front_labels + plate_labels + "".join(BILINGUAL_LABELS.values()) + fallback_key +
                   "".join(fallback_heads) + "入線明細")
    if font_path:
        font = "JobFont"
        face = TTFont(font, str(font_path))
        missing = [c for c in chars if ord(c) > 127 and not face.face.charToGlyph.get(ord(c))]
        if missing:
            raise ValueError(f"The selected font lacks job characters {''.join(sorted(missing)[:10])}. Choose a font covering the job text.")
        pdfmetrics.registerFont(face)
    else:
        try:
            "".join(chars).encode("cp1252")
        except UnicodeEncodeError as exc:
            raise ValueError("Use --font with a local embeddable TrueType font covering the job language.") from exc

    doc = canvas.Canvas(str(directory / "layout.pdf"), pagesize=(width*mm, height*mm))
    doc.setTitle(f"{job['project']} / {job['revision']} / Enclosure and gland layout")
    sheet_id = ""
    if workshop:
        sheets = {(v.box, v.name): f"W{i:02}" for i, v in enumerate(views, 1)}
        boxes = {box["id"]: box for box in job["boxes"]}
        render_front(doc, job, views, kits, font=font, sheets=sheets, bilingual=bilingual)
        compared = set()

    def label(x, y, content, pt=9, colour="#1C3442", right=False, align="left"):
        doc.setFillColor(HexColor(colour))
        doc.setFont(font, pt)
        content = clean(content)
        if right or align == "right":
            doc.drawRightString(x*mm, y*mm, content)
        elif align == "center":
            doc.drawCentredString(x*mm, y*mm, content)
        else:
            doc.drawString(x*mm, y*mm, content)

    def line(x1, y1, x2, y2, colour="#446270", weight=.24):
        doc.setStrokeColor(HexColor(colour))
        doc.setLineWidth(weight*mm)
        doc.line(x1*mm, y1*mm, x2*mm, y2*mm)

    def wrap(content, span, pt):
        # Character-aware wrapping also handles long identifiers and languages without spaces.
        content = clean(content)
        lines = []
        while content:
            if pdfmetrics.stringWidth(content, font, pt) <= span*mm:
                lines.append(content)
                break
            first, last = 1, len(content)
            while first < last:
                mid = (first+last+1)//2
                if pdfmetrics.stringWidth(content[:mid], font, pt) <= span*mm:
                    first = mid
                else:
                    last = mid-1
            split = content.rfind(" ", 0, first+1)
            end = split if split > first//2 else first
            lines.append(content[:end].rstrip())
            content = content[end:].lstrip()
        return lines or [""]

    def header(view, title, notes):
        heading = f"{job['project']}  /  {job['revision']}"
        y = height-10
        for part in wrap(heading, width-68, 9):
            label(12, y, part, 9, "#37646A")
            y -= 4
        sheet_label = f"{sheet_id}  /  " if sheet_id else ""
        label(width-12, height-10, f"COORDINATION  /  {sheet_label}{doc.getPageNumber():02}", 9, right=True)
        line(12, y+2, width-12, y+2, "#708A91")
        y -= 6
        for part in wrap(f"{view.box}   /   {title}", width-24, 16):
            label(12, y, part, 16)
            y -= 7
        for note in notes:
            for part in wrap(note, width-24, 9):
                label(12, y, part, 9)
                y -= 4.3
        return y-2

    def table(view, title, heads, proportions, data, on_sheet=None):
        if not data:
            return True
        table_width = width-(46 if on_sheet is not None else 24)
        cols = [x*table_width for x in proportions]
        wrapped = [[wrap(v,col-3,8) for v,col in zip(fields,cols)] for fields in data]
        if on_sheet is not None:
            needed = 17+sum(max(len(v) for v in cells)*4+3 for cells in wrapped)
            if on_sheet-needed < 32:
                return False
        title_note = "Millimetres unless stated otherwise.  " + view.status
        def start(at=None):
            if at is None:
                y = header(view, title, [title_note])
            else:
                label(12, at, title, 10, "#245B67")
                y = at-5
            doc.setFillColor(HexColor("#E3EDEE"))
            doc.rect(12*mm, (y-6)*mm, table_width*mm, 8*mm, stroke=0, fill=1)
            x = 12
            for head, col in zip(heads, cols):
                label(x+1, y-3, head, 8)
                x += col
            return y-8
        y = start(on_sheet)
        for cells in wrapped:
            remaining = max(len(v) for v in cells)
            offset = 0
            while offset < remaining:
                capacity = int((y-15)/4)
                if capacity < 1 or (offset == 0 and remaining > capacity and remaining*4 < height-75 and y < height-65):
                    doc.showPage()
                    y = start()
                    capacity = max(1, int((y-15)/4))
                count = min(capacity, remaining-offset)
                x = 12
                for col, parts in zip(cols, cells):
                    for i, part in enumerate(parts[offset:offset+count]):
                        label(x+1, y-3-i*4, part, 8)
                    x += col
                y -= count*4+3
                offset += count
            line(12, y+1, 12+table_width, y+1, "#D0DCDD", .16)
        if on_sheet is None:
            doc.showPage()
        return True

    for view, scenes in zip(views, scenes_by_view):
        reg = register_data(view, kits)
        if bilingual and view.kind == "plate":
            reg = (reg[0] + " / 入線明細", fallback_heads, reg[2], reg[3])
        printed_register = False
        compact_plate = False
        if workshop:
            sheet_id = sheets[view.box, view.name]
            doc.bookmarkPage(sheet_id)
            doc.addOutlineEntry(f"{sheet_id}  {view.box} / {view.name}", sheet_id, 0)
        for index, scene in enumerate(scenes):
            if workshop and view.kind == "plate" and render_plate(
                    doc, job, view, scene, font=font, sheet=sheet_id, bilingual=bilingual):
                printed_register = True
                compact_plate = True
                continue
            face = view_direction(scene)
            notes = [scene.info, face, "Drawing status: "+view.status+"   /   units mm"]
            if bilingual and view.kind == "plate":
                notes.append(fallback_key)
            top = header(view, scene.title, notes)
            x0, y0, x1, y1 = scene.bounds
            bottom, left = 32, 20
            aw, ah = width-44, top-bottom-9
            if ah <= 0:
                raise ValueError("Choose larger paper for this job's title and orientation text.")
            denom = max(1, math.ceil(max((x1-x0)/aw, (y1-y0)/ah)-1e-8))
            if view.size or scene.title == "Depth section":
                scale = 1/denom
                ox = left+(aw-(x1-x0)*scale)/2-x0*scale
                oy = top-5-y1*scale
                for layer, (x,y,w,h) in scene.rects:
                    doc.setStrokeColor(HexColor(COLOURS[layer]))
                    doc.setLineWidth((.32 if layer in ("OUTLINE","EQUIPMENT") else .18)*mm)
                    if layer in ("CLEARANCE","KEEPOUT"):
                        doc.setDash(2, 2)
                    doc.rect((ox+x*scale)*mm, (oy+y*scale)*mm, w*scale*mm, h*scale*mm)
                    doc.setDash()
                for layer, (x,y,u,v) in scene.lines:
                    line(ox+x*scale, oy+y*scale, ox+u*scale, oy+v*scale, COLOURS[layer])
                for layer, x, y, radius, eid, slot in scene.holes:
                    doc.setStrokeColor(HexColor(COLOURS[layer]))
                    doc.setLineWidth(.3*mm)
                    doc.setDash([3,2] if layer == "HOLE_PROPOSED" else [])
                    doc.circle((ox+x*scale)*mm, (oy+y*scale)*mm, radius*scale*mm, stroke=1, fill=0)
                doc.setDash()
                for layer, x, y, content, txt_h, align in scene.texts:
                    text_y = oy+min(y*scale,-5) if layer == "ORIGIN_NOTE" else oy+y*scale
                    label(ox+x*scale, text_y, content, max(6.5, txt_h*scale*mm), COLOURS[layer], align=align)
                if index == len(scenes)-1:
                    printed_register = table(view, *reg, on_sheet=oy+y0*scale-9)
                scale_note = f"Scale 1:{denom}   |   paper {width:g} x {height:g} mm"
                if view.kind == "plate":
                    scale_note += "   |   Solid circle = selected. Dashed = proposed. ? = pending."
                    if denom != 1:
                        scale_note += "   |   REDUCED: use a larger sheet for direct set-out"
            else:
                label(18, bottom+20, "Outline pending. See the register for available items.", 12)
                scale_note = "Schematic / no physical scale"
            for i, part in enumerate(wrap(scale_note, width-30, 9)):
                label(12, 24-i*4, part, 9, "#355D64")
            if view.kind in ("plate", "master") and view.size:
                line(14, 10, 114, 10)
                line(14, 8, 14, 12)
                line(114, 8, 114, 12)
                label(50, 12, "100 mm on paper", 8)
                line(width-12, 27, width-12, 77)
                line(width-14, 27, width-10, 27)
                line(width-14, 77, width-10, 77)
                doc.saveState()
                doc.translate((width-9)*mm, 34*mm)
                doc.rotate(90)
                label(0, 0, "50 mm on paper", 8)
                doc.restoreState()
            doc.showPage()
        if not printed_register:
            table(view, *reg)
        if workshop and view.kind == "plate" and not compact_plate and view.plate_notes:
            note_title = "Plate notes / 底板備註" if bilingual else "Plate notes"
            table(view, note_title, [note_title], [1], [[note] for note in view.plate_notes])
        grouped = defaultdict(list)
        for c in view.checks:
            grouped[(c["status"],c["detail"])].append(c["item"])
        table(view,f"{view.name} | Items to resolve",["Status","Item / entry","Check"],
              [.12,.30,.58],[[status,", ".join(items),detail] for (status,detail),items in grouped.items()])
        if workshop and view.kind != "master" and view.box not in compared:
            compared.add(view.box)
            box = boxes[view.box]
            if box.get("fit_trials"):
                key = sheet_id + "-FIT"
                doc.bookmarkPage(key)
                doc.addOutlineEntry(f"{key}  {view.box} / Fit comparison", key, 0)
                render_fit(doc, job, box, view if view.kind == "panel" else None,
                           font=font, sheet=(width, height), bilingual=bilingual)
    doc.save()


def clean(value):
    return " ".join(str(value if value is not None else "").split())
