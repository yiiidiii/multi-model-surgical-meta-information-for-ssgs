from glob import glob
import json
import cv2
import numpy as np
import os
from tqdm import tqdm
from config import FONT_DATA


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



# for each video frame, create a new frame with the video frame smaller on the top of the frame and the
# log log_text in the bottom of the frame

def wrap_text(text, max_width):
    """
    wraps the text with line breaks
    :param text: list of lines
    :param max_width: max width of the text
    :return: frame with wrapped text on the right side
    """
    final_lines = []

    for line in text:

        if len(line) > 499:
            line = line[:490] + "[...]"

        words = line.split()
        lines = []
        current_line = []

        # --- for each line, wrap if too long for frame ---
        for word in words:
            test_line = ' '.join(current_line + [word])
            (text_width, _) = cv2.getTextSize(test_line,
                                              FONT_DATA["font"],
                                              FONT_DATA["font_scale"],
                                              FONT_DATA["thickness"])[0]

            if text_width > max_width * 0.9:
                lines.append(' '.join(current_line))
                current_line = [word]
            else:
                current_line.append(word)

        lines.append(' '.join(current_line))
        final_lines = final_lines + lines

    return final_lines



def create_frame_with_text(log_text_curr, log_text_last, img, ratio=2):
    """creates frame with the log text given in the params. If the current logs are empty, all log entries from last
    timepoint with logs are displayed in gray

    :param log_text_curr: current log text
    :param log_text_last: last log text
    :param img: image
    :param ratio: ratio between frame width and height
    """

    if log_text_curr != []:
        log_text_last = log_text_last[:-3]

    # --- new frame properties ---
    img_height, img_width = img.shape[:2]
    new_height = img_height
    new_width = int(img_width * ratio)

    # --- create the frame with the log_text ---
    new_frame = np.ones((new_height, new_width, 3), dtype=np.uint8) * 255  # White background
    new_frame[:img_height, :img_width:] = img

    # --- text properties ---
    text_height = int(img_height * 0.03)
    max_text_width = new_width - img_width
    FONT = FONT_DATA["font"]
    FONT_SCALE = FONT_DATA["font_scale"]
    THICKNESS = FONT_DATA["thickness"]

    # --- adjust text and line break. position text on the right side (100% of the frame width) ---
    curr_lines = wrap_text(log_text_curr, max_text_width)
    last_lines = wrap_text(log_text_last, max_text_width)

    # --- set text position and write lines into frame ---
    x_pos = img_width + int((new_width - img_height) * 0.03)
    line_height = text_height * 0.8

    for i in range(len(last_lines)):
        y_pos = int((i + 1) * line_height)
        cv2.putText(new_frame, last_lines[i], (x_pos, y_pos), FONT, FONT_SCALE, (128, 128, 128), THICKNESS)

    for i in range(len(curr_lines)):
        y_pos = int((i + 1 + len(last_lines)) * line_height)
        cv2.putText(new_frame, curr_lines[i], (x_pos, y_pos), FONT, FONT_SCALE, (0, 0, 0), THICKNESS)

    return new_frame




def video_log_synchronization(video_path=None):

    if video_path:
        cap = cv2.VideoCapture(video_path)

    # synchronize log with video frame
    frame_path = "/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings/003_TKA/"
    log_event_path = "data/keyframes_log/archive,143.tar.dir/vplog.2022-11-04-17_23_47_filtered.log_key_actions.json"

    all_frames = sorted(glob(frame_path + "*.jpg"))
    with open(log_event_path, "r") as f:
        log_events = json.load(f)

    log_text = ""
    new_frames_path = []
    for i in range(762, 800):
        # TODO: synchronize text and frame
        path = all_frames[i+736]    # offset
        img = cv2.imread(path)
        if str(float(i+1)) in list(log_events.keys()):
            log_text = log_events[str(float(i+1))]

        frame_with_text = create_frame_with_text(log_text, img)

        # save the frame
        img_path = f"/Users/yidima/UNI/Master/Semester_2/IDP/log_analysis/data/test/003_TKA/{os.path.basename(path)}"
        cv2.imwrite(img_path, frame_with_text)

        new_frames_path.append(img_path)

    return new_frames_path


if __name__ == '__main__':

    new_frames_path = video_log_synchronization()

    output_path = frames_to_video(new_frames_path, "/Users/yidima/UNI/Master/Semester_2/IDP/log_analysis/data/test/003_TKA")

    print(output_path)

    cap = cv2.VideoCapture("/Users/yidima/UNI/Master/Semester_2/IDP/log_analysis/data/videos/003_TKA/merged.mp4")
    cap.set(cv2.CAP_PROP_POS_FRAMES, 766)
    ret, frame = cap.read()
    log_text = "Das ist der Log text zu dem angezeigten Moment in der Aufnahme"
    img = cv2.imread("/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings/003_TKA/camera01_004401.jpg")

    new_frame = create_frame_with_text(log_text, frame, img)

    cv2.imwrite("/Users/yidima/UNI/Master/Semester_2/IDP/log_analysis/data/test/img_with_text.jpg", new_frame)
