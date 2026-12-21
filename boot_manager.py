from typing import Optional, Callable
import json
from logging import getLogger
logger = getLogger(__name__)

import cv2
import numpy as np

import ps.configure as CONFIG
import ps.video_ctl_low_fps as video_ctl
from ps.transform.perspective import CrdTransform
from ps.transform.item_motion import DiscTransform, ItemMotion

class BootException(Exception):
    def __init__(self, *args):
        super().__init__(*args)


class RuntimeConfig:
    VIDEO_TABLE_KEY = "CameraMap" # config.json中，视频流表的键
    CRD_TRANSFORM_TABLE_KEY = "CoordinateTransform"
    DISC_TRANSFORM_TABLE_KEY = "DiscTransform"
    ITEM_STOP_POINTS = "StopPoints"

    def __init__(self, filename):
        # 加载配置文件
        self.__config = {}
        try:
            with open(filename, "r", encoding='utf-8') as fp:
                self.__config = json.load(fp)
                logger.info("使用目前的配置")
        except FileNotFoundError:
            logger.info("无配置文件")

        self.__fp = open(filename, "w", encoding='utf-8')

    def save_config(self):
        json.dump(self.__config, self.__fp)
        self.__fp.seek(0)
        self.__fp.flush()
        logger.info(f"成功保存配置文件到: {self.__fp.name}")

    @property
    def video_map(self) -> dict:
        return self.__config[RuntimeConfig.VIDEO_TABLE_KEY]

    def camera_boot(self, show: Callable[[cv2.typing.MatLike], None],
                    delete_show: Callable) -> video_ctl.VideoCtl:
        """启动程序：初始化并设定正确的摄像头映射

        Args:
            show : 用来显示界面的窗口，支持show方法
            delete_show: 用来删除窗口的方法

        Return: QR摄像头, Hung摄像头, 摄像头状态机
        """
        # 无配置：强制用户进行配置
        cam_map: dict = self.__config.get(RuntimeConfig.VIDEO_TABLE_KEY)
        if cam_map is None:
            logger.info("未找到摄像头配置，重新配置摄像头")
            print(f"请输入{CONFIG.QRSCANNER}或者{CONFIG.HUNGSCANNER}来确认视频流")
            videoIDs = video_ctl.get_devices(10)
            logger.info(f"查找到视频流 {videoIDs}，准备进行确认")
            cam_map = video_ctl.confirm_devices(videoIDs, show, delete_show)
            self.__config[RuntimeConfig.VIDEO_TABLE_KEY] = cam_map

        videoCtl = video_ctl.VideoCtl()
        # 加载扫码摄像头
        video = cv2.VideoCapture(cam_map.get(CONFIG.QRSCANNER))
        ret = True # 检测是否存在设置失败
        ret &= video.set(cv2.CAP_PROP_FPS, 30)
        ret &= video.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG.QR_RES[0])
        ret &= video.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG.QR_RES[1])
        ret &= video.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
        ret &= video.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if ret is False:
            logger.warning(f"摄像头{CONFIG.QRSCANNER}参数设置存在失败")
        videoCtl.add_video(video, CONFIG.QRSCANNER)

        # 加载夹爪摄像头
        video = cv2.VideoCapture(cam_map.get(CONFIG.HUNGSCANNER))
        ret = True # 检测是否存在设置失败
        ret &= video.set(cv2.CAP_PROP_FPS, 5)
        ret &= video.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG.HUNG_RES[0])
        ret &= video.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG.HUNG_RES[1])
        ret &= video.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
        ret &= video.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if ret is False:
            logger.warning(f"摄像头{CONFIG.HUNGSCANNER}参数设置存在失败")
        videoCtl.add_video(video, CONFIG.HUNGSCANNER)

        self.save_config()
        videoCtl.start()

        return videoCtl


    def crd_transform_init(self, get_pt: Callable[[], cv2.typing.Point2i]) -> CrdTransform:
        """启动程序：初始化并正确设置透视变换以及坐标原点

        Args:
            get_pt: 一个阻塞的函数，没有参数，返回用户点击的坐标
        """
        crd_map: dict = self.__config.get(RuntimeConfig.CRD_TRANSFORM_TABLE_KEY)
        if crd_map == None:
            crd_map = {}
        
        tf_mtx = crd_map.get(CrdTransform.TF_MTX_TABLE_KEY)
        if tf_mtx is None:
            # 校准透视变换
            logger.info("未找到透视校准表，请校准透视")
            tf_mtx = CrdTransform.calibrate_afour_four_points(get_pt)
            crd_map[CrdTransform.TF_MTX_TABLE_KEY] = tf_mtx
        else:
            tf_mtx = np.array(tf_mtx).reshape((3, 3))
        
        shift_table = crd_map.get(CrdTransform.SHIFT_TABLE_KEY)
        if shift_table is None:
            # 校准两个中心点
            shift_table = []
            logger.info("未找到中心点校准表，请校准中心点1")
            shift_table.append(CrdTransform.calibrate_center_point(get_pt, tf_mtx))
            logger.info("请校准中心点2")
            shift_table.append(CrdTransform.calibrate_center_point(get_pt, tf_mtx))
            crd_map[CrdTransform.SHIFT_TABLE_KEY] = np.array(shift_table)

        crd_transform = CrdTransform(tf_mtx, shift_table)
        self.__config[RuntimeConfig.CRD_TRANSFORM_TABLE_KEY] = crd_transform.to_dict()
        self.save_config()

        return crd_transform
    
    def __disc_tf_init(self, get_pt: Callable[[], cv2.typing.Point2i]) -> DiscTransform:
        """启动程序：初始化并正确设置圆盘的透视变换以及坐标原点

        Args:
            read: 用来获取图像帧
            show: 用来显示界面的窗口，支持show方法
            get_pt: 一个非阻塞的函数，没有参数，返回用户点击的坐标
        """
        disc_map = self.__config.get(RuntimeConfig.DISC_TRANSFORM_TABLE_KEY)
        if disc_map is None:
            disc_map = {}
        
        tf_mtx = disc_map.get(CrdTransform.TF_MTX_TABLE_KEY)
        if tf_mtx is None:
            # 校准圆盘的透视变换
            logger.info("未找到圆盘的透视校准表，请校准透视")
            tf_mtx = DiscTransform.calibrate_afour_four_points(get_pt)
        else:
            tf_mtx = np.array(tf_mtx).reshape((3, 3))

        shift_table = disc_map.get(CrdTransform.SHIFT_TABLE_KEY)
        if shift_table is None:
            # 校准中心点
            shift_table = []
            logger.info("未找到中心点校准表，请校准中心点")
            shift_table.append(DiscTransform.calibrate_center_point(get_pt, tf_mtx))

        disc_tf = DiscTransform(tf_mtx, shift_table)
        self.__config[RuntimeConfig.DISC_TRANSFORM_TABLE_KEY] = disc_tf.to_dict()
        self.save_config()

        return disc_tf

    def __item_motion_init(self, get_pt: Callable[[], cv2.typing.Point2i],
                           disc_tf: DiscTransform) -> ItemMotion:
        """启动程序：初始化并正确设置圆盘的储存点

        Args:
            get_pt: 一个非阻塞的函数，没有参数，返回用户点击的坐标
        """
        stop_points: dict = self.__config.get(RuntimeConfig.ITEM_STOP_POINTS)
        if stop_points is None:
            stop_points = {}
            # 校准三个暂停点
            points = ItemMotion.calibrate_stop_points(get_pt, disc_tf)
            for index, pos in enumerate(CONFIG.ITEM_POS_ORDER):
                stop_points[pos.value] = points[index]
            self.__config[RuntimeConfig.ITEM_STOP_POINTS] = stop_points
            self.save_config()

        return ItemMotion(stop_points,              disc_tf,
                          CONFIG.ITEM_POS_LOWER,    CONFIG.ITEM_POS_UPPER)
    
    def item_motion_init(self, get_pt: Callable[[], cv2.typing.Point2i]) -> ItemMotion:
        """启动程序：初始化并正确设置圆盘透视变换、原点、暂停点

        Args:
            read: 用来获取图像帧
            show: 用来显示界面的窗口，支持show方法
            get_pt: 一个非阻塞的函数，没有参数，返回用户点击的坐标
        """
        disc_tf = self.__disc_tf_init(get_pt)
        return self.__item_motion_init(get_pt, disc_tf)
