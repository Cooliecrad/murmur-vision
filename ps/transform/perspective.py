from typing import Callable

import cv2.typing
import numpy as np
import cv2

from ps.param_scroll import BaseParamScroll

class CrdTransform(BaseParamScroll):
    A4POINTS = np.array([[0, 0], [297, 0], [297, 210], [0, 210]], dtype=np.float32)
    TF_MTX_TABLE_KEY = "transform_matrix"
    SHIFT_TABLE_KEY = "shift"
    
    def __init__(self, transform_matrix: list, shift_table):
        super().__init__()
        self.__tf_mtx: np.ndarray = np.array(transform_matrix).reshape((3, 3))
        self.__shift_table: np.ndarray = np.array(shift_table)
        self.__assoicate()
    
    def __assoicate(self):
        """当某些数据发生变换，其他关联数据应该重新求解"""
        self.__inv = np.linalg.inv(self.__tf_mtx)
        self.__screen_centers = np.array([
            self.transform_inv(shift) for shift in self.__shift_table
        ])

    def __len__(self):
        return len(self.__shift_table) * 2
    
    def __getitem__(self, key):
        return self.__shift_table[key//2][key%2]
    
    def __setitem__(self, key, value):
        self.__shift_table[key//2][key%2] = value
        self.__assoicate()
    
    def to_dict(self):
        return {
            CrdTransform.TF_MTX_TABLE_KEY: self.__tf_mtx.reshape(-1).tolist(),
            CrdTransform.SHIFT_TABLE_KEY: self.__shift_table.tolist()
        }

    def transform(self, point: np.ndarray):
        """将 屏幕坐标系 上的点转换成 透视变换坐标系 上的点
        """
        return CrdTransform.__transform(point, self.__tf_mtx)
    
    def transform_inv(self, point: np.ndarray):
        """将 透视变换坐标系 上的点转换成 屏幕坐标系上的点"""
        return CrdTransform.__transform(point, self.__inv)
    
    @staticmethod
    def __transform(point: np.ndarray, transform: np.ndarray):
        point = np.append(point, 1)
        # new_pt = point @ transform
        new_pt = transform @ point
        point2d = [new_pt[0] / new_pt[2], new_pt[1] / new_pt[2]]
        return np.int16(point2d)
    
    def shift(self, point: cv2.typing.Point2i, index: int = 0) -> cv2.typing.Point2i:
        """将 透视变换坐标系 上的点转换成 圆环坐标系 上的点
        
        Args:
            point : 待转换的点
            index : 需要使用的参考点 
        """
        return point - self.__shift_table[index]

    def shift_inv(self, point: cv2.typing.Point2i, index: int) -> cv2.typing.Point2i:
        """将 圆环坐标系 上的点转换成 透视变换坐标系 上的点"""
        return point + self.__shift_table[index]

    @staticmethod
    def calibrate_afour_four_points(get_pt: Callable[[], cv2.typing.Point2i]) -> np.array:
        """引导用户设置透视变换参考点，获得变换矩阵

        Args:
            get_pt: 一个非阻塞的函数，没有参数，返回用户点击的坐标
        
        Return:
            np.array: 变换矩阵
        """
        print(f"请放置A4纸到待校准平面，在视频输出中自左上角顺时针点击A4纸的四个顶点\n")
        points = np.array([get_pt() for x in range(4)], dtype=np.float32)
        return cv2.getPerspectiveTransform(points, CrdTransform.A4POINTS)

    @staticmethod
    def calibrate_center_point(get_pt: Callable[[], cv2.typing.Point2i],
                               perspective_tf) -> np.array:
        """引导用户设置原点参考点，获得平移矩阵

        Args:
            get_pt: 一个非阻塞的函数，没有参数，返回用户点击的坐标
            perspective_tf: 透视变换矩阵
        Return:
            np.array: 变换矩阵
        """
        print(f"请停止视角到合适的位置，点击需要作为原点的参考点\n")
        point = get_pt()
        point = np.append(point, 1)
        point = perspective_tf @ point
        return np.array(point[0:2], dtype=np.int16)

if __name__ == "__main__":
    img = cv2.imread("res/transform.png")

    ptA = np.array([573, 393], dtype=np.float32)
    ptB = np.array([1051, 488], dtype=np.float32)
    ptC = np.array([333, 577], dtype=np.float32)
    ptD = np.array([975, 765], dtype=np.float32)
    pts = np.array([ptA, ptB, ptC, ptD])
    tgtA = np.array([100, 100], dtype=np.float32)
    tgtB = np.array([397, 100], dtype=np.float32)
    tgtC = np.array([100, 310], dtype=np.float32)
    tgtD = np.array([397, 310], dtype=np.float32)
    tgts = np.array([tgtA, tgtB, tgtC, tgtD])
    tf_mtx = cv2.getPerspectiveTransform(pts, tgts)
    img2 = cv2.warpPerspective(img, tf_mtx, (img.shape[0], img.shape[1]))
    cv2.imshow("result", img2)
    cv2.waitKey()