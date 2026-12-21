# encoding: utf-8
import numpy as np
from serial import Serial
import time

from collections import deque

import logging
logger = logging.getLogger(__name__)

import ps.configure as CONFIG
from ps.communication.comm_intf import CommManager
from ps.communication.ps_comm import *
from ps.window_ctl import WindowCtl
from main_manager import MasterManager, MasterFunctions, RemoteControl

last_barcode = []
my_barcode = []

#fifth
redLower = np.array([156, 170, 175]) #设定红色阈值，HSV空间
redUpper = np.array([180, 190, 195])
blueLower = np.array([100, 250, 130])
blueUpper = np.array([110, 255, 140])
greenLower = np.array([70, 200, 130])
greenUpper = np.array([100, 255, 170])
mybuffer = 64  #初始化追踪点的列表
pts = deque(maxlen=mybuffer)


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    
    logger.debug("正在启动主程序...")

    dbg_manager = None
    logger.debug("Initalizing DebugInterface...")
    dbg_manager = WindowCtl(CONFIG.KEY_BINDS)
    dbg_manager.start()

    # 允许串口改变状态
    if CONFIG.SERIAL_SWITCH:
        logger.debug("正在启动串口...")
        serial = Serial('/dev/ttyS0', 115200)
        comm_manager = CommManager(serial, 128)
        comm_manager.start()
    else:
        comm_manager = None

    if CONFIG.REMOTE_CONTROL: # 遥控模式
        logger.debug("以遥控模式启动...")

        RemoteControl(comm_manager)

    else: # 任务模式
        # 主管理对象
        logger.debug("正在启动...")

        with MasterManager(dbg_manager, comm_manager,
                        first_state=MasterFunctions.NOP) as master:
            # 初始化完毕
            logger.debug("开始执行...")
            while True:
                master.iteration()