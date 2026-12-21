import typing
from threading import Thread, Lock, Condition
from queue import Queue
from time import sleep

import cv2
import numpy as np

class WindowCtl:
    def __init__(self, keybinds : dict[str, typing.Callable] = {}) -> None:
        """调试界面，可用展示图片/视频流。不应该反复启动这个对象，否则可能会导致HighGUI卡死

        Args:
            keybinds (dict[str, Callable]): 按键绑定
        """
        self.keybinds: dict[str, typing.Callable] = keybinds
        self.__key_result = None # 按键绑定函数的返回值
        # ----------------------------------------------------------------------

        self.__window_flag = True # 界面刷新
        self.__frames: dict[str, cv2.typing.MatLike] = {}
        self.__new_frame: Queue[tuple[str, cv2.typing.Size]] = Queue()
        self.__rx_mtx = Lock() # 设置画面的互斥量
        self.__sync = Condition() # 用于通知下一帧的条件变量
        # ----------------------------------------------------------------------
        self.__thread = Thread(target=self.__window_loop)
        self.__interval = 1 # 帧间延迟

    def add_window(self, name, resolution: cv2.typing.Size):
        """添加窗口。由于是异步操作，还要进一步操作时请调用sync()来确保操作完成"""
        self.__new_frame.put((name, resolution))
        self.__frames[name] = None

    def sync(self):
        with self.__sync as lck:
            self.__sync.wait()

    def __window_loop(self):
        """界面主循环"""
        while self.__window_flag:
            while not self.__new_frame.empty():
                frame, resolution = self.__new_frame.get()
                cv2.namedWindow(frame, cv2.WINDOW_AUTOSIZE | cv2.WINDOW_GUI_NORMAL)
                cv2.resizeWindow(frame, resolution[0], resolution[1])

            with self.__rx_mtx as lck: # 展示图像
                for wnd, frame in self.__frames.items():
                    if frame is not None:
                        cv2.imshow(wnd, frame)
                        self.__frames[wnd] = None

            # 通知其他线程，帧渲染完毕
            with self.__sync as lck:
                self.__sync.notify_all()
            # 处理按键
            key = cv2.waitKey(self.__interval) & 0xFF
            func = self.keybinds.get(chr(key))
            if func is not None:
                self.__key_result = func()

        cv2.destroyAllWindows() # 记得释放资源 

    def keybind_result(self):
        """查询最后一次按键绑定的返回值"""
        ret = self.__key_result
        self.__key_result = None
        return ret

    def refresh(self, name, frame: cv2.typing.MatLike):
        with self.__rx_mtx as lck:
            self.__frames[name] = frame

    def remove(self, name):
        with self.__rx_mtx as lck:
            del self.__frames[name] # 这个键得删掉
            cv2.destroyWindow(name)

    def start(self, frame_rate: int = 30):
        self.__window_flag = True
        self.__interval = int(1000/frame_rate)
        self.__thread.start()

    def stop(self):
        self.__window_flag = False
        self.__thread.join()

    def read_confirm_point(self, name, show: typing.Callable) -> np.ndarray | None:
        """读取用户确认的坐标点。确认坐标点需要用户左键点击某个点之后，再点击右键一次。
        函数会阻塞，直到获取到用户确认的坐标点

        Args:
            name (str): 要显示点的窗口
            show (Callable): 获取一帧图像的函数
        Returns:
            np.ndarray | None: 确认的坐标点
        """
        # 检查窗口是否有效
        self.sync()
        if name not in self.__frames:
            raise ValueError()
        # 注册左右键绑定的函数
        point = None # 左键点击的点
        confirm = None # 右键确认的点

        def lclk(evt, x, y, flag, param):
            nonlocal point, confirm
            if evt == cv2.EVENT_LBUTTONUP:
                point = np.array([x, y], dtype=np.int16)
            elif evt == cv2.EVENT_RBUTTONUP:
                confirm = point

        cv2.setMouseCallback(name, lclk)

        # 绘制图像
        while confirm is None:
            frame = show()
            if point is not None: # 只在有点的时候画
                WindowCtl.put_hitmarker(frame, point)
            self.refresh(name, frame)
            sleep(0.01)
        
        return confirm

    @staticmethod
    def put_hitmarker(frame: cv2.typing.MatLike, pos: cv2.typing.Point):
        pos1 = pos.copy()
        pos1[0] -= 30
        pos2 = pos.copy()
        pos2[0] += 30
        cv2.line(frame, pos1, pos2, (0, 255, 0), 2)
        pos1 = pos.copy()
        pos1[1] -= 30
        pos2 = pos.copy()
        pos2[1] += 30
        cv2.line(frame, pos1, pos2, (0, 255, 0), 2)

    @staticmethod
    def put_text(frame: cv2.typing.MatLike, text: str,  org: cv2.typing.Point, *,
                 color = (0, 128, 255),         thickness = 3):
        cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, thickness)

 
if __name__ == "__main__":
    window = WindowCtl()

    def show():
        return np.zeros([500, 500, 3])
    
    window.start()
    res = np.array([500, 500])
    window.add_window("Test", res)
    point = window.read_confirm_point("Test", show)
    print(f"获得坐标点{point}")
    window.stop()