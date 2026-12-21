import numpy as np
from ps.transform.perspective import CrdTransform
import ps.coordinate as v2d
from enum import Enum
import typing

class ItemPosDefine(Enum):
    south = 0
    west_north = 1
    east_north = 2

class DiscTransform(CrdTransform):
    def __init__(self, transform_matrix, shift):
         super().__init__(transform_matrix, shift)   
    
    def angle(self, point) -> tuple[np.ndarray, float]:
        """求出point在当前坐标系下的角度。point采用屏幕坐标系
        """
        point = self.transform(point)
        point = self.shift(point)
        angle = v2d.normal_rotate_angle(point)
        return np.int16(point), angle

    @staticmethod
    def calibrate_center_point(get_pt, perspective_tf) -> np.ndarray:
        """引导用户设置原点参考点，获得平移矩阵

        Args:
            read: 用来获取图像帧
            get_pt: 一个阻塞的函数，没有参数，返回用户点击的坐标
            perspective_tf: 透视变换矩阵
        Return:
            np.ndarray: 变换矩阵
        """
        print(f"请停止视角到合适的位置，选择三个需要作为原点的参考点。点击左键选取暂停点，点击右键确认暂停点\n")
        # 收集三个点
        points = []
        point = None
        while len(points) < 3:
            point = get_pt()
            if point is not None:
                point = np.append(point, 1)
                point = point @ perspective_tf
                points.append(point[0: 2])

        # 求出圆心
        return center_circle(points[0], points[1], points[2])[0:2]


class ItemMotion:
    def __init__(self, three_points: dict[str, float], disc_tf: DiscTransform,
                       lower_shift: float, upper_shift: float):
        self.stop_points = three_points
        self.crd_transform = disc_tf
        self.__lower = lower_shift
        self.__upper = upper_shift

    def read(self, point) -> tuple[float, np.ndarray, int | None]:
        """读取坐标点所在的位置

        Args:
            point (_type_): 屏幕坐标系下的点

        Returns:
            tuple[float, np.ndarray, int | None]: 映射后的角度，映射后的位置，夹取位置
        """
        item_pos, item_angle = self.crd_transform.angle(point)
        for pos, angle in self.stop_points.items():
            lower = angle + self.__lower
            upper = angle + self.__upper
            if item_angle >= lower and item_angle < upper:
                return item_pos, item_angle, pos

        return item_pos, item_angle, None

    @staticmethod
    def calibrate_stop_points(get_pt, disc_tf: DiscTransform) -> list[float]:
        """引导用户设置暂停点，获得暂停点角度

        Args:
            read: 用来获取图像帧
            show: 用来显示界面的窗口，支持show方法
            get_pt: 一个非阻塞的函数，没有参数，返回用户点击的坐标
            disc_tf: 变换对象
        Return:
            np.ndarray: 暂停点角度（弧度制）
        """
        print(f"请调整视角，并且将圆盘停止到合适的位置。点击左键选取暂停点，点击右键确认暂停点")
        # 收集三个点
        points = []
        while len(points) < 3:
            point = get_pt()
            if point is not None:
                points.append(point)
        # 只要角度
        points = [ disc_tf.angle(point)[1] for point in points]
        return points


def center_circle(pt1, pt2, pt3) -> np.ndarray:
        """三点求出圆心
        Reference: https://blog.csdn.net/weixin_35757704/article/details/113800911
        """
        x1, y1 = pt1
        x2, y2 = pt2
        x3, y3 = pt3
        a = x1 - x2
        b = y1 - y2
        c = x1 - x3
        d = y1 - y3
        a1 = ((x1 * x1 - x2 * x2) + (y1 * y1 - y2 * y2)) / 2.0
        a2 = ((x1 * x1 - x3 * x3) + (y1 * y1 - y3 * y3)) / 2.0
        theta = b * c - a * d
        if abs(theta) < 1e-7:
            raise RuntimeError('There should be three different x & y !')
        x0 = (b * a2 - d * a1) / theta
        y0 = (c * a1 - a * a2) / theta
        r = np.sqrt(pow((x1 - x0), 2) + pow((y1 - y0), 2))
        return np.array([x0, y0, r])