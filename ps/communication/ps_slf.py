"""Ptil0psis's Static Length Frame Protocol - Python implement

透明传输层协议

0xA5    ADDR    DATA    CHECKSUM
Byte    Byte    8Byte   Byte

校验和计算规则：
CHECKSUM = ADDR + DATA[0...7]
"""

from logging import getLogger

logger = getLogger(__name__)


class SLFProtocol:
    FRAME_START = 0xA5
    FRAME_LENGTH = 11

    @staticmethod
    def checksum(data: bytearray) -> bool:
        """计算数据校验和
        """
        if data[0] != SLFProtocol.FRAME_START:
            logger.warning(f"帧开始符错误: {data[0]}")
            return False
        checksum = (data[1] + data[2] + data[3] + data[4] + data[5]\
                 +  data[6] + data[7] + data[8] + data[9])&0xFF
        if checksum != data[10]:
            logger.warning(f"帧校验和错误: 接收={checksum}，实际={data[10]}")
            return False

        return True

    @staticmethod
    def encode(buffer: bytearray):
        """编码数据，相当简单，填入帧开头符号计算校验和而已

        Args:
            buffer (bytearray): 和定长帧同样长度的数组，帧头和校验和位置不需要填入
        """
        buffer[0] = SLFProtocol.FRAME_START
        buffer[10] = (buffer[1] + buffer[2] + buffer[3] + buffer[4] + buffer[5]\
                   +  buffer[6] + buffer[7] + buffer[8] + buffer[9])&0xFF