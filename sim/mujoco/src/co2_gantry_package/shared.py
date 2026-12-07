import queue
import logging
import threading

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                    encoding="utf-8")

shared_dict = {
    "point_set_queue": queue.Queue(),
    "motion_is_start_sem": threading.Semaphore(0),
    "motion_is_ok_sem": threading.Semaphore(0)
}

def shared_mem_enqueue(data, key: str = "point_set_queue"):
    flag = 0

    for dict_key in shared_dict.keys():
        if key == dict_key and key.endswith("queue"):
            flag = 1
    if flag != 1:
        logging.warning(f"{key}: Enqueue, Failed to match dictionary key")
        return False
    
    shared_dict[key].put_nowait(data)
    logging.info(f"{key}: Enqueue successfully")
    shared_dict["motion_is_start_sem"].release()
    
    return True

def shared_mem_dequeue(key: str = "point_set_queue"):
    flag = 0
    for dict_key in shared_dict.keys():
        if key == dict_key and key.endswith("queue"):
            flag = 1
    if flag != 1:
        logging.warning(f"{key}: Dequeue, Failed to match dictionary key")
        return None
    
    data = shared_dict[key].get_nowait()
    logging.info(f"{key}: Dequeue successfully")
    return data