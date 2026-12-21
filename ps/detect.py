import cv2
import numpy as np
from ps.colors import ColorRange

class Detect:
    
    @staticmethod
    def cluster(rings: np.ndarray, threshold) -> np.ndarray:
        """将圆环列表中相近的圆环，聚集在一起。距离采用按照x轴距离
        Args:
            rings np.array: 圆环列表，至少有一个圆环
            threshold: 距离的阈值

        Returns:
            np.ndarray: 圆环数组
        """
        # 如果只有一个环，退出
        if len(rings) == 1:
            return rings[0]

        # 按照x坐标升序排序
        rings = sorted(rings, key=(lambda r: r[0]))

        # 按照x距离聚类，并找出最大的类
        rings_clusters = [ [ rings[0] ] ]
        cluster_cnt = 0
        max_cluster = rings_clusters[0]
        for index in range(1, len(rings)):
            # 和上一个相比
            distance = abs(np.int32(rings[index-1][0]) - np.int32(rings[index][0]))
            # 低于阈值，说明可以分在一起
            if distance < threshold:
                rings_clusters[-1].append(rings[index])
                cluster_cnt += 1
                # 还需要判断是否是最大类
                if cluster_cnt >= len(max_cluster):
                    max_cluster = rings_clusters[-1]
                
            # 高于阈值，说明需要单开一个类
            else:
                rings_clusters.append([rings[index]])
                cluster_cnt = 1

        # logger.debug(f"聚类总量: {len(rings_clusters)}")
        # 求平均
        sum_ring = np.zeros(3, np.int32)
        for circle in max_cluster:
            sum_ring += circle
        tmp = len(max_cluster)
        return sum_ring / tmp