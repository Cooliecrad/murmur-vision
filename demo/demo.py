import cv2
import numpy as np

src_pic = cv2.imread("src.jpg")
dst_pic = np.zeros_like(src_pic)

points = [[468, 206], [1219, 230], [1271, 718], [335, 692]]
points = np.array(points, dtype=np.float32)

DST_POINTS = [[0, 0], [297, 0], [297, 210], [0, 210]]
DST_POINTS = np.array(DST_POINTS, dtype=np.float32)
DST_POINTS.resize([4, 2])

tf_mtx = cv2.getPerspectiveTransform(points, DST_POINTS)
dst_pic = cv2.warpPerspective(src_pic, tf_mtx, src_pic.shape[0:2])
cv2.imshow("test", dst_pic)
cv2.waitKey()