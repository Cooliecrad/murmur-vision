from time import sleep, time_ns
from threading import Thread, Lock, Condition
from logging import getLogger
from os import popen
logger = getLogger(__name__)

import cv2

class VideoCtlLowFPS:
    def __init__(self, *, share_frame = False):
        """互斥的管理视频流
        
        Args:
            share_frame (bool): 是否允许多次read同一个图像
        """
        self.__videoCapMap: dict[str, cv2.VideoCapture] = {}

    def add_video(self, videoCapture: cv2.VideoCapture, name,
                  timeout: float = 1) -> bool:
        """添加视频源
        
        Args:
            videoCapture : 要使用的视频流，已经配置好设置，但是不需要open()
            name : 视频流的名称，用于在read()中指定
            timeout: 在add_video中打开视频流接受的超时

        Return:
            bool : 是否打开成功
        """
        opened = False
        for x in range(int(timeout*100)): # 10ms检测一次
            if videoCapture.isOpened():
                opened = True
                break
            sleep(0.01)

        # 修改视频源
        if opened: 
            self.__videoCapMap[name] = videoCapture
        return opened

    def start(self):
        """不需要做任何事，但是要兼容"""
        pass
    
    def stop(self):
        """不需要做任何事，但是要兼容"""
        pass

    def release(self):
        # 做一下摄像头资源的释放
        for vc in self.__videoCapMap.values():
            vc.release()

    def read(self, select) -> cv2.typing.MatLike:
        """阻塞的读取指定类型视频数据，只会返回read()之后产生的视频帧
        
        Args:
            select : 要使用的视频流
        
        Return:
            MatLike : 视频数据
        """
        return self.__videoCapMap[select].read()


def get_devices(upper_bound : int = 9) -> list[int]:
    """从系统中查询摄像头设备。结果不代表有效摄像头。

    Args:
        upper_bound (int): 查询的最大序号

    Returns:
        list[int]: 查询到的摄像头序号
    """
    ret = []
    result = popen('ls /dev | grep "video[0-9]"').readlines()
    for camera in result:
        cam_id = int(camera[5:])
        if cam_id <= upper_bound:
            ret.append(cam_id)
    return ret

def confirm_devices(videoIDs: list[int], show = None, delete_show = None) -> dict[str, int]:
    """展示对应的视频流，按照用户的输入标记视频流

    Args:
        videoIDs (list[int]): 视频流列表
        show (f(cv.typing.Matlike)): 用来设置展示视频流
        delete_show (f()) : 用来删除窗口

    Returns:
        dict[str, int]: 返回一个字典，键是用户对视频流输入的文本，值是视频流序号
    """
    if show is None:
        def show(frame):
            cv2.imshow(__name__, frame)        
            cv2.waitKey(1)
    if delete_show is None:
        delete_show = lambda : cv2.destroyWindow("Video")

    video = None
    video_id = None
    thread_flag = True
    mutex = Lock() 
    def output(): # 临时的视频采集线程
        WND_NAME = "CONFIRM_VIDEO_ID"
        opened = False
        while thread_flag:
            with mutex as m:
                if video is not None:
                    status, frame = video.read()
                    if status:
                        cv2.putText(frame, f"VIDEO={video_id}", (50, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 1)
                        show(frame)
                        opened = True
                    elif opened: # 如果当前没有图片，且上一帧打开过窗口
                        opened = False
                        delete_show()

    output_thread = Thread(target=output)
    output_thread.start()

    ret = {}
    for vid in videoIDs:
        try:
            # 打开视频
            with mutex as m:
                video = None
                __video = cv2.VideoCapture()
                __video.set(cv2.CAP_PROP_FPS, 30)
                __video.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc('M','J','P','G'))
                __video.set(cv2.CAP_PROP_BUFFERSIZE,1)
                __video.open(vid)
                video = __video
                video_id = vid
            # 处理用户输入
            print(f"[confirm_device]当前视频流编号: {vid}")
            print("[confirm_device]请输入当前视频流需要的名称，若不需要标记，输入Esc:__\b\b")
            user = input()
            if user != "Esc":
                ret[user] = vid

        except Exception as e: # 把窗口关了再上抛
            if video is not None:
                print(f"[confirm_device]视频流'{vid}'发生错误")
                video.release()
                delete_show()
            raise e

    return ret