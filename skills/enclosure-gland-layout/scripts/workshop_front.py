"""Render the linked index, fit notes and first-off sheets of a workshop pack."""

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth

from layout_model import bore_label, complete, pretty


INDEX = "WORKSHOP-INDEX"
FIT = "WORKSHOP-FIT"
FIRST_OFF = "WORKSHOP-FIRST-OFF"
FIRST_OFF_STEPS = (
    "1. Identify the box, plate, working face, reference edge and datum. Mark the face and edge before lifting the plate. Verify both print bars at 100% and check the scheduled centres against the drawing.",
    "2. Bench-fit the actual cable jackets, glands, washers, locknuts, seals and tools. Check folds, fixings, plate grip, bends, terminal access, segregation and the shut door. Record the selected parts and approved bores.",
    "3. After first-off acceptance, remove the plate and cut scheduled openings by approved diameter. Deburr, protect cut edges, remove swarf and tighten to the fitting specification. Fit rated closures to unused drilled openings and record the specified ingress check.",
)
TRANSLATIONS = {
    "Workshop index": "工場圖冊索引",
    "Enclosure fit and wiring": "箱體裝配及接線",
    "Fittings and first-off checks": "接頭及首件檢查",
    "Workshop": "工場圖冊",
    "continued": "續頁",
    "Box": "箱體",
    "Boxes": "箱體",
    "Drawing sheets": "圖紙",
    "Service mix": "用途及數量",
    "Positions": "孔位數",
    "Total": "合計",
    "Reserved openings": "預留孔位",
    "Leave metal intact": "保留原板",
    "Master patterns": "通用孔位圖",
    "Use the linked box and plate sheet to identify the actual positions.": "請開啟相應箱體及底板圖紙，核對實際孔位。",
    "External H × W × D (mm)": "外部高 × 闊 × 深（毫米）",
    "Parts": "元件數",
    "Tightest documented depth (mm)": "最小已記錄深度餘量（毫米）",
    "Depth checks pending": "待核對深度項目",
    "Depth balance = closed-door clearance minus mount, body and connector/bend stack at the named item.": "深度餘量＝指定元件位置的關門淨深減去支架、本體及接頭／彎曲所需深度。",
    "No backplate fit view supplied.": "未提供安裝背板裝配圖。",
    "Workshop notes": "工場備註",
    "Wiring and termination": "接線及端接",
    "Record reference": "記錄參照",
    "Fitting basis (mm)": "接頭選型資料（毫米）",
    "Fitting / thread": "接頭／螺紋",
    "Cable OD clamp": "電纜外徑範圍",
    "Plate grip": "適用板厚",
    "If the hardware OD is unknown, any gap derived from the upper bore alone is an upper bound on hardware clearance. Confirm the actual body and nut.": "配件外徑未知時，僅按開孔上限計得的淨距為實物淨距上限。須核對本體及鎖母。",
    "Bore and tolerance": "開孔直徑及公差",
    "Hardware / tool OD": "配件／工具外徑",
    "Closure / source": "密封件／資料來源",
    "Source": "資料來源",
    "Closure": "密封件",
    "Pending": "待確認",
    "Check the exact part, grip, sealing range and approved mounting bore before cutting.": "開孔前核對接頭型號、可夾板厚度、密封範圍及獲批孔徑。",
    "No fitting selected for scheduled positions.": "已排定的孔位尚未選定接頭。",
    "Set out and verify the first plate": "定位及核對首塊底板",
    FIRST_OFF_STEPS[0]: "1. 核對箱體、底板、工作面、基準邊及原點。拆板前標記工作面及基準邊。按原尺寸列印，量度兩向比例尺，並按圖核對孔中心。",
    FIRST_OFF_STEPS[1]: "2. 試裝實際電纜外護套、格蘭頭、墊圈、鎖母、密封件及工具。核對摺邊、固定件、可夾板厚、彎曲空間、端子操作空間、線路分隔及關門空間。記錄選定零件及獲批孔徑。",
    FIRST_OFF_STEPS[2]: "3. 首件驗收後，拆下底板，按獲批孔徑加工指定孔位。去除毛刺，保護切口，清理切屑，並按接頭規格鎖緊。為未用開孔裝上符合防護等級的密封件，記錄規定的防護檢查。",
    "Job first-off notes": "項目首件備註",
    "Minimum clearances by pattern (mm)": "各孔位圖的最小間距（毫米）",
    "Plate pattern": "底板孔位圖",
    "Centre pitch": "中心距",
    "Static gap": "配件淨距",
    "Plate-edge gap": "至板邊淨距",
    "AC-to-signal pitch": "交流電至訊號線中心距",
    "Calculation basis": "計算基準",
    "Each minimum uses scheduled openings on the same physical plate. Static and edge gaps use the greater of the supplied hardware OD and the available upper bore limit. AC-to-signal spacing uses the supplied service classes.": "每項最小值均以同一實體底板上的指定開孔計算。配件淨距及至板邊淨距採用配件外徑與已知孔徑上限中較大者。交流電至訊號線中心距按提供的用途分類計算。",
    "A dash means no result can be calculated from the supplied entries. The minima describe the layout. Check the specified allowances and actual fittings at first-off.": "橫線表示所提供的資料未能算出結果。最小值反映圖上佈置。首件試裝時須核對指定淨距及實際接頭。",
    "Unknown geometry and envelopes": "未確定的尺寸及操作空間",
    "No AC/signal service classes supplied.": "未提供交流電／訊號線用途分類。",
    "Unclassified services": "未分類用途",
    "Item": "項目",
    "Affected positions": "涉及孔位數",
    "Missing centre": "欠缺孔中心位置",
    "Missing plate dimensions": "欠缺底板尺寸",
    "Missing hardware OD": "欠缺配件外徑",
    "Missing tool OD": "欠缺工具外徑",
    "Unselected fitting": "未選定接頭",
    "No scheduled plate openings.": "未有指定底板開孔。",
}
BILINGUAL_TEXT = "".join(TRANSLATIONS.values())


