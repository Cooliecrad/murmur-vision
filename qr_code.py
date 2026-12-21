from logging import getLogger
logger = getLogger(__name__)

import cv2
from pyzbar import pyzbar

from ps.window_ctl import WindowCtl
import ps.configure as CONFIG


def qr_code_decode(text: str) -> list[int] | None:
    """检测并解码指定格式的二维码"""
    ret = []
    for index, ch in enumerate(text):
        if index == 3:
            if ch != '+':
                logger.info(f"二维码数据错误: {text}")
                return None
        else:
            if ch.isdigit():
                ret.append(int(ch))
            else:
                logger.info(f"二维码第{index}位数据无效 '{ch}'")
                return None
    return ret

def scan(frame: cv2.typing.MatLike, indicator: cv2.typing.MatLike) -> list[int] | None:
    height, width, depth = frame.shape
    # 缩小一半图片
    frame = cv2.resize(frame, (int(width/2), int(height/2)))

    # gray_frame = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    qr_code_frame = frame
    qr_code = pyzbar.decode(qr_code_frame)
    # 解码二维码数据，短路逻辑
    for barcode in qr_code:
        # 解析二维码信息，发给下位机
        code_data = barcode.data.decode("utf-8")
        logger.info(f"二维码扫描结果: {code_data}")
        # 绘制描边框在二维码上
        if CONFIG.VIDEO_DEBUG_OUTPUT:
            (x, y, w, h) = barcode.rect
            cv2.rectangle(indicator, (x*2 , y*2),
                          (( x + w )*2, ( y + h )*2),
                          (255, 255, 0), 2)
            WindowCtl.put_text(indicator, f"Result = {code_data}",
                                    (x*2, y*2))

        return qr_code_decode(code_data)

if __name__ == "__main__":
    vc = cv2.VideoCapture()
    vc.open(0)
    
    while True:
        status, frame = vc.read()
        indi = frame.copy()
        if status:
            print(f"扫码结果{scan(frame, indi)}")
            cv2.imshow(__name__, indi)
            cv2.waitKey(1)