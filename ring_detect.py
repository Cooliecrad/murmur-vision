from typing import Callable

import numpy as np
import cv2

import ps.configure as CONFIG
from ps.colors import ColorDefine
import ps.colors
from ps.predict import DynamicSizePredict
import ps.ring_detect

"""
色环识别实现，参数在这里调整
"""

def ring_detect_factory() -> Callable[[cv2.typing.MatLike, cv2.typing.MatLike], None | cv2.typing.Point2i]:
    # 构造霍特圆变换函数
    HoughCircles = lambda frame, minr, maxr: cv2.HoughCircles(frame, cv2.HOUGH_GRADIENT, 1, 100,
                                                              param2=60, minRadius=minr, maxRadius=maxr)
    # 构造预处理函数
    def preprocess(gray_frame, indicator):
        gray_frame = cv2.GaussianBlur(gray_frame, (7, 7), 0)  # 高斯模糊
        gray_frame = cv2.medianBlur(gray_frame, 3)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3,3))
        thinned = gray_frame.copy()
        for _ in range(3):  # 根据实际需要调整迭代次数
            thinned = cv2.erode(thinned, kernel, iterations=1)

        return thinned
    
    # 构造预测圆对象
    predict = DynamicSizePredict(np.array([0, 0]), np.array(CONFIG.HUNG_RES), np.array([150, 150]))

    # 构造查找圆函数    
    def find_c(frame, indicator, min_radius, max_radius):
        return ps.ring_detect.find_circle(frame, indicator, HoughCircles,
                                          preprocess, min_radius, max_radius)
    # 构造检测函数
    return lambda f, i: ps.ring_detect.find_circle_pred(f, i, predict, find_c)

if __name__ == "__main__":
    detect = ring_detect_factory()
    img = cv2.imread("ring_test.jpg")
    indi = img.copy()
    color = ColorDefine.GREEN
    filtered = ps.colors.filiter_color(img, CONFIG.RING_RANGES[color])
    filtered = cv2.cvtColor(filtered, cv2.COLOR_BGR2GRAY)
    raw = filtered.copy()
    point = detect(filtered, indi)
    print(point)
    cv2.imshow("raw", raw)
    cv2.imshow("result", indi)
    cv2.waitKey(0)