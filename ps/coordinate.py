from cv2.typing import Point2i, Rect2i
import numpy as np

def restrict_size(lower: Point2i, size: Point2i, point: Point2i) -> Point2i:
    return restrict_point(lower, [lower[0]+size[0]-1, lower[1]+size[1]-1], point)

def restrict_point(lower: Point2i, upper: Point2i, point: Point2i) -> Point2i:
    """限制pos在lower和upper围成的矩形范围内"""
    ret = np.array(point, dtype=np.int16)
    if ret[0] < lower[0]:
        ret[0] = lower[0]
    else:
        if ret[0] > upper[0]:
            ret[0] = upper[0]
        
    if ret[1] < lower[1]:
        ret[1] = lower[1]
    else:
        if ret[1] > upper[1]:
            ret[1] = upper[1]
    
    return ret

def normal_rotate_angle(point: float) -> float:
    """计算从原点到point的射线的旋转角, 采用deg"""
    if point[0] > 0:
        if point[1] > 0:
            return np.rad2deg( float(np.arctan(point[1]/point[0])) )
        else:
            return np.rad2deg( 2*np.pi + float(np.arctan(point[1]/point[0])) )
    else:
        return np.rad2deg( np.pi + float(np.arctan(point[1]/point[0])) )

def normal_angle(angle: float) -> float:
    """将(-∞, +∞)的角度映射到[-180, 180]"""
    angle = angle % 360

    if angle > 180:
        return angle - 360
    elif angle < -180:
        return angle + 360
    else:
        return angle