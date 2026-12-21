"""Ptil0psis's Communication Protocol - Python implement

通信协议

"""
from typing import Optional
from enum import Enum
import struct
from logging import getLogger
logger = getLogger(__name__)

class PackageType(Enum):
    # HEARTBEAT           = 0x00 # 通信心跳
    IDLE_REQ              = 0x81 # 请求视觉进入空闲状态
    # MOTION_CTL          = 0x01 # 速度和方向控制
    # MOTION_MODE         = 0x02 # 速控模式
    # SERVO_THRESHOLD     = 0x03 # 舵机阈值
    # SOUND_EFFECT        = 0x04 # 音效
    # LIGHT_EFFECT        = 0x05 # 灯效
    # BUTTON_INFO         = 0x06 # 按键
    # BATTERY_INFO        = 0x07 # 电池信息
    SCANQR              = 0x08 # 扫描二维码
    ITEM_DETECT         = 0x09 # 物品中心位置检测
    POS_DETECT          = 0x0A # 位姿误差
    RING_POS            = 0x0B # 圆环位置

    SCANQR_REQ          = 0x88 # 扫码请求
    ITEM_DETECT_REQ     = 0x89 # 物品位置检测请求
    POS_DETECT_REQ      = 0x8A # 位置校正请求
    RING_POS_REQ        = 0x8B # 圆环位置检测请求
    RC                  = 0x0C # Remote Control

# 不包括包头、地址、校验和
__PKG_FMT = {
    # PackageType.HEARTBEAT             : "=",
    PackageType.IDLE_REQ              : "=",
    # PackageType.MOTION_CTL            : "=fH",
    # PackageType.MOTION_MODE           : "=B",
    # PackageType.SERVO_THRESHOLD       : "=BH",
    # PackageType.SOUND_EFFECT          : "=B",
    # PackageType.LIGHT_EFFECT          : "=I",
    # PackageType.BUTTON_INFO           : "=H",
    # PackageType.BATTERY_INFO          : "=Bf",
    PackageType.SCANQR_REQ            : "=",
    PackageType.SCANQR                : "=BBBBBB",
    PackageType.ITEM_DETECT_REQ       : "=B",
    PackageType.ITEM_DETECT           : "=BB",
    PackageType.POS_DETECT_REQ        : "=B",
    PackageType.POS_DETECT            : "=fhh",
    PackageType.RING_POS_REQ          : "=",
    PackageType.RING_POS              : "=hhhhhh",
}

# 将解包格式绑定到Type
for tp, fmt in __PKG_FMT.items():
    tp.format = fmt

class PsComm:
    # https://docs.python.org/zh-cn/3.13/library/struct.html#examples
    def __init__(self, frame_start = 0xA5):
        self.__frame_start = frame_start

    def decode(self, data: bytearray) -> Optional[tuple[PackageType, tuple]]:
        """解码数据

        Args:
            data (bytearray): 原始数据
        """
        if self.frame_check(data):
            tp = PackageType(data[1])
            upk_data = struct.unpack_from(tp.format, data, 2)
            return tp, upk_data
        else:
            return None

    def encode(self, __type: PackageType, pak: list | bytes) -> bytearray:
        """编码数据

        Args:
            __type (PackageType): 数据类型
            pak (tuple): 原始数据，第一个参数是枚举类型(PackageType)

        Returns:
            bytearray: 编码后的数据
        """
        if __type == PackageType.RC: # 变长模式，pak只能是bytearray
            pkg_length = len(pak) + 3
            ret = bytearray(2)
            ret[0] = self.__frame_start # 包头
            ret[1] = __type.value # 地址
            ret.extend(pak) # 数据
            ret.append(self.checksum(ret, pkg_length-1)) # 校验和
            return ret

        else: # 定长类型的情况
            pkg_length = struct.calcsize(__type.format) + 3 # 包头、地址、数据、校验和
            ret = bytearray(pkg_length)
            ret[0] = self.__frame_start # 帧头
            ret[1] = __type.value # 地址
            struct.pack_into(__type.format, ret, 2, *pak) # 数据
            ret[pkg_length-1] = self.checksum(ret, pkg_length-1) # 校验和
            return ret

    def checksum(self, data: bytearray, length) -> int:
        """计算数据校验和，取值0~255
        """
        checksum = 0
        for x in range(length):
            checksum += data[x]
        return checksum & 0xFF

    def frame_check(self, data: bytearray) -> bool:
        """检验数据包

        Args:
            data (bytearray): 源数据

        Returns:
            bool: 数据是否有效
        """
        if data[0] != self.__frame_start:
            logger.warning(f"帧开始符错误：预期'{self.__frame_start}'，实际为'{data[0]}'")
            return False

        length = len(data)
        checksum = self.checksum(data[1:], length-2)
        if checksum != data[length-1]:
            logger.warning(f"帧校验和错误: 预期'{checksum}'，实际为'{data[length-1]}'")
            return False

        return True

if __name__ == "__main__":
    pc = PsComm()

    enc = pc.encode(PackageType.POS_DETECT, (1.23, 10, 120))
    dec = bytearray(enc)
    
    print(pc.decode(dec))