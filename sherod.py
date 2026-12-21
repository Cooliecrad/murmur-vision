import cv2
import numpy as np


def nothing(x):
    pass


# 修正1：加强错误处理的图像加载
try:
    image = cv2.imread("ring_test.jpg")
    if image is None:
        raise FileNotFoundError
except Exception as e:
    print(f"错误：{str(e)}")
    exit()

# 修正2：转换颜色空间前验证图像数据
if len(image.shape) < 3:
    print("错误：图像不是彩色格式！")
    exit()

hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

# 修正3：窗口尺寸控制
cv2.namedWindow('mask', cv2.WINDOW_NORMAL)
cv2.resizeWindow('mask', 800, 600)

# 修正4：设置合理的滑动条初始值
cv2.createTrackbar('H_low', 'mask', 20, 180, nothing)
cv2.createTrackbar('H_high', 'mask', 30, 180, nothing)
cv2.createTrackbar('S_low', 'mask', 100, 255, nothing)
cv2.createTrackbar('S_high', 'mask', 200, 255, nothing)  # 降低初始上限
cv2.createTrackbar('V_low', 'mask', 100, 255, nothing)
cv2.createTrackbar('V_high', 'mask', 200, 255, nothing)

# 修正5：添加实时参数打印
print("调试提示：")
print("1. 使用方向键微调数值")
print("2. 按ESC退出")

while True:
    # 获取滑动条值
    h_low = cv2.getTrackbarPos('H_low', 'mask')
    h_high = cv2.getTrackbarPos('H_high', 'mask')
    s_low = cv2.getTrackbarPos('S_low', 'mask')
    s_high = cv2.getTrackbarPos('S_high', 'mask')
    v_low = cv2.getTrackbarPos('V_low', 'mask')
    v_high = cv2.getTrackbarPos('V_high', 'mask')

    # 阈值有效性检查
    if h_low >= h_high:
        cv2.setTrackbarPos('H_high', 'mask', h_low + 1)
        continue

    lower = np.array([h_low, s_low, v_low])
    upper = np.array([h_high, s_high, v_high])

    mask = cv2.inRange(hsv, lower, upper)

    # 显示优化：添加缩放显示
    resized_mask = cv2.resize(mask, (800, 600))
    cv2.imshow('mask', resized_mask)

    key = cv2.waitKey(1)
    if key == 27:  # ESC退出
        break
    elif key in [81, 82, 83, 84]:  # 方向键微调
        step = 1 if key in [82, 83] else -1  # 上下键
        if key in [81, 83]:  # 左右键
            cv2.setTrackbarPos('H_low' if key == 81 else 'H_high', 'mask',
                               cv2.getTrackbarPos('H_low' if key == 81 else 'H_high', 'mask') + step)

cv2.destroyAllWindows()