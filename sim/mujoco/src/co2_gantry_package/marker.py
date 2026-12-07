import mujoco
import numpy

from .model import POOL, PITCH_MM, BOARD_CENTER, BOARD_HALF, PARK, MARK_Z

class Marker:
    def __init__(self, model, data):
        self.m, self.d = model, data
        self.beam_mat = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MATERIAL, "laser_red")
        self.site = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "laser_focus")
        self.glow = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_LIGHT, "laser_glow")
        self.marks = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"mark_{i:04d}") 
                      for i in range(POOL)]
        self.n = 0
        self.residual = 0.0 # 记录剩余的距离
        self.last = None
        self.on = True
        self.pitch = PITCH_MM / 1000.0
        self.cell = self.pitch
        self.grid = {} # Harsh
        self._paint()

    def set_laser(self, on):
        self.on = bool(on)
        if not self.on:
            self.last, self.residual = None, 0.0
        self._paint()

    def toggle(self):
        self.set_laser(not self.on)

    def laser_on(self):
        self.set_laser(True)

    def laser_off(self):
        self.set_laser(False)
        
    def _paint(self):
        rgba = self.m.mat_rgba[self.beam_mat]
        rgba[3] = 0.85 if self.on else 0.0
        self.m.mat_rgba[self.beam_mat] = rgba
        try:
            self.m.mat_emission[self.beam_mat] = 1.2 if self.on else 0.0
        except (IndexError, TypeError):
            pass

        if self.site >= 0:
            sr = self.m.site_rgba[self.site]
            sr[3] = 1.0 if self.on else 0.0
            self.m.site_rgba[self.site] = sr

        if self.glow >= 0:
            self.m.light_active[self.glow] = 1 if self.on else 0

    def focus(self):
        return self.d.site_xpos[self.site].copy() if self.site >= 0 else \
            self.d.xpos[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "x_carriage")].copy()

    def on_board(self, p):
        return (abs(p[0] - BOARD_CENTER[0]) <= BOARD_HALF[0] and
                abs(p[1] - BOARD_CENTER[1]) <= BOARD_HALF[1])

    def _seen(self, p):
        """这个位置附近（< pitch/2）是不是已经烧过了。"""
        cx, cy = int(p[0] // self.cell), int(p[1] // self.cell)
        r2 = (0.5 * self.pitch) ** 2
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for q in self.grid.get((cx + i, cy + j), ()):
                    if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < r2:
                        return True
        return False

    def _put(self, p):
        if not self.on_board(p):
            return                              # 板外不烧
        if self._seen(p):
            return                              # 已经烧过的地方不重复烧
        if self.n >= POOL:
            return
        self.m.geom_pos[self.marks[self.n]] = (p[0], p[1], MARK_Z)
        self.grid.setdefault((int(p[0] // self.cell), int(p[1] // self.cell)), []).append(
            (float(p[0]), float(p[1])))
        self.n += 1

    def _deposit(self, p0, p1):
        seg = p1 - p0
        L = float(numpy.linalg.norm(seg))
        if L <= 0.0:
            return
        t = self.residual
        while t <= L:
            self._put(p0 + seg*(t/L))
            t += PITCH_MM/1000.0
        self.residual = t-L

    def update(self):
        p = self.focus()
        if not self.on:
            self.last = None
            return
        if self.last is None:
            self._put(p)
            self.residual = 0.0
        else:
            self._deposit(self.last, p)
        self.last = p

    def clear(self):
        for k in range(self.n):
            self.m.geom_pos[self.marks[k]] = PARK
        self.n, self.residual, self.last = 0, 0.0, None
        self.grid.clear()
        mujoco.mj_forwad(self.m, self.d)
