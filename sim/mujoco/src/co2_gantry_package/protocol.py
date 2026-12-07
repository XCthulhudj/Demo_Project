# PC → RECEIVING_CUT_JOB00000088\r\n       ← 只说"我要发 88 字节"
# 板 ← CUT_JOB_RECEIVE_READY\r\n           ← 你先答应"我准备收"（马上回，别等）
# PC → 88 字节二进制载荷                     ← 含末尾 4 字节 CRC32C
# 板 ← CUT_JOB_RECEIVE_SUCCEED\r\n         ← 收满 88 字节 + CRC 对 + 结构合法，才回这句
# 板 → JOB_COMPLETE: jobId=3\r\n           ← 运动跑完，板子主动发
# def read_exact(s, n):
#     out = bytearray()
#     while len(out) < n:
#         chunk = s.recv(n - len(out))
#         if not chunk:
#             raise ConnectionError("对端关闭")
#         out += chunk
#     return bytes(out)
import logging
import struct
from .crc32c import *
from .shared import *

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                    encoding="utf-8")



class Parser:
    CUT_JOB_UNPACK_HEAD_SIZE = 24
    CUT_JOB_UNPACK_HEAD_STR = ">BBHIIHHIHH"
    CUT_JOB_UNPACK_UNIT_POINT_SIZE = 12
    CUT_JOB_UNPACK_UNIT_POINT_STR = ">HiiH"
    CUT_JOB_UNPACK_CRC32C_SIZE = 4
    CUT_JOB_UNPACK_CRC32C_STR = ">I"

    def __init__(self, src):
        self.size = len(src)
        self.frame = bytes(src)
        self.data_size = self.size - Parser.CUT_JOB_UNPACK_HEAD_SIZE
        self.point_num = (self.data_size-Parser.CUT_JOB_UNPACK_CRC32C_SIZE) // Parser.CUT_JOB_UNPACK_UNIT_POINT_SIZE
        self.point_list = [] #字典列表
        self.crc32c_recv = None
        self.crc32c = crc32c_calc(self.frame[:-Parser.CUT_JOB_UNPACK_CRC32C_SIZE])
        self.crc32c_is_ok = None

        self._flag = 0

        keys = (
            "ver", "rsv0", "path_cnt", "job_id", "rsv1",
            "layer", "rsv2", "speed", "power", "rsv3"
        )
        head = struct.unpack(Parser.CUT_JOB_UNPACK_HEAD_STR, self.frame[:Parser.CUT_JOB_UNPACK_HEAD_SIZE])
        self.cut_job_dictionary_head = dict(zip(keys, head))

        keys = ("d", "x", "y", "rsv")
        for i in range(self.point_num):
            self.point_list.append(dict(zip(keys, struct.unpack(Parser.CUT_JOB_UNPACK_UNIT_POINT_STR, self.frame[(Parser.CUT_JOB_UNPACK_HEAD_SIZE + i*Parser.CUT_JOB_UNPACK_UNIT_POINT_SIZE) : (Parser.CUT_JOB_UNPACK_HEAD_SIZE + (i+1)*Parser.CUT_JOB_UNPACK_UNIT_POINT_SIZE)]))))

        self.crc32c_recv = struct.unpack(Parser.CUT_JOB_UNPACK_CRC32C_STR, self.frame[-Parser.CUT_JOB_UNPACK_CRC32C_SIZE:])[0]
        if self.crc32c_recv != self.crc32c:
            logging.warning(f"CRC32C: recv={self.crc32c_recv}, calc={self.crc32c}")
            self.crc32c_is_ok = False
        else:
            logging.info(f"CRC32C: recv={self.crc32c_recv}, calc={self.crc32c}")
            self.crc32c_is_ok =True

    def protocol_parsing(self):
        if self._flag == 0:
            self._flag = 1

            logging.info("Parsing...")
            if self.crc32c_is_ok is True:
                logging.info("Parsing successfully")
            else:
                logging.info("Parsing failed")
                return None
            
            logging.info("Head:")
            print(self.cut_job_dictionary_head)
            logging.info("Point_set:")
            print(self.point_list)

            shared_mem_enqueue(self.point_list, "point_set_queue")
            reply = "CUT_JOB_RECEIVE_SUCCEED\r\n"
            return reply.encode(), 1

        if self._flag == 1:
            if shared_dict["motion_is_ok_sem"].acquire():
                reply = f"JOB_COMPLETE: jobId={self.cut_job_dictionary_head['job_id']}\r\n"
                self._flag = 0
                return reply.encode(), 2

    @staticmethod
    def protocol_judge(line):
        logging.info("%r", line)
        line = line.strip().decode("utf-8", "ignore")

        if line.upper().startswith("GET_PARAM"):
            reply, flag, size = Parser._get_param_handle(line)
        elif line.upper().startswith("RECEIVING_CUT_JOB"):
            reply, flag, size = Parser._receiving_cut_job_handle(line)
        else:
            reply, flag, size = Parser._error_handle(line)
        return reply, flag, size

    @staticmethod
    def _get_param_handle(line):
        name = line[len("GET_PARAM"):].strip()

        if name == "corner_delay":
            parame = 0
        elif name == "laser_on_delay":
            parame = 0
        elif name == "laser_off_delay":
            parame = 0
        elif name == "end_delay":
            parame = 0
        elif name == "corner_strategy":
            parame = 0
        elif name == "laser_prr":
            parame = 30000
        else:
            parame = 0
        reply = f"PARAM_GET_OK: {name}={parame}\r\n"
        logging.info("%s -> %s", line, reply.strip())
        return reply.encode(), 0, 0

    @staticmethod
    def _receiving_cut_job_handle(line):
        reply = "CUT_JOB_RECEIVE_READY\r\n"
        size = int(line[len("RECEIVING_CUT_JOB"):].strip())
        logging.info("%s -> %s -> %s", line, reply.strip(), str(size))
        return reply.encode(), 1, size

    @staticmethod
    def _error_handle(line):
        reply = "ERROR: UNKNOWN_COMMAND\r\n"
        logging.info("%s -> %s", line, reply.strip())
        return reply.encode(), 0, 0