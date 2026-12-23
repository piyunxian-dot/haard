"""几何检查: 实体有效性、干涉、USB/按键通道、螺丝长度、天线净空、导出文件。"""
import math, os
import cadquery as cq
import enclosure as e
from vtkmodules.vtkIOGeometry import vtkSTLReader
from vtkmodules.vtkFiltersCore import vtkFeatureEdges
bad = 0
def ck(name, ok, info=""):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", name, info)
def vol(a, b): return sum(s.Volume() for s in a.intersect(b).solids().vals())
base, lid = e.make_base(), e.make_lid(); pcb, parts = e.make_mock()
for n, s in (("base", base), ("lid", lid)):
    ck(n + " valid single solid", s.val().isValid() and s.solids().size() == 1, f"{s.solids().size()} solid")
ck("base/lid no overlap", vol(base, lid) < 1e-3, f"{vol(base, lid):.4f}")
for n, s in [("pcb", pcb), *parts.items()]:
    v = vol(base, s) + vol(lid, s); ck(n + " no overlap with case", v < 1e-3, f"{v:.4f}")
plug = cq.Workplane("XY").box(20, 12.0, 6.0).translate((-e.L/2 - 10, e.USB_Y, e.Z_USB))
v = vol(base, plug) + vol(lid, plug); ck("USB plug 12x6 passes", v < 1e-3, f"{v:.4f}")
for n, pts, d in (("button", e.BUTTONS, 3.5), ("led", e.LEDS, 2.0), ("screw", e.SCREWS, 2.5)):
    lo = e.Z_TOP + (2.1 if n != "screw" else -e.T)
    ck(n + " path clear", vol(lid, e.cyl(pts, d, 20, lo)) < 1e-3)
bite = 12 - (e.Z_LID + e.LID - e.HEAD_DEPTH - e.Z_PCB)
ck("M2.5x12 engagement", 3.5 <= bite <= e.PILOT_DEPTH - 0.5, f"{bite:.1f} mm of {e.PILOT_DEPTH}")
ax0, ay = e.L/2 - 6, 9.0
gap = min(math.hypot(max(ax0 - x, 0), max(abs(y) - ay, 0)) for x, y in e.SCREWS) - 1.25
ck("screw to antenna >= 15", gap >= 15, f"{gap:.1f} mm")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
for n, s in (("base", base), ("lid", lid)):
    r = vtkSTLReader(); r.SetFileName(f"{out}/{n}.stl"); f = vtkFeatureEdges(); f.SetInputConnection(r.GetOutputPort())
    f.FeatureEdgesOff(); f.ManifoldEdgesOff(); f.BoundaryEdgesOn(); f.NonManifoldEdgesOn(); f.Update()
    b = r.GetOutput().GetBounds()
    ck(n + ".stl watertight, on bed", f.GetOutput().GetNumberOfCells() == 0 and abs(b[4]) < 1e-3, f"size {b[1]-b[0]:.1f}x{b[3]-b[2]:.1f}x{b[5]-b[4]:.1f}")
    v = cq.importers.importStep(f"{out}/{n}.step").val().Volume()
    ck(n + ".step reimport volume", abs(v - s.val().Volume()) < 0.01 * v, f"{v/1000:.1f} cm3")
print("RESULT", "FAIL" if bad else "PASS", bad); raise SystemExit(bool(bad))