@dataclass(frozen=True)
class SheetLink:
    text: str
    destination: str


class FrontPages:
    def __init__(self, doc, job, font, bilingual):
        self.doc = doc
        self.job = job
        self.font = font
        self.bilingual = bilingual
        self.width, self.height = (value * mm for value in job.get("paper_mm", [420, 297]))
        self.margin = 10 * mm
        self.span = self.width - 2 * self.margin
        self.low = 11 * mm
        self.leading = 13
        self.page = 0

    def t(self, text):
        return f"{text} / {TRANSLATIONS[text]}" if self.bilingual else text

    def write(self, x, y, text, size=9, colour="#1C3442", dest=None, right=False):
        self.doc.setFont(self.font, size)
        self.doc.setFillColor(HexColor(colour))
        if right:
            self.doc.drawRightString(x, y, text)
        else:
            self.doc.drawString(x, y, text)
        if dest and text:
            self.doc.linkRect("", dest, (x, y-2, x+stringWidth(text, self.font, size), y+size), thickness=0)

    def wrap(self, text, width, size=9):
        result = []
        for line in str(text if text is not None else "").split("\n"):
            start = 0
            while start < len(line):
                low, high = start+1, min(start+16, len(line))
                while high < len(line) and stringWidth(line[start:high], self.font, size) <= width:
                    low, high = high, min(start+2*(high-start), len(line))
                while low < high:
                    middle = (low+high+1)//2
                    if stringWidth(line[start:middle], self.font, size) <= width:
                        low = middle
                    else:
                        high = middle-1
                space = line.rfind(" ", start, low+1) if low < len(line) else -1
                end = space if space > start+(low-start)//2 else low
                result.append(line[start:end].rstrip())
                start = end
                while start < len(line) and line[start].isspace():
                    start += 1
            if not line:
                result.append("")
        return result

    def begin(self, title, key):
        if self.page:
            self.doc.showPage()
        self.title, self.key = title, key
        self.new_page(continued=False)

    def new_page(self, continued=True):
        if continued:
            self.doc.showPage()
        self.page += 1
        d, left = self.doc, self.margin
        right = self.width-left
        y = self.height-13*mm
        for part in self.wrap(f"{self.job['project']}  /  {self.job['revision']}", self.span-54*mm):
            self.write(left, y, part, colour="#37646A")
            y -= 12
        self.write(right, self.height-13*mm, f"{self.t('Workshop')}  {self.page:02d}", colour="#37646A", right=True)
        d.setStrokeColor(HexColor("#708A91"))
        d.setLineWidth(.75)
        d.line(left, y+3, right, y+3)
        y -= 17
        title = self.t(self.title)
        if continued:
            title += f" · {self.t('continued')}"
        else:
            d.bookmarkPage(self.key)
            d.addOutlineEntry(title, self.key)
        for part in self.wrap(title, self.span, 16):
            self.write(left, y, part, size=16)
            y -= 21
        if self.key != INDEX:
            self.write(left, 16, self.t("Workshop index"), colour="#245B67", dest=INDEX)
        self.y = y-4
        if self.y-self.low < 8*self.leading:
            raise ValueError("Choose larger workshop paper for this job's title and front matter.")

    def lines(self, text):
        dest = text.destination if isinstance(text, SheetLink) else None
        for part in self.wrap(text.text if dest else text, self.span):
            if self.y-2 < self.low:
                self.new_page()
            self.write(self.margin, self.y, part, colour="#245B67" if dest else "#1C3442", dest=dest)
            self.y -= self.leading
        self.y -= 6

    def subhead(self, title):
        parts = self.wrap(self.t(title), self.span, 11)
        if self.y-self.low < len(parts)*15+2*self.leading:
            self.new_page()
        for part in parts:
            self.write(self.margin, self.y, part, size=11, colour="#245B67")
            self.y -= 15

    def table(self, title, headings, fractions, records):
        widths = [self.span*fraction for fraction in fractions]
        positions = [self.margin+sum(widths[:i]) for i in range(len(widths))]

        def cell_lines(value, width, size):
            if isinstance(value, list):
                return [(line, ref.destination) for ref in value for line in self.wrap(ref.text, width-9, size)]
            return [(line, None) for line in self.wrap(value, width-9, size)]

        headers = [cell_lines(self.t(h), w, 9) for h, w in zip(headings, widths)]
        title_lines = self.wrap(self.t(title), self.span, 11) if title else []
        band_height = max(map(len, headers))*self.leading+9

        def start():
            for part in title_lines:
                self.write(self.margin, self.y, part, size=11, colour="#245B67")
                self.y -= 15
            top = self.y+2
            self.doc.setFillColor(HexColor("#E3EDEE"))
            self.doc.rect(self.margin, top-band_height, self.span, band_height, stroke=0, fill=1)
            for x, cell in zip(positions, headers):
                for index, (part, _) in enumerate(cell):
                    self.write(x+4, top-13-index*self.leading, part)
            self.y = top-band_height-13

        def capacity():
            return max(0, int((self.y-self.low-5)//self.leading)+1)

        min_space = len(title_lines)*15+band_height+self.leading+15
        if self.y-self.low < min_space:
            self.new_page()
        start()
        full_capacity = capacity()
        for row_number, row in enumerate(records):
            cells = [cell_lines(value, w, 9) for value, w in zip(row, widths)]
            remaining = max(map(len, cells))
            if row_number and remaining > capacity():
                self.new_page()
                start()
                full_capacity = capacity()
            if full_capacity < 1:
                raise ValueError("Choose larger workshop paper for the table headings.")
            offset = 0
            while offset < remaining:
                if capacity() < 1:
                    self.new_page()
                    start()
                count = min(remaining-offset, capacity())
                for x, cell in zip(positions, cells):
                    for index, (part, dest) in enumerate(cell[offset:offset+count]):
                        self.write(x+4, self.y-index*self.leading, part, colour="#245B67" if dest else "#1C3442", dest=dest)
                offset += count
                self.y -= count*self.leading+5
            self.doc.setStrokeColor(HexColor("#D0DCDD"))
            self.doc.setLineWidth(.5)
            self.doc.line(self.margin, self.y+8, self.width-self.margin, self.y+8)
        self.y -= 9


def note_list(parent, key, label):
    value = parent.get(key, [])
    if not isinstance(value, list) or any(not isinstance(note, str) for note in value):
        raise ValueError(f"{label}.{key}: expected a list of notes")
    return value


def view_link(view, sheets):
    sheet = sheets[(view.box, view.name)]
    return SheetLink(f"{sheet}  {view.name}", sheet)


def add_minimum(minima, key, value, view, *entries):
    previous = minima.get(key)
    if previous is None or value < previous[0]:
        minima[key] = (value, view, entries)


def check_openings(plates, kits, classes):
    """Compute per-pattern minima across comparable openings on each physical plate."""
    minima = defaultdict(dict)
    unknowns = Counter()
    for view in plates:
        located = []
        metrics = minima[view.pattern]
        for item in view.items:
            if item["use"] == "undrilled":
                continue
            kit_id = item["kit"]
            kit = kits.get(kit_id, {})
            dimensions = (
                ("Missing centre", item["xy"]),
                ("Missing plate dimensions", view.size),
                ("Missing hardware OD", kit.get("hardware")),
                ("Missing tool OD", kit.get("tool")),
            )
            for label, value in dimensions:
                if value is None:
                    unknowns[label, kit_id if label in {"Missing hardware OD", "Missing tool OD"} else None] += 1
            if item["xy"] is None:
                continue
            radius = item["hardware"]/2 if item["hardware"] is not None else None
            located.append((item, radius))
            if radius is not None and view.size:
                x, y = item["xy"]
                edge = min(x, y, view.size[0]-x, view.size[1]-y)-radius
                add_minimum(metrics, "Plate-edge gap", edge, view, item["id"])
        for (a, ra), (b, rb) in combinations(located, 2):
            distance = math.dist(a["xy"], b["xy"])
            add_minimum(metrics, "Centre pitch", distance, view, a["id"], b["id"])
            if ra is not None and rb is not None:
                add_minimum(metrics, "Static gap", distance-ra-rb, view, a["id"], b["id"])
            if {classes.get(a["service"]), classes.get(b["service"])} == {"ac", "signal"}:
                add_minimum(metrics, "AC-to-signal pitch", distance, view, a["id"], b["id"])
    return minima, unknowns


def clearance_cells(metrics, headings, sheets):
    cells = []
    for key in headings:
        if key not in metrics:
            cells.append("–")
            continue
        value, view, entries = metrics[key]
        sheet = sheets[(view.box, view.name)]
        cells.append([SheetLink(f"{value:.2f} mm\n{sheet} · {' / '.join(entries)}", sheet)])
    return cells


def fit_rows(views, sheets, pending):
    rows = []
    for view in views:
        if view.kind != "panel":
            continue
        limits = []
        for item in view.items:
            clear, stack = item["clear_depth"], item["stack"]
            if clear is not None and complete(stack):
                limits.append((clear-sum(stack), clear, stack, item["id"]))
        depth = pending
        if limits:
            balance, clear, stack, item = min(limits)
            terms = " + ".join(f"{part:g}" for part in stack)
            depth = f"{item}: {clear:g} − ({terms}) = {balance:+g}"
        rows.append([view.box, [view_link(view, sheets)],
                     " × ".join(map(pretty, view.shell_hwd)) if view.shell_hwd else pending,
                     len(view.items), depth, len(view.items)-len(limits)])
    return rows


def render_front(doc, job, views, kits, *, font, sheets, bilingual):
    """Render front matter before the caller bookmarks each physical drawing with its sheet ID."""
    options = job.get("workshop", {})
    if not isinstance(options, dict):
        raise ValueError("workshop: expected an object")
    classes = options.get("service_classes", {})
    if not isinstance(classes, dict) or any(value not in ("ac", "signal") for value in classes.values()):
        raise ValueError('workshop.service_classes: map exact service names to "ac" or "signal"')
    first_off = note_list(options, "first_off", "workshop")
    front = FrontPages(doc, job, font, bilingual)
    grouped = defaultdict(list)
    masters, plates = [], []
    for view in views:
        if view.kind == "master":
            masters.append(view)
        else:
            grouped[view.box].append(view)
        if view.kind == "plate":
            plates.append(view)

    front.begin("Workshop index", INDEX)
    index, all_services, all_uses = [], Counter(), Counter()
    for box in job["boxes"]:
        box_id = box["id"]
        box_views = grouped[box_id]
        items = [item for view in box_views if view.kind == "plate" for item in view.items]
        uses = Counter(item["use"] for item in items)
        services = Counter(item["service"] for item in items if item["use"] != "undrilled")
        index.append([box_id, [view_link(view, sheets) for view in box_views],
                      " · ".join(f"{name} {n}" for name, n in services.items()), sum(services.values())])
        all_services.update(services)
        all_uses.update(uses)
    total = sum(all_services.values())
    index.append([front.t("Total"), "", " · ".join(f"{name} {n}" for name, n in all_services.items()), total])
    front.lines(f"{len(index)-1} {front.t('Box' if len(index) == 2 else 'Boxes')}  ·  {total} {front.t('Positions')}  ·  "
                f"{all_uses['reserved']} {front.t('Reserved openings')}  ·  {all_uses['undrilled']} {front.t('Leave metal intact')}")
    front.lines(SheetLink(front.t("Enclosure fit and wiring"), FIT))
    front.lines(SheetLink(front.t("Fittings and first-off checks"), FIRST_OFF))
    front.lines(front.t("Use the linked box and plate sheet to identify the actual positions."))
    front.table(None, ["Box", "Drawing sheets", "Service mix", "Positions"], [.19, .32, .36, .13], index)
    if masters:
        front.table("Master patterns", ["Drawing sheets"], [1], [[[view_link(view, sheets)]] for view in masters])

    front.begin("Enclosure fit and wiring", FIT)
    pending = front.t("Pending")
    fit = fit_rows(views, sheets, pending)
    if fit:
        front.lines(front.t("Depth balance = closed-door clearance minus mount, body and connector/bend stack at the named item."))
        front.table(None, ["Box", "Drawing sheets", "External H × W × D (mm)", "Parts",
                           "Tightest documented depth (mm)", "Depth checks pending"],
                    [.16, .18, .16, .08, .28, .14], fit)
    else:
        front.lines(front.t("No backplate fit view supplied."))
    for key, title in [("workshop_notes", "Workshop notes"), ("wiring", "Wiring and termination")]:
        records = []
        for box in job["boxes"]:
            box_id = box["id"]
            notes = note_list(box, key, box_id)
            if notes:
                reference = box.get("record_ref", "")
                if not isinstance(reference, str):
                    raise ValueError(f"{box_id}.record_ref: expected a text reference")
                records.append([box_id, reference or [view_link(view, sheets) for view in grouped[box_id]],
                                "\n".join(notes)])
        if records:
            front.table(title, ["Box", "Record reference", title], [.17, .23, .60], records)

    front.begin("Fittings and first-off checks", FIRST_OFF)
    front.lines(front.t("Check the exact part, grip, sealing range and approved mounting bore before cutting."))
    uses_by_kit = defaultdict(set)
    for view in plates:
        for item in view.items:
            if item["use"] != "undrilled" and item["kit"]:
                uses_by_kit[item["kit"]].add(item["use"])
    fittings = []
    for key, uses in uses_by_kit.items():
        kit = kits[key]
        clamp = "–".join(map(pretty, kit["clamp"])) if kit["clamp"] else pending
        fitting_source = f"{front.t('Source')}  {kit['source'] or pending}"
        if kit["seal"] or "reserved" in uses:
            fitting_source = f"{front.t('Closure')}  {kit['seal'] or pending}\n{fitting_source}"
        grip = "–".join(map(pretty, kit["plate"])) if kit["plate"] else pending
        fittings.append([f"{key}\n{kit['thread'] or pending}", clamp, grip, bore_label(kit["bore"]) or pending,
                         f"{pretty(kit['hardware']) or pending} / {pretty(kit['tool']) or pending}", fitting_source])
    if fittings:
        front.table("Fitting basis (mm)", ["Fitting / thread", "Cable OD clamp", "Plate grip", "Bore and tolerance",
                                          "Hardware / tool OD", "Closure / source"],
                    [.16, .12, .10, .16, .16, .30], fittings)
    else:
        front.lines(front.t("No fitting selected for scheduled positions."))

    front.subhead("Set out and verify the first plate")
    for step in FIRST_OFF_STEPS:
        front.lines(front.t(step))
    if first_off:
        front.subhead("Job first-off notes")
        for note in first_off:
            front.lines(note)

    minima, unknowns = check_openings(plates, kits, classes)
    headings = ["Centre pitch", "Static gap", "Plate-edge gap", "AC-to-signal pitch"]
    if total:
        front.table("Minimum clearances by pattern (mm)", ["Plate pattern", *headings],
                    [.20, .20, .20, .20, .20],
                    [[pattern, *clearance_cells(metrics, headings, sheets)] for pattern, metrics in minima.items()])
        front.subhead("Calculation basis")
        front.lines(front.t("Each minimum uses scheduled openings on the same physical plate. Static and edge gaps use the greater of the supplied hardware OD and the available upper bore limit. AC-to-signal spacing uses the supplied service classes."))
        front.lines(front.t("A dash means no result can be calculated from the supplied entries. The minima describe the layout. Check the specified allowances and actual fittings at first-off."))
        if not classes:
            front.lines(front.t("No AC/signal service classes supplied."))
        else:
            missing = [name for name in all_services if name not in classes]
            if missing:
                front.lines(f"{front.t('Unclassified services')}  ·  {', '.join(missing)}")
    else:
        front.lines(front.t("No scheduled plate openings."))
    if unknowns:
        if any(label == "Missing hardware OD" for label, _ in unknowns):
            front.lines(front.t("If the hardware OD is unknown, any gap derived from the upper bore alone is an upper bound on hardware clearance. Confirm the actual body and nut."))
        front.table("Unknown geometry and envelopes", ["Item", "Affected positions"], [.75, .25], [
            [f"{front.t(label)}  ·  {kit or front.t('Unselected fitting')}"
             if label in {"Missing hardware OD", "Missing tool OD"} else front.t(label), count]
            for (label, kit), count in unknowns.items()
        ])
    doc.showPage()
