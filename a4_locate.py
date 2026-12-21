import cv2
from cv2.typing import MatLike, Point2i
import numpy as np

from ps.window_ctl import WindowCtl

def order_points(pts):
    """将四个顶点按左上、右上、右下、左下顺序排列"""
    rect = np.zeros((4, 2), dtype=np.uint16)
    
    # 计算最小和最大坐标和
    s = pts.sum(axis=2)
    rect[0] = pts[np.argmin(s)]    # 左上角（最小和）
    rect[2] = pts[np.argmax(s)]    # 右下角（最大和）

    # 计算坐标差
    diff = np.diff(pts, axis=2)
    rect[1] = pts[np.argmin(diff)] # 右上角（最小差）
    rect[3] = pts[np.argmax(diff)] # 左下角（最大差）

    return rect

def detect_a4_corners(frame: MatLike, *,
                      raw: MatLike = None,
                      indicator: MatLike = None) -> list[Point2i]:
    # 灰度化和边缘检测
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, gray = cv2.threshold(gray, 120, 255, cv2.THRESH_BINARY)
    cv2.imshow("gray", gray)

    # 寻找轮廓
    cnts, hier = cv2.findContours(gray, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)[:5]
    if raw is not None:
        cv2.drawContours(raw, cnts, -1, (0, 255, 0), 3)

    # 寻找四边形轮廓
    screenCnt = None
    for c in cnts:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            screenCnt = order_points(approx)
            break

    # 绘制结果
    if screenCnt is not None:
        # 绘制顶点
        for index, point in enumerate(screenCnt):
            WindowCtl.put_text(indicator, str(index), point, color=(0, 255, 0))
            cv2.circle(indicator, point, 1, (0,255,0), -1)
        
    else:
        print("未检测到A4纸轮廓")

if __name__ == "__main__":
    # 使用示例：替换为你的图片路径
    image = cv2.imread("a4_locate.jpg")
    indi = image.copy()
    raw = np.zeros(shape=image.shape[0:2], dtype=np.uint8)
    detect_a4_corners(image, indicator=indi, raw=raw)
    # 显示结果
    cv2.imshow("result", indi)
    cv2.imshow("raw", raw)
    cv2.waitKey(0)