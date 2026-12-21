from typing import Optional
from threading import Thread, Lock
from logging import getLogger
logger = getLogger(__name__)

from serial import Serial

import ps.communication.ps_comm as ps_comm

class CommManager:
    def __init__(self, _serial: Serial, max_recv):
        """初始化通信管理器
        """
        # _serial.inter_byte_timeout = 1 / (_serial.baudrate / 8) # 空闲中断
        _serial.timeout = 1 / (_serial.baudrate / 8) # 模拟空闲中断
        self.__max_recv = max_recv
        self.__recv = bytes()
        self.__serial = _serial
        self.__rx_pkg = None
        self.__rx_mtx = Lock()
        self.__loop_flag = True
        self.__ps_comm = ps_comm.PsComm()
        self.thread = Thread(target=self.__collect_loop)

        self.__is_loading = False # 正在读取数据帧

    def start(self):
        self.thread.start()
    
    def stop(self):
        self.__loop_flag = False
        self.thread.join()
        self.__serial.close()

    def write(self, addr: ps_comm.PackageType, data: list | bytes):
        buffer = self.__ps_comm.encode(addr, data)
        self.__serial.write(buffer)

    def read(self) -> Optional[tuple[ps_comm.PackageType, tuple]]:
        with self.__rx_mtx as lck:
            if self.__rx_pkg:
                ret = self.__rx_pkg
                self.__rx_pkg = None
                return ret
            else:
                return None

    def __collect_loop(self):
        while self.__loop_flag:
            recv = self.__serial.read(self.__max_recv)
            if len(recv) == 0 and len(self.__recv) > 0: # 空闲中断
                ret = self.__ps_comm.decode(self.__recv)
                if ret is not None: # 有才保存
                    with self.__rx_mtx as lck:
                        self.__rx_pkg = ret
                self.__recv = bytes()
            else:
                self.__recv += recv # 未空闲，继续接收


    # def __collect_loop(self):
    #     buffer = bytearray()
    #     shift = 0 # 开始符的位置
    #     while self.__loop_flag:
    #         buffer += self.__iolike.read()
    #         # 查找开始符号
    #         while (   self.__is_loading != False
    #                and (    shift < len(buffer)
    #                     and buffer[shift] != SLFProtocol.FRAME_START)):
    #             shift += 1
    #         self.__is_loading = True
    #         # 如果长度达标就开始解包
    #         if len(buffer) - shift >= SLFProtocol.FRAME_LENGTH:
    #             self.__decode(buffer[shift:])
    #             buffer = buffer[shift+SLFProtocol.FRAME_LENGTH:]
    #             shift = 0
                
if __name__ == "__main__":
    write_ = lambda addr, data: print(f"接收到{addr}:{data}")
    
    print("开始调试串口...")
    portX = '/dev/ttyS0'
    bps = 115200
    serial = Serial(portX, bps)
    comm = CommManager(serial, 128)
    comm.start()

    while True:
        ret = comm.read()