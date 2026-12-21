from enum import Enum

import cv2
import numpy as np

import ps.param_scroll as param_scroll

class ColorDefine(Enum):
    NONE = 0
    RED = 1
    GREEN = 2
    BLUE = 3

class ColorRange(param_scroll.BaseParamScroll):
    __param_scroll__ = ["lower", "upper"]
    def __init__(self, lower, upper):
        super().__init__()
        self.lower = np.array(lower)
        self.upper = np.array(upper)

    def __len__(self):
        return 6

    def __getitem__(self, key):
        if key < 3:
            return self.lower[key]
        elif key < 6:
            return self.upper[key%3]
        else:
            raise IndexError()
    
    def __setitem__(self, key, value):
        if key < 3:
            self.lower[key] = value
        else:
            self.upper[key%3] = value

    def __str__(self):
        return str(list(self))

    

def __hsv_opencv_convert(hsv: tuple):
    """将标准的hsv数据转换成opencv使用的格式"""
    ret = np.zeros(shape=3, dtype=np.uint8)
    ret[0] = hsv[0]/2
    ret[1] = int(hsv[1]*2.55)
    ret[2] = int(hsv[2]*2.55)
    return ret

def __load_color_define(hsv_define: dict) -> dict:
    new_define = {}
    for color, colorRange_list in hsv_define.items():
        new_define[color] = []
        for colorRange in colorRange_list:
            new_define[color].append(ColorRange(
                __hsv_opencv_convert(colorRange.lower),
                __hsv_opencv_convert(colorRange.upper)
            ))
    return new_define

# def preprocess(self, frame, *, gaussin_blur, median_blur) -> cv2.typing.MatLike:
#     """降噪方法：原图->选定颜色->高斯模糊->灰度图->中值模糊

#     Args:
#         Gaussian_Blur: 高斯模糊参数
#         medianBlur: 中值滤波参数

#     Returns:
#         处理好图片的拷贝
#     """
#     gray_img = cv2.GaussianBlur(frame, gaussin_blur, 0)  # 高斯模糊
#     gray_img = cv2.medianBlur(gray_img, median_blur)
#     return gray_img

def filiter_color(rgb_frame: cv2.typing.MatLike,
                  color_ranges: list[ColorRange]) -> cv2.typing.MatLike:
    """过滤掉指定范围外的颜色
    
    Args:
        rgb_frame (MatLike): 要处理的图像
        indicator (Optional[MatLike]): 和rgb_frame相同大小的图片，用来绘制指示
        color_range (list[ColorRange]): 要保留的颜色
    Return:
        cv2.typing.MatLike: BGR image
    """
    height, width, _ = rgb_frame.shape
    hsv_img = cv2.cvtColor(rgb_frame, cv2.COLOR_BGR2HSV)
    mask = np.zeros(shape=(height, width), dtype=np.uint8)
    for crange in color_ranges:
        tmp_mask = cv2.inRange(hsv_img, crange.lower, crange.upper)
        np.bitwise_or(tmp_mask, mask, mask)
    
    return cv2.bitwise_and(rgb_frame, rgb_frame, mask=mask)

if __name__ == "__main__":
    image = cv2.imread("./ps/res/ring1.jpg")
    
    lower = [45, 40, 100]
    upper = [65, 255, 255]
    crange = ColorRange(lower, upper)
    image = filiter_color(image, [crange])
    cv2.imshow("Colors.py", image)
    cv2.waitKey()