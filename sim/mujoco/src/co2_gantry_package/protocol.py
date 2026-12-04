# PC → RECEIVING_CUT_JOB00000088\r\n       ← 只说"我要发 88 字节"
# 板 ← CUT_JOB_RECEIVE_READY\r\n           ← 你先答应"我准备收"（马上回，别等）
# PC → 88 字节二进制载荷                     ← 含末尾 4 字节 CRC32C
# 板 ← CUT_JOB_RECEIVE_SUCCEED\r\n         ← 收满 88 字节 + CRC 对 + 结构合法，才回这句
# 板 → JOB_COMPLETE: jobId=3\r\n           ← 运动跑完，板子主动发

import logging

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                    encoding="utf-8")

def protocol_judge(line):
    logging.info("%r", line)
    line = line.strip().decode("utf-8", "ignore")

    if line.upper().startswith("GET_PARAM"):
        name = line[len("GET_PARAM"):].strip()
        reply = f"PARAM_GET_OK: {name}=10000\r\n"
    else:
        reply = "ERROR: UNKNOWN_COMMAND\r\n"
    logging.info("%s -> %s", line, reply.strip())
    return reply.encode()
