import mujoco
import mujoco.viewer
from pathlib import Path
import time
import numpy as np
import threading
import logging

from co2_gantry_package.model import build, BOARD_CENTER
from co2_gantry_package.marker import Marker
from co2_gantry_package.control import *
from co2_gantry_package.tcp_4241 import TcpServer

# import sys
# print(Path(__file__).resolve().parent)
# print(__package__)
# print("模块搜索路径：")
# for path in sys.path:
#     print(path)
stop_event = threading.Event()

logging.basicConfig(level=logging.INFO,
                    encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parents[2]

XML_PATH = BASE_DIR / "xml_module" / "co2_laser_xy_gantry.xml"

def simulator():
    m = build()
    d = mujoco.MjData(m)
    marker = Marker(m,d)
    state = {"auto":True}

    def on_key(key):
        if key == 32:
            marker.toggle()

    def joint_pos(m, d, name):
        jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, name)
        return d.qpos[m.jnt_qposadr[jid]]

    with mujoco.viewer.launch_passive(m, d, key_callback=on_key) as viewer:
        viewer.cam.lookat[:] = (BOARD_CENTER[0], BOARD_CENTER[0], 0.0)
        viewer.cam.distance, viewer.cam.azimuth, viewer.cam.elevation = 1.75, 128, -34
        wall0 = time.perf_counter()
        last_cmd = d.ctrl.copy()
        while viewer.is_running() and not stop_event.is_set():
            target = time.perf_counter()-wall0
            steps = 0
            while d.time < target and steps < 40:
                if state["auto"]:
                    if np.abs(d.ctrl - last_cmd).max() > 1e-6:
                        state["auto"] = False
                    else:
                        if point_run(d, joint_pos(m, d, "y_slide"), joint_pos(m, d, "x_slide")):
                            marker.laser_on()
                        else:
                            marker.laser_off()

                        last_cmd = d.ctrl.copy()
                mujoco.mj_step(m,d)
                marker.update()
                steps += 1
            viewer.sync()
            mode = "AUTO" if state["auto"] else "MANUAL"
            viewer.set_texts((mujoco.mjtFontScale.mjFONTSCALE_150,
                         mujoco.mjtGridPos.mjGRID_TOPLEFT,
                         f"LASER {'ON ' if marker.on else 'OFF'}   marks {marker.n}   "
                         f"t={d.time:5.6f}s   {mode}",
                         f"y={d.ctrl[0]:5.6f}m   "
                         f"x={d.ctrl[1]:5.6f}m"))

    logging.info("Simulation time:%f", d.time)

def server():
    tcp_server = TcpServer()
    tcp_server.creat()
    while not stop_event.is_set():
        tcp_server.listening()
        tcp_server.connecting()
        stop_event.wait(0.1)

if __name__ == "__main__":
    server_thread = threading.Thread(target=server, daemon=True)
    simulator_thread = threading.Thread(target=simulator, daemon=True)
    server_thread.start()
    simulator_thread.start()

    try:
        while True:
            time.sleep(0.2)
    except KeyboardInterrupt:
        logging.info("exit")
        stop_event.set()
