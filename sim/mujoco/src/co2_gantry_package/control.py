import math
import logging

from . import shared

flag, i, size = 0, 0, 0
point_list = []

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                    encoding="utf-8")

def point_run(d, cur_pos_y, cur_pos_x):
    global flag, i, size, point_list
    ret = 0

    if shared.shared_dict["motion_is_start_sem"].acquire(blocking=False):
        point_list = shared.shared_mem_dequeue("point_set_queue")
        size = len(point_list)
        logging.info("Start Point_run: size->%d", size)
        flag = 1
    else:
        if flag == 1:
            if i < size:
                point_dict = point_list[i]
                d.ctrl[0] = point_dict["y"]/1000000
                d.ctrl[1] = point_dict["x"]/1000000
                ret = point_dict["d"]

                if(abs(cur_pos_y - d.ctrl[0]) < 1e-6 and abs(cur_pos_x - d.ctrl[1]) < 1e-6):
                    i += 1
            else:
                flag, i, size = 0, 0, 0
                logging.info("Point_run end")
                shared.shared_dict["motion_is_ok_sem"].release()
    return ret
def command(d, t):
    x = t % 110 / 1000.0
    y = (math.sin(x/0.11*2*math.pi) + 1)/2*0.11
    d.ctrl[0] = y
    d.ctrl[1] = x
