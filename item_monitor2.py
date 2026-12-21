import time
from random import random

import ps.configure as CONFIG
from ps.colors import ColorDefine

"""通过预测来确定物品位置"""

class ItemMonitor:
    SEQ_LEN = 3
    def __init__(self, stop_time = 4, arm_cost = 2,
                 deadzone = 2, threshold = 2):
        self.__stop_time_ms = stop_time*1e3
        self.__arm_cost = arm_cost*1e3 # 机械臂要花费的时间
        self.__deadzone = deadzone
        self.__threshold = threshold # 与各个stop_point之差的接受范围
        self.__first_flag = True # 是否第一次停止
        self.__last_stop_ms = 0 # 最后一次停止的时间
        self.__stop_points: list[float] # 圆盘物品点位 中下/左上/左下
        self.__sequence: list[ColorDefine] # 圆盘物品顺序，顺时针
        self.__mid_index: int = -1 # 中下位置的物品在序列中的位置

    def __stop_index(self, deg) -> int:
        """检测是否有合适的暂停点, 如果没有，返回-1"""
        if self.__stop_points is not None:
            for index in range(ItemMonitor.SEQ_LEN):
                if abs(self.__stop_points[index] - deg) < self.__threshold:
                    return index
        return -1

    def __first_write(self, color_deg: dict[ColorDefine, float]) -> bool:
        """确定物品顺序和停止位置

        Returns:
            bool:  本次是否停止
        """
        for color in CONFIG.ITEM_RANGES: # 如果两轮都识别且静止，则认为静止
            last = self.__last.get(color)
            curr = color_deg.get(color)
            if last is None or curr is None or abs(last-curr) > self.__deadzone:
                return False
            
        # 保存顺序
        c_d = [(c, d) for c, d in color_deg.items()]
        c_d.sort(key=lambda t: t[1])
        self.__last_stop_ms = time.time_ns() * 1e6 # 最后一次停止的时间
        self.__sequence = [cd[0] for cd in c_d]
        self.__stop_points = [cd[1] for cd in c_d]
        return True

    def write(self, color_deg: dict[ColorDefine, float]):
        """确定物品位置"""
        if self.__first_flag:
            self.__first_flag = not self.__first_write(color_deg)
        else:
            cur_time_ms = time.time_ns()*1e6
            # 一次暂停只检测一次，不能暂停时检测
            if cur_time_ms - self.__last_stop_ms > self.__stop_time_ms:
                for color, deg in color_deg.items():
                    index = self.__stop_index(deg)
                    seq_index = self.__sequence.index(color)
                    if index != -1: # 检测成功
                        self.__mid_index = (seq_index+index)%ItemMonitor.SEQ_LEN
                        self.__last_stop_ms = cur_time_ms
    
    def read(self, color) -> int:
        """读取所需要的位置

        Args:
            color (int): 所需要的颜色

        Returns:
            int: 位置序号，检测失败返回-1。正下方为0，顺时针旋转递增
        """
        curr_time_ms = time.time()*1e3
        if     self.__first_write\
           and (curr_time_ms - self.__last_stop_ms + self.__arm_cost) <= (self.__stop_time_ms):
            return self.__mid_index + self.__sequence.index(color)

if __name__ == "__main__":
    step = 20
    item_pos = [0, 120, 240]
    monitor = ItemMonitor()
    while True:
        step += random()*5
        item_pos = [(pos+step)%360 for pos in item_pos]
        color_degree = {}
        for color in CONFIG.ITEM_RANGES:
            if random() > 0:
                color_degree[color] = item_pos[color.value-1]
        monitor.write(color_degree)