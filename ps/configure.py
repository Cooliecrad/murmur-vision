from enum import Enum
import numpy
from ps.colors import ColorDefine, ColorRange
from ps.communication.ps_comm import PackageType
from ps.transform.item_motion import ItemPosDefine

REMOTE_CONTROL = False # 以远程控制模式启动
VIDEO_RAW_OUTPUT = True # 输出界面
VIDEO_DEBUG_OUTPUT = True # 输出处理后信息的界面
VIDEO_RING_DRAW = True # 绘制所有的圆环
KEYBOARD_SWITCH = True # 允许键盘切换工作状态
SERIAL_SWITCH = True # 允许串口切换工作状态
FPS_OUTPUT = True # 计算帧率
#############
# 实验性内容 #
#############
FAKE_SCAN_QR = False # 扫码模拟
FAKE_RING_POS = False # 测试用圆环坐标
VISION_TEST_MODE = False # 视觉测试模式，单个任务不会退出，而是反复执行

QRSCANNER = "QRScanner" # 视频流的键
HUNGSCANNER = "HungScanner" # 视频流的键

HUNG_RES = [1900, 1080]
HUNG_CENTER_SHIFT = numpy.array([0, 0])
QR_RES = numpy.array([1280, 720])
SCAN_RANGE = [[0, 180], [1280, 540]] # 扫码的裁剪范围
# ITEM_DETECT_RANGE = [[600, 300], [900, 350]]  # 物品识别的裁剪范围
ITEM_DETECT_RANGE = [[1300, 200], [1600, 250]]  # 物品识别的裁剪范围

class MasterFunctions(Enum):
    """上位机系统状态 
    """
    NOP                 = 0 # 什么都不干
    SCAN_QR             = 1 # 检测二维码
    ITEM_DETECT        = 2 # 俯视检测物料颜色
    RING_POS_DETECT     = 3 # 检测色环位置
    POS_DETECT   = 4 # 检测色环角度
    StraightenAux       = 5 # 车道边缘辅助正姿
    ItemPosDetect       = 6 # 平视检测物料位置
    AngleDetect         = 7 # 检测转角
    TRANSFORM_CHECK     = 8 # 检测坐标映射关系
    CANNY_TEST          = 9 # 测试Canny函数效果
    CENTER_CHECK        = 10 # 测试准星

# 开启按键切换后，按下按键发送的数据 或者 产生的副作用
KEY_BINDS = {
    'q': lambda : MasterFunctions.SCAN_QR,
    'w': lambda : MasterFunctions.CANNY_TEST,
    'e': lambda : MasterFunctions.RING_POS_DETECT,
    't': lambda : MasterFunctions.CANNY_TEST,
}

ITEM_RANGES = {
    ColorDefine.RED: [
        ColorRange([170, 178, 102], [180, 255, 255]),
        ColorRange([0, 178, 102], [10, 255, 255])
    ],
    ColorDefine.GREEN: [
        ColorRange([61, 100, 40], [88, 255, 255])
    ],
    ColorDefine.BLUE: [
        ColorRange([100, 80, 80], [115, 255, 255])
    ]
}

RING_RANGES = {
    ColorDefine.RED: [
        ColorRange([170, 60, 60], [180, 255, 255]),
        ColorRange([0, 40, 80], [5, 255, 255])
    ],
    ColorDefine.GREEN: [
        ColorRange([24, 26, 36], [59, 225, 209])
    ],
    ColorDefine.BLUE: [
        ColorRange([104, 45, 50], [130, 255, 255])
    ]
}

# 物块认为一定可以夹住的阈值
ITEM_POS_LOWER = -1.5
ITEM_POS_UPPER = -0.3

# 物块对应的位置
ITEM_POS_ORDER = [
    ItemPosDefine.south, ItemPosDefine.west_north, ItemPosDefine.east_north
]

KEY_BINDS.update(RING_RANGES[ColorDefine.GREEN][0].keybinds())