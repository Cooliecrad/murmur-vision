"""检测所有的摄像头
"""
import cv2
import time
import argparse as ap

import ps.video_ctl as vctl

# 列出所有摄像头的程序
def list_video(upper):
    print("测试摄像头...")
    videoIDs = vctl.get_devices(upper)
    print(f"搜索到摄像头{videoIDs}")
    result = vctl.confirm_devices(videoIDs)
    print(result)

# 读取测试
def test_video(vid, fps):
    cam = cv2.VideoCapture()
    cam.open(vid)
    cam.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc('M','J','P','G'))
    cam.set(cv2.CAP_PROP_FPS, 30)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    last = time.time_ns()
    while True:
        curr = time.time_ns()
        print(f"帧耗时{(curr-last)*1e-6}")
        last = curr
        cam.grab()
        status, frame = cam.retrieve()
        cv2.imshow("", frame)
        cv2.waitKey(1)

if __name__ == "__main__":
    parser = ap.ArgumentParser()
    parser.add_argument("--fps", help="FPS Prompt", type=int, default=30)
    parser.add_argument("-l", "--list", help="List and display all videos", type=int)
    parser.add_argument("-d", "--display", help="Display video", type=int)
    
    args = parser.parse_args()
    if args.list is not None:
        list_video(args.list)
    if args.display is not None:
        test_video(args.display, args.fps)