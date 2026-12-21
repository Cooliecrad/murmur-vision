from typing import Callable, Optional
import time

import cv2
from cv2.typing import MatLike
import numpy as np

from ps.predict import PredictInterface

"""
色环识别的基本实现，用户需要自行绑定函数才能完全实现识别
"""

def find_circle(frame: MatLike, indicator: Optional[MatLike],
                HoughCircles: Callable[[MatLike, int, int], None | np.ndarray],
                preprocess: Callable[[MatLike, MatLike], MatLike],
                min_radius, max_radius) -> None | np.ndarray:
    """定位图片中所有的圆环

    Args:
        frame: 用来查找圆环的图像
        indicator: 用来绘制指示的图像
        HoughCircles: 绑定了参数的cv2.HoughCircles()函数，接收一个参数frame
        preprocess: 预处理函数，可以对原始图像进行滤波、过滤颜色

    Returns:
        np.array | None: 圆环数组 [x, y, r]
    """
    frame = preprocess(frame, indicator)
    circles = HoughCircles(frame, min_radius, max_radius)
    if circles is None:
        return None
    
    circles = circles[0]
    circles = np.int16(np.around(circles[:]))
    if indicator is not None:
        for circle in circles:
            cv2.circle(indicator, circle[0:2], circle[2], (0, 255, 0))
    
    return circles[0]

def find_circle_pred(frame: MatLike, indicator: Optional[MatLike], 
                     predict: PredictInterface,
                     find_circle: Callable[[MatLike, MatLike], None | np.ndarray]):
    """通过预测，定位图片中所有的圆环

    Args:
        frame: 用来查找圆环的图像
        indicator: 用来绘制指示的图像
        predict: 用来预测的对象
        find_circle: 查找圆环的函数 f(frame, indicator, min_r, max_r)

    Returns:
        np.array | None: 圆环数组 [x, y, r]
    """
    rect = predict.read()

    circle = None
    # 预测搜索
    if rect is not None:
        lower = rect[0: 2]
        upper = rect[2: 4]
        cut_frame = frame[lower[1]: upper[1], lower[0]: upper[0]]
        cut_indicator = indicator[rect[1]: rect[3], rect[0]: rect[2]]

        radius = (upper[0] - lower[0])/2 # 动态搜索范围
        circle = find_circle(cut_frame, cut_indicator,
                             int(radius), int(radius*1.2))
        if circle is not None:
            circle[0] += lower[0]
            circle[1] += lower[1]
        # 画个框
        cv2.rectangle(indicator, lower, upper, (0, 255, 0))
    
    # 预测失败: 全局搜索
    if circle is None:
       circle = find_circle(frame, indicator, min_radius = 40, max_radius = 150)

    if circle is not None:
        predict.write(circle)
        cv2.circle(indicator, circle[0:2], 2, (0, 255, 0), 2)
    else:
        predict.clear()
    
    return circle


if __name__ == "__main__":
    import colors
    from predict import DynamicSizePredict

    HoughCircles = lambda frame, minr, maxr: cv2.HoughCircles(frame, cv2.HOUGH_GRADIENT, 1, 100,
                                                              param2=50, minRadius=minr, maxRadius=maxr)
    def preprocess(gray_frame, indicator):
        gray_frame = cv2.GaussianBlur(gray_frame, (5, 5), 0)  # 高斯模糊
        # gray_frame = cv2.medianBlur(gray_frame, 3)
        return gray_frame
    predict = DynamicSizePredict(np.array([0, 0]), np.array([300, 400]), np.array([150, 150]))
    
    def find_c(frame, indicator, min_radius, max_radius):
        return find_circle(frame, indicator, HoughCircles, preprocess, min_radius, max_radius)

    while True:
        image = cv2.imread(f"./ps/res/ring{x}.jpg")
        start = time.time_ns()
        indicator = image.copy()
        lower = [45, 100, 50]
        upper = [65, 255, 255]
        crange = colors.ColorRange(lower, upper)
        image = colors.filiter_color(image, [crange])
        image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        find_circle_pred(image, indicator, predict, find_c)
        print(f"耗时:{(time.time_ns()-start)/1e6}ms")
        cv2.imshow("ring_detect.py", indicator)
        cv2.waitKey()