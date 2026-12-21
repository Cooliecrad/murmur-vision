import cv2
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler


def detect_yellow_lines(image_path, xrefer):
    # 读取图像
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError("无法加载图像，请检查文件路径")

    # 转换为HSV颜色空间
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # 定义黄色的HSV范围
    lower_yellow = np.array([13, 23, 121])
    upper_yellow = np.array([51, 55, 221])

    # 创建颜色掩膜
    mask = cv2.inRange(hsv, lower_yellow, upper_yellow)

    # 形态学操作
    kernel = np.ones((15, 15), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    # 边缘检测
    edges = cv2.Canny(mask, 200, 300)

    # 霍夫变换检测直线
    lines = cv2.HoughLinesP(edges,
                            rho=1.0,
                            theta=np.pi / 180,
                            threshold=50,
                            minLineLength=50,
                            maxLineGap=70)

    endpoints = []
    processed_image = image.copy()

    if lines is not None:
        # 参数设定
        min_length = 50  # 最小线段长度
        angle_threshold = 10  # 角度允许阈值

        filtered_lines = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            length = np.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
            if length < min_length:
                continue  # 跳过不足长度的线段

            # 计算线段方向角度
            dx = x2 - x1
            dy = y2 - y1
            if dx == 0 and dy == 0:
                continue  # 排除零长度线段

            theta = np.arctan2(dy, dx)
            theta_deg = np.degrees(theta) % 180  # 转换为0-180度范围

            # 判断是否为水平或垂直线段
            is_horizontal = (theta_deg <= angle_threshold) or (theta_deg >= 180 - angle_threshold)
            is_vertical = (90 - angle_threshold <= theta_deg <= 90 + angle_threshold)

            if is_horizontal or is_vertical:
                filtered_lines.append(line)
        lines = np.array(filtered_lines)

        if len(lines) > 0:
            # 新增分组逻辑
            def group_lines_by_x(lines ,xrefer):
                """按中点x坐标将线段分为左右两组"""
                group_left = []
                group_right = []
                for line in lines:
                    x1, _, x2, _ = line[0]
                    mid_x = (x1 + x2)/2
                    if mid_x < xrefer:
                        group_left.append(line)
                    else:
                        group_right.append(line)
                return group_left, group_right

            # 将线段分为左右两组
            left_group, right_group = group_lines_by_x(lines, xrefer)

            # 定义聚类处理函数
            def process_group(group):
                if len(group) == 0:
                    return []
                # 提取特征（中点坐标+角度）
                features = []
                for line in group:
                    x1, y1, x2, y2 = line[0]
                    mid_x = (x1 + x2) / 2.0
                    mid_y = (y1 + y2) / 2.0
                    dx = x2 - x1
                    dy = y2 - y1
                    theta = np.arctan2(dy, dx)
                    features.append([mid_x, mid_y, theta])

                # 标准化特征
                features = np.array(features)
                scaler = StandardScaler()
                scaled_features = scaler.fit_transform(features)

                # DBSCAN聚类
                dbscan = DBSCAN(eps=3, min_samples=2)
                clusters = dbscan.fit_predict(scaled_features)

                # 合并线段
                merged = []
                for cluster_id in np.unique(clusters):
                    if cluster_id == -1:
                        continue
                    # 收集聚类内的所有端点
                    cluster_points = []
                    for idx in np.where(clusters == cluster_id)[0]:
                        x1, y1, x2, y2 = group[idx][0]
                        cluster_points.append([x1, y1])
                        cluster_points.append([x2, y2])

                    # PCA找主方向
                    points = np.array(cluster_points)
                    mean = np.mean(points, axis=0)
                    centered = points - mean
                    cov = np.cov(centered.T)
                    eigenvalues, eigenvectors = np.linalg.eigh(cov)
                    direction = eigenvectors[:, np.argmax(eigenvalues)]

                    # 沿主方向找最远两点
                    projections = np.dot(centered, direction)
                    min_idx = np.argmin(projections)
                    max_idx = np.argmax(projections)
                    pt1 = tuple(points[min_idx].astype(int))
                    pt2 = tuple(points[max_idx].astype(int))
                    merged.append((pt1, pt2))
                return merged

            # 分别处理两组并合并结果
            merged_left = process_group(left_group)
            merged_right = process_group(right_group)
            # 绘制结果
            for pt1, pt2 in merged_left:
                cv2.line(processed_image, pt1, pt2, (0, 255, 0), 2)
                endpoints.append((pt1, pt2))

    # ---------- 窗口显示函数 ----------
    def show_scaled_window(win_name, img):
        try:
            from screeninfo import get_monitors
            monitor = get_monitors()[0]
            screen_w, screen_h = monitor.width, monitor.height
        except:
            screen_w, screen_h = 1920, 1080

        img_h, img_w = img.shape[:2]
        scale = min(0.6 * screen_h / img_h, 0.6 * screen_w / img_w, 1.0)
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win_name, int(img_w * scale), int(img_h * scale))
        cv2.moveWindow(win_name,
                       int((screen_w - img_w * scale) // 2),
                       int((screen_h - img_h * scale) // 2))
        cv2.imshow(win_name, img)

    # 显示处理过程
    show_scaled_window('1. HSV Mask', mask)
    show_scaled_window('2. Edge Detection', edges)
    show_scaled_window('3. Final Result', processed_image)

    cv2.waitKey(0)
    cv2.destroyAllWindows()

    return endpoints

xrefer = 400
# 使用示例
endpoints = detect_yellow_lines("picture.jpg", xrefer)
print("检测到的线段端点坐标：")
for i, (pt1, pt2) in enumerate(endpoints):
    print(f"线段{i + 1}: {pt1} -> {pt2}")