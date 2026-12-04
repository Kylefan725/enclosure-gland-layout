import sys
import unittest
from importlib.util import find_spec
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "enclosure-gland-layout"
sys.path.insert(0, str(SKILL / "scripts"))
from layout_model import analyse


@unittest.skipUnless(find_spec("reportlab"), "PDF support requires ReportLab")
class WorkshopFrontTest(unittest.TestCase):
    def test_clearances_use_same_plate_and_keep_unknown_envelopes_out_of_gaps(self):
        from workshop_front import check_openings

        def entry(entry_id, slot, service, kit=None, use="cabled"):
            return {
                "id": entry_id, "slot": slot, "service": service, "kit": kit, "use": use,
                "route": f"Route {entry_id}", "source": "Example schedule", "od_mm": 7,
            }

        base = {"source": "Example data sheet", "clamp_mm": [5, 10], "plate_range_mm": [1, 3]}
        job = {
            "project": "Example", "revision": "A",
            "fittings": {
                "AC": dict(base, hardware_od_mm=20, tool_od_mm=28, bore_mm=[21, 0, 1]),
                "Signal": dict(base, hardware_od_mm=18, tool_od_mm=24, bore_mm=[16, 0, 1]),
            },
            "patterns": {"P": {
                "size_mm": [110, 70], "thickness_mm": 2, "face": "Outside", "keepouts": [],
                "slots": {"A": [20, 20], "S": [36, 20], "F": [21, 20], "U": [20, 17], "B": [20, 19]},
            }},
            "boxes": [
                {"id": "Box 1", "plates": [{"id": "Bottom", "pattern": "P", "entries": [
                    entry("Feed", "A", "Mains", "AC"),
                    entry("Data", "S", "Data", "Signal"),
                    entry("Leave", "F", "Mains", use="undrilled"),
                    entry("Unknown", "U", "Spare"),
                ]}]},
                {"id": "Box 2", "plates": [{"id": "Bottom", "pattern": "P", "entries": [
                    entry("Different plate", "B", "Data", "Signal"),
                ]}]},
            ],
        }
        kits, views = analyse(job)
        minima, missing = check_openings(views, kits, {"Mains": "ac", "Data": "signal"})
        actual = {name: (value, view.box, entries) for name, (value, view, entries) in minima["P"].items()}
        self.assertEqual(actual, {
            "Centre pitch": (3, "Box 1", ("Feed", "Unknown")),
            "Static gap": (-4, "Box 1", ("Feed", "Data")),
            "Plate-edge gap": (9, "Box 1", ("Feed",)),
            "AC-to-signal pitch": (16, "Box 1", ("Feed", "Data")),
        })
        self.assertEqual(missing, {("Missing hardware OD", None): 1, ("Missing tool OD", None): 1})

        job["fittings"]["Signal"].pop("hardware_od_mm")
        job["fittings"]["Signal"]["bore_mm"] = [39, 0, 0]
        kits, views = analyse(job)
        minima, missing = check_openings(views, kits, {"Mains": "ac", "Data": "signal"})
        self.assertEqual(minima["P"]["Static gap"][0], 16 - 11 - 19.5)
        self.assertEqual(missing["Missing hardware OD", "Signal"], 2)


if __name__ == "__main__":
    unittest.main()
