import mujoco
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
XML = BASE_DIR / "xml_module" / "co2_laser_xy_gantry.xml"

X_MAX_MM, Y_MAX_MM = 800.0, 400.0
BOARD_MM = (110.0, 110.0)
BOARD_HALF = (BOARD_MM[0]/2000.0, BOARD_MM[1]/2000.0)
BOARD_CENTER = (BOARD_HALF[0], BOARD_HALF[1])
BOARD_TOP = 0.0005
BOARD_TH = 0.0005

DOT_MM = 1.6
PITCH_MM = 0.8
POOL = 4000
PARK = (0.0, 0.0, -2.0)
MARK_Z = BOARD_TOP + 0.00002

def build():
    spec = mujoco.MjSpec.from_file(str(XML))
    have = {mat.name for mat in spec.materials}
    if "plywood" not in have:
        ply = spec.add_material()
        ply.name, ply.rgba = "plywood", [0.72, 0.58, 0.40, 1]
        ply.metallic, ply.roughness = 0.0, 0.75
    if "burn" not in have:
        burn = spec.add_material()
        burn.name, burn.rgba = "burn", [0.05, 0.04, 0.035, 1]
        burn.metallic, burn.roughness = 0.0, 0.95

    laser = spec.add_material()
    laser.name, laser.rgba = "laser_red", [1.0, 0.22, 0.12, 0.85]
    try:
        laser.emission =1.2
    except AttributeError:
        pass

    board = spec.worldbody.add_geom()
    board.name, board.type = "board", mujoco.mjtGeom.mjGEOM_BOX
    board.pos = [BOARD_CENTER[0], BOARD_CENTER[1], BOARD_TOP-BOARD_TH]
    board.size = [BOARD_HALF[0], BOARD_HALF[1], BOARD_TH]
    board.material = "plywood"

    head = spec.body("x_carriage")
    beam = head.add_geom()
    beam.name, beam.type = "laser_beam", mujoco.mjtGeom.mjGEOM_CYLINDER
    beam.pos, beam.size = [0.0, 0.0, 0.003], [0.0012, 0.003, 0.0]
    beam.material = "laser_red"

    focus = head.add_site()
    focus.name, focus.type = "laser_focus", mujoco.mjtGeom.mjGEOM_SPHERE
    focus.pos, focus.size, focus.rgba = [0.0, 0.0, 0.0], [0.0020, 0.0, 0.0], [1.0, 0.2, 0.1, 1.0]

    glow = head.add_light()
    glow.name, glow.pos, glow.dir = "laser_glow", [0.0, 0.0, 0.01], [0.0, 0.0, -1.0]
    glow.type = mujoco.mjtLightType.mjLIGHT_SPOT
    glow.diffuse = [1.0, 0.45, 0.2]
    glow.cutoff, glow.exponent = 45.0, 10.0
    try:
        glow.active = 0
    except (AttributeError, TypeError):
        pass

    r = DOT_MM / 2000.0
    for i in range(POOL):
        mk = spec.worldbody.add_geom()
        mk.name, mk.type = f"mark_{i:04d}", mujoco.mjtGeom.mjGEOM_CYLINDER
        mk.size, mk.pos, mk.material = [r, 0.00002, 0.0], list(PARK), "burn"
    
    return spec.compile()