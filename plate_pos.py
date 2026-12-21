from typing import Callable, Optional

import cv2
from cv2.typing import MatLike, Point2i
import numpy as np
from sklearn.cluster import DBSCAN
from ps.window_ctl import WindowCtl
from ps.colors import ColorRange
from sklearn.preprocessing import StandardScaler

class PlatePos:
    @staticmethod
    def cluster_filter(lines: np.ndarray, *,
                    key: Callable[[np.ndarray], list]) -> Optional[np.ndarray]:
        """通过角度过滤线段
        """
        # 标准化特征
        features = np.array([key(line) for line in lines])
        scaler = StandardScaler()
        scaled_features = scaler.fit_transform(features)

        # DBSCAN聚类
        dbscan = DBSCAN(eps=1, min_samples=2)
        clusters = dbscan.fit_predict(scaled_features)
        
        # 合并线段
        merged = {}
        max_cls_cnt = 0
        max_cls_id = -1
        for cluster_id in np.unique(clusters):
            if cluster_id == -1:
                continue
            # 收集聚类内的所有线段
            cluster_lines = []
            for idx in np.where(clusters == cluster_id)[0]:
                cluster_lines.append(lines[idx])
            # 计算最大聚类
            merged[cluster_id] = cluster_lines
            if len(cluster_lines) > max_cls_cnt:
                max_cls_cnt = len(cluster_lines)
                max_cls_id = cluster_id
        return merged[max_cls_id] if max_cls_id != -1 else None

    @staticmethod
    def distance_cluster(lines: np.ndarray, y_weight: float = 2) -> list[np.ndarray]:
        """按照加权的曼哈顿距离完成聚类

        Args:
            y_weight (float): y轴方向的加权值

        Returns:
            list[np.ndarray]: 每一个元素都是一个直线类
        """
        # 特征函数
        key = lambda line: [(line[0][0]+line[0][2]), (line[0][1]+line[0][3])*y_weight]
        # 提取特征
        features = [key(line) for line in lines]

        # 标准化特征
        features = np.array(features)
        scaler = StandardScaler()
        scaled_features = scaler.fit_transform(features)

        # DBSCAN聚类
        dbscan = DBSCAN(eps=0.8, min_samples=1)
        clusters = dbscan.fit_predict(scaled_features)
        
        # 合并线段
        merged = {}
        for cluster_id in np.unique(clusters):
            if cluster_id == -1:
                continue
            # 收集聚类内的所有线段
            cluster_lines = []
            for idx in np.where(clusters == cluster_id)[0]:
                cluster_lines.append(lines[idx])
            merged[cluster_id] = np.array(cluster_lines)
        
        return list(merged.values())

    @staticmethod
    def merge_lines(lines: np.ndarray) -> np.ndarray:
        # PCA找主方向
        points = np.reshape(lines, [lines.shape[0]*2, 2])
        mean = np.mean(points, axis=0)
        centered = points - mean
        cov = np.cov(centered.T)
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        direction = eigenvectors[:, np.argmax(eigenvalues)]

        # 沿主方向找最远两点
        projections = np.dot(centered, direction)
        min_idx = np.argmin(projections)
        max_idx = np.argmax(projections)
        return np.array([points[min_idx], points[max_idx]])

    @staticmethod
    def plate_pos(frame: MatLike, color_range: ColorRange, *,
                raw: MatLike = None, indicator: MatLike = None) -> Point2i:
        """检测圆盘定位点

        Args:
            color_range (ColorRange): 要过滤的颜色
        """
        # 转换为HSV颜色空间
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # 创建颜色掩膜
        mask = cv2.inRange(hsv, color_range.lower, color_range.upper)

        # 形态学操作
        kernel = np.ones((15, 15), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        if raw is not None:
            cv2.bitwise_or(raw , mask, raw)

        # 边缘检测
        edges = cv2.Canny(mask, 200, 300)

        # 霍夫变换检测直线
        lines = cv2.HoughLinesP(edges,
                                rho=1.0,
                                theta=np.pi / 180,
                                threshold=50,
                                minLineLength=50,
                                maxLineGap=70)
        if lines is None:
            return None

        # 特征函数
        key = lambda line: [np.arctan2(line[0][3]-line[0][1], line[0][2]-line[0][0])]
        # 通过角度过滤圆弧
        lines = PlatePos.cluster_filter(lines, key=key)
        # 绘制直线
        if indicator is not None:
            for line in lines:
                src = line[0][0:2]
                dst = line[0][2:4]
                cv2.line(indicator, src, dst, (255, 0, 0), 1)
        
        # 分组直线
        divided = PlatePos.distance_cluster(lines)
        # 合并直线
        divided_merged = [PlatePos.merge_lines(group) for group in divided]
        divided_merged.sort(key = lambda points: points[0][1]) # 排序依据：Y轴大小
        # 绘制分组结果
        if indicator is not None:
            for index, group in enumerate(divided):
                WindowCtl.put_text(indicator, f"Group={index}", group[0][0][0:2])
            for points in divided_merged:
                cv2.circle(indicator, points[0], 2, (0, 255, 0), -1)
                cv2.circle(indicator, points[1], 2, (0, 255, 0), -1)
        if len(divided_merged) < 2:
            return None

        # 上面两条线的中间两个点
        points = [point for points in divided_merged[0:2] for point in points]
        points.sort(key=lambda point: point[0])
        result = np.uint16((points[1] + points[2])/2)

        # 绘制区分结果
        if indicator is not None:
            WindowCtl.put_hitmarker(indicator, result)
            for points in divided_merged:
                mid = np.uint16((points[0] + points[1])/2)
                cv2.circle(indicator, mid, 5, (0, 255, 0), 1)
        
        return result

# 使用示例
if __name__ == "__main__":
    xrefer = 400
    frame = cv2.imread("plate_pos.jpg")
    raw = np.zeros(frame.shape[0:2], dtype=np.uint8)
    indi = frame.copy()
    color_range = ColorRange([13, 23, 121], [51, 55, 221])
    endpoints = PlatePos.plate_pos(frame, color_range, raw=raw, indicator=indi)
    cv2.imshow("raw", raw)
    cv2.imshow("result", indi)
    cv2.waitKey(0)