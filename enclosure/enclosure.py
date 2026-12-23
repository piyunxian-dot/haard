"""ESP32-S3 + SHT31 外壳草稿 (CadQuery)。改下面的参数后重新运行即可。单位 mm。
坐标: PCB 中心为 X/Y 原点, 外壳底面 Z=0。USB 在 -X 边, ESP32 天线朝 +X 边。
标 [假设] 的位置都是占位值, PCB 布局定稿后必须改成真实坐标。"""
import os
import cadquery as cq

# --- PCB [假设]
L, W, T = 60.0, 40.0, 1.6
SCREWS = [(-26.5, -16.5), (-26.5, 16.5), (8.0, -16.5), (8.0, 16.5)]  # 螺丝孔, 避开天线 15 mm
RESTS = [(27.0, -17.0), (27.0, 17.0)]      # 天线侧只有塑料托柱, 无螺丝
USB_Y = 0.0
BUTTONS = [(-14.0, 13.0), (-5.0, 13.0)]    # RESET, BOOT
LEDS = [(-14.0, 6.0), (-5.0, 6.0)]         # D1, D2
SHT31 = (-9.0, -14.0)
# --- 外壳
WALL, GAP, FLOOR, LID = 2.0, 0.5, 2.0, 2.0
STANDOFF = 5.0      # PCB 底面到壳底的高度
HEADROOM = 6.5      # PCB 顶面到盖子内侧的高度
R_OUT = 3.0
POST_D, PILOT_D, PILOT_DEPTH = 7.0, 2.1, 6.0   # M2.5 自攻
CLEAR_D, HEAD_D, HEAD_DEPTH = 2.9, 5.2, 2.5
LIP_T, LIP_H, FIT = 1.2, 1.5, 0.2              # 盖子内唇, FIT 为单边配合间隙
USB_W, USB_H = 13.0, 6.5                       # 能让插头胶壳伸入
# --- 推导
Z_PCB = FLOOR + STANDOFF
Z_TOP = Z_PCB + T
Z_LID = Z_TOP + HEADROOM
Z_USB = Z_TOP + 1.6
IL, IW = L + 2 * GAP, W + 2 * GAP
OL, OW = IL + 2 * WALL, IW + 2 * WALL


def block(l, w, h, z, r=0):
    b = cq.Workplane("XY").workplane(offset=z).rect(l, w).extrude(h)
    return b.edges("|Z").fillet(r) if r else b


def cyl(pts, d, h, z):
    return cq.Workplane("XY").workplane(offset=z).pushPoints(pts).circle(d / 2).extrude(h)


def slots(x, y, z, h, n=4, length=9.0, width=1.6, pitch=3.2):
    pts = [(x + (i - (n - 1) / 2) * pitch, y) for i in range(n)]
    return cq.Workplane("XY").workplane(offset=z).pushPoints(pts).slot2D(length, width, 90).extrude(h)


def make_base():
    b = block(OL, OW, Z_LID, 0, R_OUT).cut(block(IL, IW, Z_LID, FLOOR, R_OUT - WALL))
    b = b.union(cyl(SCREWS, POST_D, STANDOFF + 0.5, FLOOR - 0.5))
    b = b.union(cyl(RESTS, 5.0, STANDOFF + 0.5, FLOOR - 0.5))
    b = b.cut(cyl(SCREWS, PILOT_D, PILOT_DEPTH, Z_PCB - PILOT_DEPTH))
    usb = (cq.Workplane("YZ").workplane(offset=-OL / 2 - 1).center(USB_Y, Z_USB)
           .rect(USB_W, USB_H).extrude(WALL + 2).edges("|X").fillet(1.0))
    b = b.cut(usb)
    for i in range(4):    # SHT31 侧壁通风
        b = b.cut(cq.Workplane("XY").box(1.6, WALL + 2, 4.0)
                  .translate((SHT31[0] + (i - 1.5) * 3.2, -OW / 2 + WALL / 2, Z_TOP + 2.0)))
    return b


def make_lid():
    lid = block(OL, OW, LID, Z_LID, R_OUT)
    ol, ow = IL - 2 * FIT, IW - 2 * FIT
    lip = block(ol, ow, LIP_H, Z_LID - LIP_H, R_OUT - WALL).cut(
        block(ol - 2 * LIP_T, ow - 2 * LIP_T, LIP_H, Z_LID - LIP_H))
    # 压柱和 PCB 之间留 0.1; 用内腔轮廓裁剪, 不碰侧壁
    posts = cyl(SCREWS, POST_D, HEADROOM - 0.1, Z_TOP + 0.1).intersect(
        block(ol, ow, HEADROOM, Z_TOP, R_OUT - WALL))
    lid = lid.union(lip).union(posts)
    top = Z_LID + LID
    lid = lid.cut(cyl(SCREWS, CLEAR_D, 30, Z_TOP - 1)).cut(cyl(SCREWS, HEAD_D, 5, top - HEAD_DEPTH))
    lid = lid.cut(cyl(BUTTONS, 4.0, LID + 2, Z_LID - 1)).cut(cyl(LEDS, 2.5, LID + 2, Z_LID - 1))
    return lid.cut(slots(SHT31[0], SHT31[1], Z_LID - 1, LID + 2, length=7.0))


def make_mock():
    """占位 PCB: 用于检查干涉, 不打印。"""
    pcb = block(L, W, T, Z_PCB).cut(cyl(SCREWS, CLEAR_D, T, Z_PCB))
    def part(x, y, l, w, h):
        return cq.Workplane("XY").box(l, w, h, centered=(True, True, False)).translate((x, y, Z_TOP))
    parts = {"esp32": part(L / 2 - 12.75, 0, 25.5, 18.0, 3.2), "usb": part(-L / 2 + 3.65, USB_Y, 7.3, 9.0, 3.3),
             "sht31": part(*SHT31, 2.5, 2.5, 0.9)}
    for i, p in enumerate(BUTTONS):
        parts[f"sw{i+1}"] = part(*p, 5.2, 5.2, 2.0)
    for i, p in enumerate(LEDS):
        parts[f"led{i+1}"] = part(*p, 1.6, 0.8, 0.8)
    return pcb, parts


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(out, exist_ok=True)
    base, lid = make_base(), make_lid()
    pcb, parts = make_mock()
    lid_print = lid.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, Z_LID + LID))  # 外表面朝下打印
    for shape, name in ((base, "base"), (lid_print, "lid")):
        cq.exporters.export(shape, f"{out}/{name}.stl", tolerance=0.05, angularTolerance=0.2)
        cq.exporters.export(shape, f"{out}/{name}.step")
    a = cq.Assembly(name="enclosure_draft")
    a.add(base, name="base", color=cq.Color(0.75, 0.78, 0.82)).add(lid, name="lid", color=cq.Color(0.3, 0.5, 0.8, 0.6))
    a.add(pcb, name="pcb_mock", color=cq.Color(0.1, 0.45, 0.2))
    for k, v in parts.items():
        a.add(v, name=k, color=cq.Color(0.25, 0.25, 0.25))
    a.export(f"{out}/assembly.step")
    print(f"outer {OL} x {OW} x {Z_LID + LID} mm")
