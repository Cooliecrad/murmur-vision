import cv2
import numpy as np
from ps.transform.perspective import CrdTransform
from ps.transform.item_motion import ItemMotion
import ps.configure as CONFIG
import ring_detect

class HUD:
    AUX_LENGTH = 100

    def __init__(self, crd_transfrom: CrdTransform):
        self.__state = CONFIG.MasterFunctions.NOP
        self.__last_pos = None

    @staticmethod
    def line(frame: cv2.typing.MatLike, pos: cv2.typing.Point, angle: float, length: int):
        delta = np.int16([np.cos(angle)*length, np.sin(angle)*length])
        cv2.line(frame, pos, pos+delta, (0, 255, 0))

    @staticmethod
    def hitmarker(frame: cv2.typing.MatLike, pos: cv2.typing.Point):
        pos1 = pos.copy()
        pos1[0] -= 20
        pos2 = pos.copy()
        pos2[0] += 20
        cv2.line(frame, pos1, pos2, (0, 255, 0), 2)
        pos1 = pos.copy()
        pos1[1] -= 20
        pos2 = pos.copy()
        pos2[1] += 20
        cv2.line(frame, pos1, pos2, (0, 255, 0), 2)

    @staticmethod
    def text(frame: cv2.typing.MatLike, text: str,  org: cv2.typing.Point, *,
                 color = (0, 255, 0),         thickness = 2):
        cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, thickness)