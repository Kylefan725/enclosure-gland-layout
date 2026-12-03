import json
import sys
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "enclosure-gland-layout"
sys.path.insert(0, str(SKILL / "scripts"))
from build_layout import entry_records
from layout_drawing import make_scenes
from layout_model import analyse


class HoleSizingTest(unittest.TestCase):
    def setUp(self):
        self.job = json.loads((SKILL / "assets/example-layout.json").read_text(encoding="utf-8"))
        self.south = self.job["boxes"][-1]["plates"][0]["entries"][0]

    def plate(self, box):
        kits, views = analyse(self.job)
        plate = next(v for v in views if v.box == box and v.kind == "plate")
        return plate, {row["entry"]: row for row in entry_records([plate], kits)}

    def test_selected_holes_sealed_reserve_and_future_metal(self):
        plate, rows = self.plate("North/FB-01")
        circles = {eid: (layer, radius) for layer, x, y, radius, eid, slot in make_scenes(plate)[0].holes}
        self.assertEqual(circles, {"E03": ("HOLE_SELECTED", 8.05), "E04": ("HOLE_SELECTED", 8.05),
                                   "E05": ("HOLE_SELECTED", 8.05), "E06": ("HOLE_SELECTED", 10.05)})
        self.assertEqual(rows["Future-1"]["hole_status"], "Leave intact")
        self.assertIsNone(rows["E01"]["hole_nom_mm"])

    def test_od_selects_first_qualified_kit_that_covers_both_limits(self):
        for od, expected, diameter in [(10, "Signal-kit", 16.1), ([9, 10.2], "Signal-large", 20.1)]:
            with self.subTest(od=od):
                self.south["od_mm"] = od
                plate, rows = self.plate("South/FB-01")
                self.assertEqual((rows["E01"]["kit"], rows["E01"]["hole_nom_mm"]), (expected, diameter))
                self.assertIn(("HOLE_PROPOSED", 117, 66, diameter/2, "E01", "H1"), make_scenes(plate)[0].holes)

    def test_missing_or_out_of_range_sizes_leave_only_centres(self):
        for od in (None, [10, 14]):
            with self.subTest(od=od):
                self.south["od_mm"] = od
                plate, rows = self.plate("South/FB-01")
                self.assertEqual(rows["E01"]["hole_status"], "Pending")
                self.assertIsNone(rows["E01"]["kit"])
                self.assertNotIn("E01", [c[4] for c in make_scenes(plate)[0].holes])

    def test_explicit_incompatible_kit_is_flagged_and_has_no_hole(self):
        self.south.update(kit="Signal-kit", cut_ref="Selection on file")
        plate, rows = self.plate("South/FB-01")
        self.assertEqual(plate.status, "CONFLICT")
        self.assertIsNone(rows["E01"]["hole_nom_mm"])
        self.assertNotIn("E01", [c[4] for c in make_scenes(plate)[0].holes])


if __name__ == "__main__":
    unittest.main()
