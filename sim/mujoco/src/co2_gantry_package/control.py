import math

CENTER = (0.055, 0.055)                  # (y, x) 轨迹中心，m
AMPL = (0.10, 0.16)                    # 两轴振幅，m
PERIOD = 9.0                           # 基频周期，s

def command(d, t):
    x = t % 110 / 1000.0
    y = (math.sin(x/0.11*2*math.pi) + 1)/2*0.11
    d.ctrl[0] = y
    d.ctrl[1] = x

    # """两轴目标位置：一个慢速 Lissajous，走遍工件板中部。"""
    # a = 2.0 * math.pi * t / PERIOD
    # d.ctrl[0] = CENTER[0] + AMPL[0] * math.sin(a)            # y 轴
    # d.ctrl[1] = CENTER[1] + AMPL[1] * math.sin(a)            # x 轴