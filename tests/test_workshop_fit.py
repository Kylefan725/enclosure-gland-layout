import copy
import importlib.util
import io
import re
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "enclosure-gland-layout"
sys.path.insert(0, str(SKILL / "scripts"))

from layout_model import panel_view
from workshop_fit import render_fit


def part(tag, x, depth):
    return dict(id=tag, label=tag, rect_mm=[x, 50, 70, 100], clear_lbrt_mm=[2, 2, 2, 2],
                stack_mm=[5, depth, 10], source="Test equipment sheet")


def panel(depth, parts):
    return dict(size_mm=[340, 280], offset_mm=[15, 15], clear_depth_mm=depth, keepouts=[], parts=parts)


@unittest.skipUnless(importlib.util.find_spec("reportlab"), "PDF export requires ReportLab")
class WorkshopFitTest(unittest.TestCase):
    def render(self, box, sheet=(420, 297)):
        from reportlab.lib.units import mm
        from reportlab.pdfgen.canvas import Canvas

        output = io.BytesIO()
        doc = Canvas(output, pagesize=tuple(v*mm for v in sheet), pageCompression=0)
        design = box.get("panel")
        base = panel_view(box, design, box["shell_hwd_mm"]) if design is not None else None
        initial_box = copy.deepcopy(box)
        initial_base = copy.deepcopy(base)
        render_fit(doc, {"project": "Test", "revision": "A"}, box, base,
                   font="Helvetica", sheet=sheet, bilingual=False)
        doc.save()
        self.assertEqual(box, initial_box)
        self.assertEqual(base, initial_base)
        return "\n".join(line.decode("latin1") for line in re.findall(rb"Tm \((.*)\) Tj", output.getvalue()))

    def test_missing_and_partial_equipment_leave_the_trial_pending(self):
        base = panel(120, [part("A1", 25, 110), part("A2", 145, 50), part("A3", 250, 60)])
        partial = dict(part("A3", 250, 60), rect_mm=[None, None, 70, 100])
        trial = panel(155, [part("A1", 25, 110), partial])
        pdf = self.render(dict(id="BOX", shell_hwd_mm=[320, 380, 160], panel=base,
                               fit_trials=[dict(name="Larger", shell_hwd_mm=[360, 410, 200],
                                                panel=trial, source="Trial sheet")]))
        for text in ("Workshop shell comparison", "Larger / Trial sheet", "CONFLICT",
                     "Limiting depth balance -5 mm", "Known depth balance +30 mm",
                     "PENDING", "Unplaced A2", "70 x 100 mm, location pending",
                     "Mounted footprint or location is missing."):
            self.assertIn(text, pdf)
        self.assertNotIn("GEOMETRY SCREENED", pdf)

    def test_extra_and_contradictory_unplaced_tags_are_conflicts(self):
        base = panel(120, [part("A1", 25, 70)])
        trial = panel(155, [part("A1", 25, 70), part("SPARE", 145, 55)])
        pdf = self.render(dict(id="BOX", shell_hwd_mm=[320, 380, 160], panel=base,
                               fit_trials=[dict(name="Wrong inventory", shell_hwd_mm=[360, 410, 200],
                                                panel=trial, unplaced=["A1"])]))
        self.assertIn("Unplaced A1", pdf)
        self.assertIn("CONFLICT", pdf)
        self.assertIn("Equipment ID is outside the as-drawn inventory.", pdf)
        self.assertIn("Equipment is listed as unplaced and has a located footprint.", pdf)

    def test_unknown_as_drawn_inventory_cannot_qualify_trial(self):
        trial = panel(155, [part("A1", 25, 70)])
        pdf = self.render(dict(id="BOX", shell_hwd_mm=[320, 380, 160],
                               fit_trials=[dict(name="Unverified inventory",
                                                shell_hwd_mm=[360, 410, 200], panel=trial)]))
        self.assertNotIn("GEOMETRY SCREENED", pdf)
        self.assertIn("As-drawn equipment inventory is needed to reconcile this trial.", pdf)
        self.assertNotIn("Equipment ID is outside the as-drawn inventory.", pdf)

    def test_partial_depth_can_establish_a_conflict_without_an_exact_balance(self):
        base = panel(120, [part("A1", 25, 70)])
        trial = panel(155, [dict(part("A1", 25, 70), clear_depth_mm=12, stack_mm=[5, None, 10])])
        pdf = self.render(dict(id="BOX", shell_hwd_mm=[320, 380, 160], panel=base,
                               fit_trials=[dict(name="Door obstruction", shell_hwd_mm=[360, 410, 200],
                                                panel=trial)]))
        self.assertIn("Known depth balance <= -3 mm", pdf)
        self.assertIn("Needs at least 15 mm from the mounting face. Clear depth is 12 mm.", pdf)

    def test_multiple_complete_trials_and_long_notes(self):
        base = panel(120, [part("A1", 25, 70)])
        trial = panel(155, [part("A1", 25, 70)])
        pdf = self.render(dict(id="BOX", shell_hwd_mm=[320, 380, 160], panel=base, fit_trials=[
            dict(name="First shell", shell_hwd_mm=[360, 410, 200], panel=trial,
                 fit_note="Beginning " + "A deliberately long reference. "*80 + "End-of-reference"),
            dict(name="Second shell", shell_hwd_mm=[410, 510, 220], panel=trial),
        ]), sheet=(145, 140))
        for text in ("First shell", "Second shell", "Beginning", "End-of-reference", "continued",
                     "GEOMETRY SCREENED"):
            self.assertIn(text, pdf)
        self.assertIn("+70 mm", pdf)
        self.assertNotIn("CONFLICT", pdf)


if __name__ == "__main__":
    unittest.main()
