import logging
import time
logger = logging.getLogger(__name__)
# logger.setLevel(logging.INFO)

import cv2
import numpy as np

import ps.configure as CONFIG
from ps.configure import MasterFunctions
from ps.window_ctl import WindowCtl
from ps.communication.comm_intf import *
from ps.communication.ps_comm import PackageType
import ps.coordinate as v2d
import boot_manager as boot_manager
import ps.colors
from ps.colors import ColorDefine
from hud import HUD
from ps.detect import Detect
import ring_detect
import item_detect
import qr_code
import line_detect
from item_monitor2 import ItemMonitor
import pcode.pyclient

class MasterManager:
    def __init__(self, dbg_manager: WindowCtl, comm_manager: CommManager, *,
                 cfg_filename: str = "config.json",
                 first_state: MasterFunctions = MasterFunctions.SCAN_QR) -> None:

        # 串口接收到数据包（请求）后，做出的响应
        self.__function_binds = {
            PackageType.IDLE_REQ: lambda data: MasterFunctions.NOP,
            PackageType.SCANQR_REQ: lambda data: MasterFunctions.SCAN_QR,
            PackageType.ITEM_DETECT_REQ: self.__item_color_unpak,   
            PackageType.RING_POS_REQ: lambda data: MasterFunctions.RING_POS_DETECT,
            PackageType.POS_DETECT_REQ: self.__pos_detect_unpak,
        }
        self.__functions = {
            MasterFunctions.NOP:                self.nop,
            MasterFunctions.SCAN_QR:            self.scan_qr,
            MasterFunctions.ITEM_DETECT:       self.item_color_detect,
            MasterFunctions.POS_DETECT: self.pos_detect,
            MasterFunctions.RING_POS_DETECT:    self.ring_pos_fusion,   
            MasterFunctions.TRANSFORM_CHECK:    self.transform_check,
            MasterFunctions.CANNY_TEST:         self.filiter_test,
        }
        # 绑定物体识别的函数
        CONFIG.KEY_BINDS.update({
            '1': lambda : self.__item_color_unpak([1]),
            '2': lambda : self.__item_color_unpak([2]),
            '3': lambda : self.__item_color_unpak([3]),
            '4': lambda : MasterFunctions.RING_POS_DETECT,
            '7': lambda : self.__pos_detect_unpak([0]),
            '8': lambda : self.__pos_detect_unpak([1]),
        })

        self.__dbg = dbg_manager
        # 添加两个窗口
        dbg_manager.add_window("RAW", [1920, 1080])
        dbg_manager.add_window("RESULT", [1920, 1080])
        self.__comm = comm_manager

        self.__config = boot_manager.RuntimeConfig(cfg_filename)

        # 摄像头对象和管理器
        self.__videos = self.__config.camera_boot(self.__show_raw,
                                                  self.__delete_raw)

        # 摄像头变换对象
        self.__crd_tf = self.__config.crd_transform_init(self.__read_raw_point)
        self.__pos_detect_index = 0
        # self.__dbg.keybinds.update(self.__crd_tf.keybinds())

        # 经过透视变换之后的准星位置
        self.__hitmarker_pos = self.__crd_tf.transform(np.array([CONFIG.HUNG_RES[0]/2-CONFIG.HUNG_CENTER_SHIFT[0], CONFIG.HUNG_RES[1]/2-CONFIG.HUNG_CENTER_SHIFT[1]]))

        # 状态机对象，现在其实只有switch-case的作用2333
        self.__state = first_state
        self.__last_state = first_state
        
        # 检测器
        self.__item_detect = item_detect.ItemDetect()
        self.__scanned = False # 标志位：单次识别物体，只记录一次时间
        
        # 检测器
        self.__ring_detect = ring_detect.ring_detect_factory()
        self.__tgt_color = ColorDefine.NONE
        # 圆盘变换对象
        # self.__item_motion = self.__config.item_motion_init(self.__read_raw_point)
        self.__item_monitor = ItemMonitor(
            [ColorDefine.RED, ColorDefine.BLUE, ColorDefine.GREEN], 3, 0.5, 4.5
        )

        # 计算FPS
        if CONFIG.FPS_OUTPUT:
            self.__frame_count = 0
            self.__last_fps_count_time = time.time_ns()
            self.__fps = 0

    def __show_raw(self, frame):
        self.__dbg.refresh("RAW", frame)
    
    def __delete_raw(self):
        self.__dbg.remove("RAW")
    
    def __read_raw_point(self):
        def show():
            frame = self.__videos.read(CONFIG.HUNGSCANNER)
            cv2.line(frame, (0, 20), (2048, 20), (0, 255, 0))
            return frame
        
        self.__dbg.add_window("RAW", CONFIG.HUNG_RES)
        return self.__dbg.read_confirm_point("RAW", show)
    
    def __show_result(self, frame):
        self.__dbg.refresh("RESULT", frame)

    def __delete_result(self):
        self.__dbg.remove("RESULT")

    def iteration(self):
        # 检测状态是否受按键改变
        if CONFIG.KEYBOARD_SWITCH:
            state = self.__dbg.keybind_result()
            if state is not None and state != self.__last_state:
                logger.debug(f"按键改变状态: {state}")
                self.__last_state = self.__state
                self.__state = state
        
        # 检测状态是否受外部改变
        if CONFIG.SERIAL_SWITCH:
            ret = self.__comm.read()
            if ret is not None and ret[0] != self.__last_state:
                ret = self.__function_binds[ret[0]](ret[1])
                logger.debug(f"串口改变状态: {ret}")
                self.__last_state = self.__state
                self.__state = ret

        # 执行动作，检测动作是否改变状态
        state = self.__functions[self.__state]()
        if state is not None:
            self.__last_state = self.__state
            self.__state = state
        
        # 计算FPS
        if CONFIG.FPS_OUTPUT:
            self.__frame_count += 1
            if self.__frame_count == 10:
                self.__frame_count = 0
                cur_time = time.time_ns()
                if self.__state != MasterFunctions.NOP:
                    self.__fps = 1e10/(cur_time-self.__last_fps_count_time)
                    logger.debug(f"Current FPS = {self.__fps}")
                    self.__last_fps_count_time = cur_time
 

    @property
    def state(self) -> MasterFunctions:
        return self.__state

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.__videos.release()

    def nop(self):
        self.__videos.stop()
        return MasterFunctions.NOP

    def scan_qr(self):
        # 1, 2, 3 | 1, 3, 2 | 2, 1, 3 | 2, 3, 1 | 3, 1, 2 | 3, 2, 1
        numbers = None
        if CONFIG.FAKE_SCAN_QR is False:
            frame = self.__videos.read(CONFIG.QRSCANNER)
            indicator = frame.copy()

            numbers = qr_code.scan(frame, indicator)
        else:
            numbers = [1, 2, 3, 3, 2, 1]

        if numbers is not None:
            self.__comm.write(PackageType.SCANQR, numbers)
            time.sleep(0.03)

        # self.__dbg.refresh("RAW", frame)
        # self.__dbg.refresh("RESULT", indicator)

    def __item_color_unpak(self, data):
        self.__tgt_color = ColorDefine(data[0])
        if self.__tgt_color is ColorDefine.NONE: # 这个请求是要求重新计算时间
            logger.debug("清空颜色检测计时器")
            self.__scanned = False
            self.__item_monitor.clear()
            return MasterFunctions.NOP

        logger.debug(f"设定检测颜色: {self.__tgt_color}")
        return MasterFunctions.ITEM_DETECT

    def item_color_detect(self):
        frame = self.__videos.read(CONFIG.HUNGSCANNER)
        indicator = frame.copy()

        for x in range(2):
            self.__videos.read(CONFIG.HUNGSCANNER)

        # 检测颜色，更新数据
        lower, upper = CONFIG.ITEM_DETECT_RANGE
        image = frame[lower[1]: upper[1], lower[0]: upper[0]]
        cv2.rectangle(frame, lower, upper, (0, 255, 0), 1)
        if self.__scanned is False:
            color = item_detect.ItemDetect.detect_color(image)
            if color != ColorDefine.NONE:
                self.__item_monitor.write(color)
                logger.debug(f"识别出正下方颜色: {color}")
                self.__scanned = True

        if self.__tgt_color is not ColorDefine.NONE: # 没请求就不要预测颜色
            pos = self.__item_monitor.read(self.__tgt_color)
            if pos != -1:
                logger.debug(f"目标颜色{self.__tgt_color}，预测位置{pos}")
                self.__comm.write(PackageType.ITEM_DETECT, [self.__tgt_color.value, pos])
        self.__dbg.refresh("RAW", frame)
        self.__dbg.refresh("RESULT", indicator)

    def ring_pos_fusion(self):
        COLOR_NUM = 3
        COLOR_SHIFT = 1

        # 预读取
        for x in range(2):
            self.__videos.read(CONFIG.HUNGSCANNER)
        result = [None for x in range(COLOR_NUM)]
        flag = 0x0 # 按位标志是否识别完毕

        if CONFIG.FAKE_RING_POS:
            result = [[-15, -200], [-15, 0], [-15, 200]]
            flag = 0x07
            time.sleep(0.033) # 模拟帧率

        while flag != 0x7:
            frame = self.__videos.read(CONFIG.HUNGSCANNER)
            indicator = frame.copy()

            for index in range(COLOR_NUM):
                if (flag & (0b1<<index) == 0):
                    # 选择颜色、过滤颜色、检测色环
                    color = ColorDefine(COLOR_SHIFT+index)
                    filtered = ps.colors.filiter_color(frame,
                                                       CONFIG.RING_RANGES[color])
                    filtered = cv2.cvtColor(filtered, cv2.COLOR_BGR2GRAY)
                    circle: np.ndarray = self.__ring_detect(filtered, indicator)
                    # 变换色环、保存数据
                    if circle is not None:
                        point = circle[0:2]
                        point = self.__crd_tf.transform(point)
                        # 采用准星坐标系
                        point -= self.__hitmarker_pos
                        point = [int(-point[1]), int(-point[0])]
                        logger.debug(f"识别出 [{color}]: {circle}/{point}")
                        result[index] = point
                        flag |= (0x1 << index)
            # 当前帧的反馈
            self.__dbg.refresh("RAW", filtered)
            self.__dbg.refresh("RESULT", indicator)
        # 转换数据
        result = [x for point in result for x in point]
        self.__comm.write(PackageType.RING_POS, result)
        # 如果不是测试模式，直接退出
        return None if CONFIG.VISION_TEST_MODE else MasterFunctions.NOP

    def canny_test(self):
        frame = self.__videos.read(CONFIG.HUNGSCANNER)
        self.__dbg.show(frame.copy())
        frame = cv2.GaussianBlur(frame, (3, 3), 3)
        frame = cv2.Canny(frame, 50, 100)
        self.__dbg.show_result(frame)

    def filiter_test(self):
        frame = self.__videos.read(CONFIG.HUNGSCANNER)
        self.__dbg.show(frame.copy())
        frame = Detect.filiter_color(frame, CONFIG.RING_RANGES[ColorDefine.BLUE])
        # frame = cv2.Canny(frame, 50, 100)
        self.__dbg.show_result(frame)
    
    def __pos_detect_unpak(self, data):
        """解包POS_DETECT请求的位置"""
        self.__pos_detect_index = data[0]
        logger.debug(f"接收到位置检测请求，点位{data[0]}")
        return MasterFunctions.POS_DETECT

    def pos_detect(self):
        # 预读取
        for x in range(2):
            self.__videos.read(CONFIG.HUNGSCANNER)

        frame = self.__videos.read(CONFIG.HUNGSCANNER)
        indicator = frame.copy()
        flag = False # 识别成功
        # 检测色环
        filtered = ps.colors.filiter_color(frame, CONFIG.RING_RANGES[ColorDefine.GREEN])
        filtered = cv2.cvtColor(filtered, cv2.COLOR_BGR2GRAY)
        ring = self.__ring_detect(filtered, indicator)
        deg = 0
        ring_pos = None
        # 以色环为依据检测直线
        if ring is not None:
            ring_pos = self.__crd_tf.transform(ring[0:2])
            ring_pos = self.__crd_tf.shift(ring_pos, self.__pos_detect_index)
            # 转化坐标系
            ring_pos = [-ring_pos[1], -ring_pos[0]]
            
            # lower = np.array([120, ring[1]])
            # upper = np.array([1160, ring[1]+200])
            # frame = frame[lower[1]: upper[1], lower[0]: upper[0]]
            # cut_indi = indicator[lower[1]: upper[1], lower[0]: upper[0]]
            # deg = line_detect.line_detect(frame, cut_indi, 1, 250)
            deg = 0
            if deg is not None:
                logger.debug(f"检测出色环位置{ring_pos}，车身角度{deg}°")
                self.__comm.write(PackageType.POS_DETECT,
                                  [deg, ring_pos[0], ring_pos[1]])
                flag = True

        self.__dbg.refresh("RAW", filtered)
        self.__dbg.refresh("RESULT", indicator)

        return None\
            if CONFIG.VISION_TEST_MODE or flag is False\
          else MasterFunctions.NOP

    def transform_check(self):
        frame = self.__videos.read(CONFIG.HUNGSCANNER)
        self.__dbg.show(frame.copy())
        self.__dbg.show_result(frame)

    # def straighten_aux(self):
    #     if cam_status != CameraState.Front:
    #         cam_status = CameraState.Front
    #         cam_obj.ready_camera()
    #     ret_edge, initial_image = cam_obj.get_camera()
    #     if ret_edge:
    #         #initial_image = initial_image[0:720,500:750]
    #         #left_edge = initial_image[0:720,0:1]
    #         #right_edge = initial_image[0:720,249:250]
    #         initial_image = initial_image[0:720,500:750]
    #         left_edge = initial_image[0:720,0:1]
    #         right_edge = initial_image[0:720,249:250]
    #         image_gray = cv2.cvtColor(initial_image, cv2.COLOR_BGR2GRAY)
    #         left_gray = cv2.cvtColor(left_edge, cv2.COLOR_BGR2GRAY)
    #         right_gray = cv2.cvtColor(right_edge, cv2.COLOR_BGR2GRAY)
    #         ret1, binary1 = cv2.threshold(image_gray,150,255,cv2.THRESH_BINARY)
    #         ret2, binary2 = cv2.threshold(left_gray,150,255,cv2.THRESH_BINARY)
    #         ret3, binary3 = cv2.threshold(right_gray,150,255,cv2.THRESH_BINARY)
    #         cv2.imshow('binary1',binary1)
    #         k = cv2.waitKey(2)
    #         #print(binary2)
    #         # try:
    #         #     #print("trying")
    #         #     leftnum = 0
    #         #     rightnum = 0
    #         #     for point in binary2:
    #         #         if point == 0:
    #         #             print(leftnum)
    #         #             break
    #         #         else:
    #         #             leftnum+=1
    #         #     for point in binary3:
    #         #         if point == 0:
    #         #             print(rightnum)
    #         #             break
    #         #         else:
    #         #             rightnum+=1
    #         #     slop = (leftnum-rightnum)*4
    #         #     #distan = (leftnum+rightnum)/2
    #         #     distan = (leftnum+rightnum)/2
    #         #     slop = int(slop)
    #         #     distan = int(distan)
    #         #     slop  = str(slop).zfill(5)
    #         #     distan  = str(distan).zfill(4)
    #         #     serial.write(('L' + 'l' + str(slop) + str(distan) + 'E').encode("GBK"))
    #         #     serial.write(('L' + 'l' + str(slop) + str(distan) + 'E').encode("GBK"))
    #         #     serial.write(('L' + 'l' + str(slop) + str(distan) + 'E').encode("GBK"))
    #         #     print(slop)
    #         #     print(distan)
                
                
    #         # except:
    #         #     pass

    # def item_pos_detect(self):
    #     if cam_status != CameraState.Front:
    #         cam_status = CameraState.Front
    #         cam_obj.ready_camera()
    #     ret_location, frame_location = cam_obj.get_camera()
    #     if ret_location:
    #         hsv = cv2.cvtColor(frame_location, cv2.COLOR_BGR2HSV)   #转到HSV空间
    #         mask1 = cv2.inRange(hsv, redLower, redUpper)  #根据阈值构建掩膜
    #         mask2 = cv2.inRange(hsv, blueLower, blueUpper)
    #         mask3 = cv2.inRange(hsv, greenLower, greenUpper)
    #         mask1 = cv2.erode(mask1, None, iterations=2)  #腐蚀操作
    #         mask2 = cv2.erode(mask2, None, iterations=2)
    #         mask3 = cv2.erode(mask3, None, iterations=2)
    #         mask1 = cv2.dilate(mask1, None, iterations=2)
    #         mask2 = cv2.dilate(mask2, None, iterations=2)
    #         mask3 = cv2.dilate(mask3, None, iterations=2)
    #         cnts1 = cv2.findContours(mask1.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]  #轮廓检测
    #         cnts2 = cv2.findContours(mask2.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
    #         cnts3 = cv2.findContours(mask3.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
    #         center = None  #初始化轮廓质心
    #         if len(cnts1) > 0:
    #             c = max(cnts1, key = cv2.contourArea) #找到面积最大的轮廓
    #             ((red_x, red_y), radius) = cv2.minEnclosingCircle(c)  #确定面积最大的轮廓的外接圆
    #             M = cv2.moments(c)  #计算轮廓的矩
    #             cv2.circle(frame_location, (int(red_x), int(red_y)), int(radius), (0, 255, 255), 2)  #计算质心
    #             cv2.circle(frame_location, center, 5, (0, 0, 255), -1)
    #             red_x = int(red_x)
    #             red_y = int(red_y)
    #             red_x = str(red_x).zfill(4)
    #             red_y = str(red_y).zfill(4)
    #             serial.write(('R' + str(red_x) + '+' +str(red_y) + 'D').encode("GBK"))
    #             serial.write(('R' + str(red_x) + '+' +str(red_y) + 'D').encode("GBK"))
    #             serial.write(('R' + str(red_x) + '+' +str(red_y) + 'D').encode("GBK"))
    #             print('red',str(red_x),str(red_y))
                
    #         if len(cnts2) > 0:
    #             c = max(cnts2, key = cv2.contourArea)
    #             ((blue_x, blue_y), radius) = cv2.minEnclosingCircle(c)
    #             M = cv2.moments(c)
    #             cv2.circle(frame_location, (int(blue_x), int(blue_y)), int(radius), (0, 0, 255), 2)
    #             cv2.circle(frame_location, center, 5, (255, 0, 0), -1)
    #             blue_x = int(blue_x)
    #             blue_y = int(blue_y)
    #             blue_x = str(blue_x).zfill(4)
    #             blue_y = str(blue_y).zfill(4)
    #             serial.write(('B' + str(blue_x) + '+' +str(blue_y) + 'E').encode("GBK"))
    #             serial.write(('B' + str(blue_x) + '+' +str(blue_y) + 'E').encode("GBK"))
    #             serial.write(('B' + str(blue_x) + '+' +str(blue_y) + 'E').encode("GBK"))
    #             print('blue',str(blue_x),str(blue_y))
    #         if len(cnts3) > 0:
    #             c = max(cnts3, key = cv2.contourArea)
    #             ((green_x, green_y), radius) = cv2.minEnclosingCircle(c)
    #             M = cv2.moments(c)
    #             cv2.circle(frame_location, (int(green_x), int(green_y)), int(radius), (255, 0, 0), 2)
    #             cv2.circle(frame_location, center, 5, (0, 255, 0), -1)
    #             green_x = int(green_x)
    #             green_y = int(green_y)
    #             green_x = str(green_x).zfill(4)
    #             green_y = str(green_y).zfill(4)
    #             serial.write(('G' + str(green_x) + '+' + str(green_y) + 'N').encode("GBK"))
    #             serial.write(('G' + str(green_x) + '+' + str(green_y) + 'N').encode("GBK"))
    #             serial.write(('G' + str(green_x) + '+' + str(green_y) + 'N').encode("GBK"))
    #             print('green:',str(green_x),str(green_y))
    #         cv2.imshow('Frame', frame_location)

    # def angle_detect():
    #     if cam_status != CameraState.Front:
    #         cam_status = CameraState.Front
    #         cam_obj.ready_camera()
    #     ret_location, frame_location = cam_obj.get_camera()
    #     cv2.imshow('frame',frame_location)
    #     k = cv2.waitKey(2)

class RemoteControl:
    def __init__(self, comm_manager: CommManager):
        client = pcode.pyclient.Client("pcode/libclient.so")
        logger.info(f"读取程序文档中...\n\n{client.help()}")
        while True:
            user = input().encode('utf-8')
            ret = client.parse(user)
            if ret is None:
                logger.info(f"Invalid input {user}")
            else:
                comm_manager.write(PackageType.RC, ret)