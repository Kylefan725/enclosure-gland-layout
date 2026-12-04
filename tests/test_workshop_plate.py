import json
import re
import sys
import unittest
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "enclosure-gland-layout"
sys.path.insert(0, str(SKILL / "scripts"))
from layout_drawing import make_scenes
from layout_model import analyse
from workshop_plate import render_plate


@unittest.skipUnless(find_spec("reportlab"), "ReportLab is needed for PDF rendering")
class WorkshopPlateTest(unittest.TestCase):
    def setUp(self):
        self.job = json.loads((SKILL / "assets/example-layout.json").read_text(encoding="utf-8"))

    def render(self, box):
        from reportlab.lib.units import mm
        from reportlab.pdfgen.canvas import Canvas

        _, views = analyse(self.job)
        view = next(v for v in views if v.box == box and v.kind == "plate")
        doc = Canvas(BytesIO(), pagesize=[value*mm for value in self.job["paper_mm"]])
        pages = []
        doc.setPageCallBack(lambda page: pages.append(doc.getCurrentPageContent()))
        before = doc.getCurrentPageContent()
        result = render_plate(doc, self.job, view, make_scenes(view)[0], font="Helvetica", sheet=8, bilingual=False)
        if not result:
            self.assertEqual(doc.getCurrentPageContent(), before)
            self.assertEqual(doc.getPageNumber(), 1)
        return result, pages

    def dense_plate(self):
        del self.job["boxes"][1:]
        pattern = self.job["patterns"]["BOTTOM-A"]
        pattern.update(size_mm=[280, 100], keepouts=[], slots={})
        entries = self.job["boxes"][0]["plates"][0]["entries"]
        entries.clear()
        for i in range(16):
            slot = f"S{i+1:02}"
            pattern["slots"][slot] = [22 + 36*(i%8), 25 + 50*(i//8)]
            entries.append(dict(id=f"BOX-ENTRY-{i+1:02}", slot=slot, use="cabled", service="Signal",
                                route=f"TAG-{i+1:02}", source="Example cable list"))
        return entries

    def test_dense_plate_and_complete_register_on_one_full_size_page(self):
        from reportlab.lib.units import mm

        self.dense_plate()[-1].update(use="reserved", service="LAN")
        result, pages = self.render("North/FB-01")
        self.assertTrue(result)
        self.assertEqual(len(pages), 1)
        [page] = pages
        self.assertIn("(Sheet 08)", page)
        self.assertIn("(Slot)", page)
        self.assertEqual(page.count("(Entry ID)"), 2)
        self.assertIn("16 openings scheduled", page)
        self.assertIn("(S16 Fit a compatible rated seal when idle.)", page)
        for i in range(1, 17):
            self.assertIn(f"(BOX-ENTRY-{i:02})", page)
            self.assertIn(f"(TAG-{i:02})", page)

        rects = re.findall(r"^n \S+ \S+ (\S+) (\S+) re S$", page, flags=re.M)
        self.assertIn((280.0, 100.0), [(round(float(w)/mm, 3), round(float(h)/mm, 3)) for w, h in rects])
        lines = re.findall(r"^n (\S+) (\S+) m (\S+) (\S+) l S$", page, flags=re.M)
        spans = [(round(abs(float(u)-float(x))/mm, 3), round(abs(float(v)-float(y))/mm, 3))
                 for x, y, u, v in lines]
        self.assertIn((100.0, 0.0), spans)
        self.assertIn((0.0, 50.0), spans)

    def test_cut_details_and_future_metal_remain_on_workshop_sheet(self):
        result, pages = self.render("North/FB-01")
        self.assertTrue(result)
        [page] = pages
        for value in ("KEEP SOLID", "Leave intact", "16.1 -0.1/+0.1", "Example detail C1", "Fitting notes"):
            self.assertIn(value, page)

        result, pages = self.render("South/FB-01")
        self.assertTrue(result)
        [page] = pages
        self.assertIn("(Proposed)", page)
        self.assertIn("[3 2] 0 d", page)

    def test_oversize_drawing_and_register_leave_canvas_available_for_fallback(self):
        entries = self.dense_plate()
        self.job["paper_mm"] = [297, 210]
        self.assertEqual(self.render("North/FB-01"), (False, []))

        self.job["paper_mm"] = [420, 297]
        entries[0]["route"] = "Long documented route segment " * 220
        self.assertEqual(self.render("North/FB-01"), (False, []))


if __name__ == "__main__":
    unittest.main()
