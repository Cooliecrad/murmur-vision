from cv2.typing import Point2i, Rect2i, Point3i
import numpy as np
import ps.coordinate as v2d

class PredictInterface:
    def read(self) -> Rect2i | None:
        pass

    def write(self, pos):
        pass

    def clear(self):
        pass

class SimplePredict:
    def __init__(self, lower, upper, select_range):
        """轨迹预测
        
        Args:
            lower: 预测的范围
            upper: 预测的范围
            select_range: 选择的范围
        """
        self.__recorded = 0 # 0:未读取 -> 1:读取一次 -> 2:已读取
        self.__last_pos = np.zeros(shape=[2], dtype=np.int16)
        self.__delta = np.zeros(shape=[2], dtype=np.int16)
        self.__lower = lower
        self.__upper = upper
        self.select = select_range/2

    def read(self) -> Rect2i | None:
        if self.__recorded < 2:
            return None
        
        pos = self.__last_pos + self.__delta
        lower = v2d.restrict_size(self.__lower, self.__upper, pos-self.select)
        upper = v2d.restrict_size(self.__lower, self.__upper, pos+self.select)
        return np.array([lower[0], lower[1], upper[0], upper[1]])

    def write(self, pos: Point2i):
        self.__last_pos = np.array(pos)
        self.__delta = pos - self.__last_pos
        if self.__recorded < 2:
            self.__recorded += 1

    def clear(self):
        self.__recorded = 0 

class DynamicSizePredict(SimplePredict):
    def __init__(self, lower, upper, select_range):
        super().__init__(lower, upper, select_range)
        
    def write(self, pos: Point3i):
        super().write(pos[0:2])
        self.select[0] = pos[2] * 1.5
        self.select[1] = pos[2] * 1.5

class FusionPredict:
    def __init__(self, fusion: int):
        """通过多帧叠加获取圆环位置

        Args:
            fusion (int): 要叠加的帧数
        """
        self.__count = fusion
        self.__positions = []
    
    def read(self) -> np.ndarray | None:
        """读取圆环位置，如果没有完成叠加任务，返回None

        Returns:
            np.ndarray | None: 圆环位置
        """
        pos_length = len(self.__positions)
        if pos_length < self.__count:
            return None
        
        sum_x = 0
        sum_y = 0
        for pos in self.__positions:
            sum_x += pos[0]
            sum_y += pos[1]

        return np.array([sum_x/pos_length, sum_y/pos_length], dtype=np.int16)
    
    def write(self, pos: np.ndarray):
        """写入圆环位置

        Args:
            pos (ndarray): 圆环位置
        """
        if len(self.__positions) == self.__count:
            self.__positions.pop()
        self.__positions.insert(0, pos)

    def clear(self):
        """圆环脱离视野，重新识别
        """
        self.__positions.clear()