import time

import ps.configure as CONFIG
from ps.colors import ColorDefine

"""通过预测来确定物品位置"""

class ItemMonitor:
    SEQ_LEN = 3
    def __init__(self, sequence: list, rpm: float, pre: float, avai: float):
        """预测物品位置

        Args:
            sequence (list[int]): 颜色序列, 每一个元素代表一个颜色序号
            rpm (float): 圆盘转速
            pre (float): 运动时长
            avai (float): 可以夹取的时间窗口长度
        """
        self.__wrote = False
        self.__seq = sequence
        if len(self.__seq) != ItemMonitor.SEQ_LEN:
            raise ValueError(f"Aseertion failure! Sequence length != {ItemMonitor.SEQ_LEN}")
        self.__pre = pre # 运动阶段时长
        self.__avai = avai # 静止阶段可以夹取的时间窗口
        self.__interval = 60 / ( rpm * ItemMonitor.SEQ_LEN ) # 运动 + 静止的总时长
        self.__detect = 0 # 最后一次检测到物品经过的时间
        self.__index = 0 # 最后一次检测到的颜色的序列下标（正下方的颜色）
    
    def write(self, color):
        self.__wrote = True
        self.__index = self.__seq.index(color)
        self.__detect = time.time()
    
    def clear(self):
        self.__wrote = False
    
    def read(self, color) -> int:
        """读取所需要的位置

        Args:
            color (int): 所需要的颜色

        Returns:
            int: 位置序号，检测失败返回-1。正下方为0，顺时针旋转递增
        """
        if self.__wrote is False: # 必须读过一次
            return -1

        current = time.time()
        interval = current - self.__detect # 距离上次检测到物品经过的时间
        shift = interval // self.__interval # 距离上次检测到物品，已经经过了几个阶段
        index_diff = self.__seq.index(color) - self.__index # 当前颜色和与之前最下方颜色的下标差
        ret = int(( index_diff + shift ) % len(self.__seq)) # 物品所在位置

        interval = interval % self.__interval # 当前阶段经过时间
        if interval < self.__pre: # 还没静止
            return -1
        elif interval - self.__pre < self.__avai: # 在静止的时间窗口内
            return  ret
        else: # 在时间窗口后，说明赶不上了
            return -1

    def read(self, color):
        pass

    def clear(self):
        pass