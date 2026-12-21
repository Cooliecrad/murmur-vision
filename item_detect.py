from typing import Optional

import cv2
from cv2.typing import MatLike, Point2i
import numpy as np

from ps.window_ctl import WindowCtl
import ps.coordinate as coordinate
from ps.colors import ColorDefine, ColorRange
import ps.configure as CONFIG

class ItemDetect():
    def __init__(self):
        pass

    @staticmethod
    def item_locate(frame: MatLike, center: Point2i, *,
                    raw: MatLike = None,
                    indicator: MatLike = None) -> dict[ColorDefine, float]:
        """定位图片中物品的位置欧拉角

        Returns:
            list[tuple[ColorDefine, float]]: 元素按照欧拉角升序排列，每个元素为：(颜色, 欧拉角)
                                             可能没有识别出物品，返回一个空列表
        """
        # 检测三个物品的几何中心
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        item_result = [ItemDetect.item_pos(hsv, cr, raw=raw, indicator=indicator)
                    for cr in CONFIG.ITEM_RANGES.values()]
        result = {}
        for index, color in enumerate(CONFIG.ITEM_RANGES):
            if item_result[index] is not None:
                result[color] = coordinate.normal_rotate_angle(item_result[index][1]-center)

        # 绘制结果
        if indicator is not None:
            cv2.circle(indicator, center, 3, (0, 255, 0), -1) # 旋转中心
            shift = 20
            for deg, color in result:
                WindowCtl.put_text(indicator, f"{color.name}:{deg}", (20, shift))
                shift += 50
        
        return result

    @staticmethod
    def ring_locate(frame: MatLike, *,
                    raw: MatLike = None,
                    indicator: MatLike = None) -> Optional[tuple[Point2i, list[ColorDefine]]]:
        """通过图片，定位转盘的旋转中心和物品的摆放相对顺序（顺时针）

        Returns:
            tuple[Point2i, list[ColorDefine]]: 第一个元素是旋转中心的坐标
                                               第二个元素是以极坐标升序排列
        """
        # 检测三个物品的几何中心
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        item_result = [ItemDetect.item_pos(hsv, cr, raw=raw, indicator=indicator)
                    for cr in CONFIG.ITEM_RANGES.values()]
        for item in item_result: # 排除识别失败的情况
            if item is None:
                return None

        # 检测三个几何中心的共圆的中心。以共圆中心为极坐标中心，求出三个物品的极坐标角度
        item_pos = np.float32([item[0] for item in item_result])
        center, radius = cv2.minEnclosingCircle(item_pos)
        center = np.float32(center)
        item_deg = [(color, coordinate.normal_rotate_angle(item_pos[index]-center))
                    for index, color in enumerate(CONFIG.ITEM_RANGES)]
        # 求出顺序
        result = [item[0] for item in sorted(item_deg, key=lambda item: item[1])]

        if indicator is not None:
            tmp_center = np.uint16(center)
            tmp_radius = int(radius)
            # 绘制共圆
            cv2.circle(indicator, tmp_center, tmp_radius, (0, 255,0), 1)
            cv2.circle(indicator, tmp_center, 3, (0, 255, 0), 1)
            # 绘制结果&角度
            for x in range(len(item_deg)):
                shift = np.uint16([item_result[x][1]*1.5, item_result[x][1]*1.5])
                WindowCtl.put_text(
                    indicator,
                    f"{item_deg[x][0].name}:{round(item_deg[x][1], 2)}",
                    item_result[x][0] - shift
                )

        return np.uint16(center), result

    @staticmethod
    def item_pos(hsv_frame: MatLike, color_ranges: list[ColorRange], *,
                 raw: MatLike = None, indicator: MatLike = None) -> Optional[tuple[Point2i, float]]:
        """纯色物品检测

        Args:
            hsv_frame (MatLike): hsv图像
            indicator (MatLike): 用来绘制指示
            color_ranges (list[ColorRange]): 颜色范围

        Returns:
            Optional[tuple[cv2.typing.Point2i, float]]: 识别出物品的位置和半径
        """
        shape = hsv_frame.shape[:2]
        mask = np.zeros(shape=shape, dtype=np.uint8)
        for color_range in color_ranges:
            _mask = cv2.inRange(hsv_frame,
                               color_range.lower,
                               color_range.upper)  #根据阈值构建掩膜
            cv2.bitwise_or(mask, _mask, mask)
        mask = cv2.erode(mask, None, iterations=2)  #腐蚀操作
        mask = cv2.dilate(mask, None, iterations=2)
        if raw is not None:# 绘制掩膜结果
            cv2.bitwise_or(raw, mask, raw)

        contours = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]  #轮廓检测
        if len(contours) > 0:
            c = max(contours, key = cv2.contourArea) #找到面积最大的轮廓
            (ret, radius) = cv2.minEnclosingCircle(c)  #确定面积最大的轮廓的外接圆
            ret = np.array(ret, dtype=np.uint16)

            if indicator is not None:
                shift =  np.array([radius*1.2, radius*1.2], dtype=np.uint16)
                cv2.rectangle(indicator, ret-shift, ret+shift, (0, 255, 0), 1) # 画个框
                cv2.circle(hsv_frame, ret, 1, (0, 255, 0), -1)
            
            return ret, radius
        return None

    @staticmethod
    def detect_color(frame: MatLike) -> ColorDefine:
        """获取最多成分的颜色

        Args:
            frame (_type_): BGR图像
        """
        hsv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        max_pixels = 0
        max_color = ColorDefine.NONE
        
        for color, hsv_list in CONFIG.ITEM_RANGES.items():
            piexls = 0
            for hsv_range in hsv_list:
                mask = cv2.inRange(hsv_img, hsv_range.lower, hsv_range.upper)
                binary = cv2.threshold(mask, 127, 255, cv2.THRESH_BINARY)[1]  # 在灰度图片中，像素值大于127的都变成255，[1]表示调用图像，也就是该函数第二个返回值
                binary = cv2.dilate(binary, None, iterations=2)  # 使用默认内核进行膨胀操作，操作两次，使缝隙变小，图像更连续
                binary = cv2.dilate(binary, None, iterations=2)  # 使用默认内核进行膨胀操作，操作两次，使缝隙变小，图像更连续
                cnts = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]  # 获取该函数倒数第二个返回值轮廓
                for c in cnts:
                    piexls += cv2.contourArea(c)  # 获取该颜色所有轮廓围成的面积的和

            if piexls > max_pixels:
                max_pixels = piexls
                max_color = color

        return max_color

if __name__ == "__main__":
    detect = ItemDetect()
    frame = cv2.imread("plate_test.jpg")
    indicator = frame.copy()
    raw = np.zeros(shape=indicator.shape[:2], dtype=np.uint8)
    print(detect.ring_locate(frame, raw=raw, indicator=indicator))
    cv2.imshow("result", indicator)
    cv2.imshow("raw", raw)
    cv2.waitKey(0)