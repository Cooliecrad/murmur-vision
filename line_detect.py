import cv2
import numpy as np
import ps.coordinate as v2d
from ps.transform.perspective import CrdTransform


def line_detect(frame, indicator, cluster_angle_threshold, min_length) -> float | None:
    image = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # 创建一个LSD对象
    lsd = cv2.createLineSegmentDetector(0)
    # 执行检测结果
    _lines, width, prec, nfa = lsd.detect(image)

    # 去掉过短的线段
    lines = []
    for line in _lines:
        if np.linalg.norm(line[0][0:2] - line[0][2:4], 2) > min_length:
            lines.append(line)
    if len(lines) == 0:
        return None
    lines = np.array(lines)

    lsd.drawSegments(indicator, lines)

    # 聚类
    clst_cnt = [] # 聚类数量
    clst_angle_sum = [] # 聚类角度和
    for index, line in enumerate(lines):
        pt1 = np.int16(line[0][0:2])
        pt2 = np.int16(line[0][2:4])
        angle = line_angle(pt1, pt2)

        found = False
        # 寻找合适的
        for index in range(len(clst_cnt)):
            clst_angle = clst_angle_sum[index] / clst_cnt[index] # 当前聚类的角度
            if abs(clst_angle - angle) < cluster_angle_threshold:
                clst_angle_sum[index] += angle
                clst_cnt[index] += 1
                found = True

        # 如果都不匹配
        if not found:
            clst_cnt.append(1)
            clst_angle_sum.append(angle)
    
    # 选出最长聚类
    max_index = 0
    max_len = clst_cnt[0]
    for index, count in enumerate(clst_cnt):
        if count > max_len:
            max_index = index
            max_len = count
    return clst_angle_sum[max_index] / clst_cnt[max_index]

def line_angle(pt1, pt2) -> float:
    if pt1[0] > pt2[0]:
        tmp = pt1
        pt1 = pt2
        pt2 = tmp
    deg = v2d.normal_rotate_angle(pt2-pt1)
    return v2d.normal_angle(deg)