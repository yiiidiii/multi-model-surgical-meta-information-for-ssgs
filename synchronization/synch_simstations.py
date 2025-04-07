import cv2
import os
import numpy as np
from glob import glob
from tqdm import tqdm
import json
from process_logs import get_start_time, get_time_difference, get_lines_at_time
from datetime import datetime, timedelta
from synch_video_log import create_frame_with_text
from config import FONT_DATA


def get_take_data(take_name):
    with open("data/matching_results/matching_final.json", "r") as f:
        takes = json.load(f)
    return takes[take_name]


def combine_views(caps, third_width, third_height, remainder, frame_num=None):
    """
    combines the camera views into a single view with ratio 1:3, where the camera 1 (screen recording) is bigger and on top of the rest.
    :param caps: capture objects
    :param third_width: a third of the width (of camera 1)
    :param third_height: a third of the height (of camera 1)
    :param remainder: the num of pixel remainder/residual (of width) because of integer division -> keep the width of camera 1
    :param frame_num: frame number to be combined
    :return: combined view of the frame(s)
    """
    frames = []

    # Read frames from all videos
    for i in range(len(caps)):
        # --- if the frame_num is set, read the given frame and not the next one ---
        if frame_num:
            caps[i].set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = caps[i].read()
        if not ret:
            raise StopIteration

        # screen recording (camera 1) in original size, other 3 views under screen
        if i == 1:
            frames.append(frame)
            continue
        frame = cv2.resize(frame, (third_width, third_height))
        frames.append(frame)

    # Combine frames into 1-3 grid
    bottom = np.hstack((frames[0], frames[2], frames[3], np.zeros((third_height, remainder, 3), dtype=np.uint8)))
    combined = np.vstack((frames[1], bottom))

    return combined


def frames_to_video(frames_path, video_path, camera=None, fps=30):
    # Create output directory if it doesn't exist
    os.makedirs(video_path, exist_ok=True)

    if camera is not None:
        # Set output path
        output_path = os.path.join(video_path, f'camera0{camera}.avi')

        frames = glob(os.path.join(frames_path, f"camera0{camera}_*.jpg"))
        frames.sort()
    else:
        frames = frames_path
        dirname = os.path.dirname(frames_path[0])
        file_name = os.path.basename(frames_path[0]).split("_")
        output_path = os.path.join(dirname, file_name[0] + ".avi")

    if not frames:
        raise ValueError("No frames in the given folder ", frames_path)

    first_frame = cv2.imread(frames[0])
    height, width = first_frame.shape[:2]

    fourcc = cv2.VideoWriter.fourcc(*"MJPG")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    for frame_path in tqdm(frames):
        frame = cv2.imread(frame_path)
        out.write(frame)

    out.release()
    return output_path


def merge_videos(video_paths, output_path, take="003_TKA"):
    """
    Merge four videos into a frame where camera one is bigger and above all other views.
    Additionally, displays the log text at the current time on the right side.
    Screen is split 1:1 for views and log text.
    Args:
        :param video_paths: List of paths to input videos
        :param output_path: Path for output video
        :param take: take num
    """
    TEXT_RATIO = 2

    # Open all video captures
    caps = [cv2.VideoCapture(str(path)) for path in sorted(video_paths)]

    # Get video properties from first video
    width = int(caps[0].get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(caps[0].get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = caps[0].get(cv2.CAP_PROP_FPS)

    # initialize 1:3 format: screen at top, other at the bottom
    third_width = width // 3
    remainder = width - (third_width * 3)
    third_height = height // 3

    # initialize video writer
    fourcc = cv2.VideoWriter.fourcc(*"MJPG")
    out = cv2.VideoWriter(
        output_path,
        fourcc,
        fps,
        (int(width * TEXT_RATIO), height + third_height)
    )
    assert out.isOpened()

    # real log content
    take_data = get_take_data(take)
    log_path = take_data["log_file_path"]
    offset = take_data["offset"]
    with open(log_path, "r") as f:
        log_lines = f.readlines()
    start_time_log = get_start_time(log_lines)

    # combine all views and log lines
    passed_seconds = 0
    last_lines = []
    curr_lines = []
    """combined_view = combine_views(caps, third_width, third_height, remainder, frame_num=736)

    # TODO: get all log text from this second and before
    time = time + timedelta(seconds=current_time)
    # if time >= offset
    curr_lines, log_lines = get_lines_at_time(time, log_lines)  # offset? time + offset

    lines_all = last_lines + curr_lines
    frame = create_frame_with_text(lines_all, combined_view)

    out.write(frame)"""
    # time = time + timedelta(seconds=760)
    log_time = start_time_log
    try:
        while True:
            print(passed_seconds)
            combined_view = combine_views(caps, third_width, third_height, remainder)

            # DONE: get all log text from this second and before
            if passed_seconds >= offset:
                curr_lines, log_lines = get_lines_at_time(log_time, log_lines)
                log_time = log_time + timedelta(seconds=1)

            # --- only show the last 3 entries of the previous second to save time
            frame = create_frame_with_text(curr_lines, last_lines[-3:], combined_view)
            out.write(frame)

            # --- update running params
            passed_seconds = passed_seconds + 1
            last_lines = curr_lines

    except StopIteration:
        pass

    # Clean up
    for cap in caps:
        cap.release()
    out.release()


if __name__ == '__main__':

    # take_list = ["003_TKA", "005_TKA", "009_TKA", "011_TKA", "037_TKA", "001_PKA", "004_PKA", "006_PKA"]
    take_list = ["005_TKA"]

    for take in take_list:
        in_frames_path = f"/Volumes/T9/IDP/simstation_camera_views/{take}"
        out_video_path = f"/Users/yidima/UNI/Master/Semester_2/IDP/log_analysis/data/videos/{take}"

        """cameras = [0, 1, 2, 3]
        # all frames of each camera view into a separate video file
        for cam_num in cameras:
            if cam_num == 1:
                in_frames_path = f"/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings/{take}"
            output_path = frames_to_video(in_frames_path, out_video_path, camera=cam_num, fps=30)"""

        # combine all views into one view
        video_paths = glob(out_video_path + "/camera*.avi")
        merge_videos(video_paths, out_video_path + "/merged_with_log.avi", take=take)
