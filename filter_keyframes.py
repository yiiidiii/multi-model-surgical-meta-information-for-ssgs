import json

import cv2
import numpy as np
from matplotlib import pyplot as plt
from config import BALKENABSCHNITTE, SURGICAL_PHASE_REGION, PHASES_MAKO_LABEL, RECORDINGS_BASE_PATH, GREEN_RECS, GRAY_RECS
import os
import pytesseract
from tqdm import tqdm
from utils import find_closest_phrase
import re


def crop_image(image, res_img_name='cropped_region.jpg', top_perc=0.0, bottom_perc=1.0, left_perc=0.0, right_perc=1.0):
    """
    crop the image at the given borders
    :param image: image
    :param res_img_name: name of cropped image
    :param top_perc: percentage from top border
    :param bottom_perc: percentage from bottom border
    :param left_perc: percentage for left border
    :param right_perc: percetage for right border
    :return: cropped image
    """

    # Get the dimensions 
    height, width, _ = image.shape

    # Convert percentages to pixel values
    top = int(top_perc * height)
    bottom = int(bottom_perc * height)
    left = int(left_perc * width) 
    right = int(right_perc * width)  

    # Crop 
    cropped_image = image[top:bottom, left:right]

    # Save or display the cropped image
    cv2.imwrite(res_img_name, cropped_image)

    # To display the cropped image
    # cv2.imshow('Cropped Image', cropped_image)
    """cv2.waitKey(0)
    cv2.destroyAllWindows()"""
    return cropped_image



def green_detection(image, green_threshold=0.5):

    # Convert the image to HSV color space for color detection
    hsv_image = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # color range for detecting "green"
    lower_green = np.array([40, 40, 40])
    upper_green = np.array([80, 255, 255])

    # Mask the image to keep only the green areas
    mask = cv2.inRange(hsv_image, lower_green, upper_green)

    # calc percentage of green pixels
    green_pixels = np.count_nonzero(mask)
    total_pixels = image.shape[0] * image.shape[1]
    green_percentage = green_pixels / total_pixels

    # Display the original image and the green-highlighted version

    def _visualize(image, green_output):
        plt.figure(figsize=(12, 6))
        plt.subplot(1, 2, 1)
        plt.imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        plt.title('Original Image')

        plt.subplot(1, 2, 2)
        plt.imshow(cv2.cvtColor(green_output, cv2.COLOR_BGR2RGB))
        plt.title('Green Color Detection')

        plt.show()

    # Check if the percentage of green pixels exceeds the threshold (50% by default)
    if green_percentage >= green_threshold:
        return True
    else:
        return False



def phase_recognition_frame_grey(image):
    """
    extracts the string in the given image and returns it. The language is German
    :param image: image with string
    :return: extracted string
    """
    cropped_image = crop_image(image, "cropped_region_gray.jpg", SURGICAL_PHASE_REGION[0], SURGICAL_PHASE_REGION[1],
                               SURGICAL_PHASE_REGION[2], SURGICAL_PHASE_REGION[3])


    gray_image = cv2.cvtColor(cropped_image, cv2.COLOR_BGR2GRAY)
    text = pytesseract.image_to_string(gray_image, lang='deu')

    return text



def phase_recognition_frame_green(image):
    # Crop the image at surgical phase indication region
    image = crop_image(image, "cropped_region.jpg", 0.01, 0.04, 0.11, 0.73)
    
    # crop image for all surgical phases 
    status_phases = []
    for phase, loc in BALKENABSCHNITTE.items():
        path = os.path.join("data/phases_img/", phase + '.jpg')
        cropped_image = crop_image(image, res_img_name=path, left_perc=loc[0], right_perc=loc[1])
        
        # test if they are green (active)
        status = green_detection(cropped_image)
        status_phases.append([phase, status])
        
    # return phase 
    return status_phases


def get_status_phases_take_green(take_base_path):

    take_status_phases = {}
    prev_phase = []
    keyframes = []

    # iterate through all frames in the take and find out their phase
    for file_name in sorted(os.listdir(take_base_path)):
        full_path = os.path.join(take_base_path, file_name)

        # recognize the phase of the current image
        if os.path.isfile(full_path) and file_name.lower().endswith('.jpg'):
            current_image = cv2.imread(full_path)
            status_phases_frame = phase_recognition_frame_green(current_image)
            status_phases_frame_fil = [el for el in status_phases_frame if el[1] is True]
            # status_phases_frame_fil = [item for sublist in status_phases_frame_fil for item in sublist]

            # if the previous phase is different from the phase in the current image, a phase change has happened and the current frame is a keyframe.
            if status_phases_frame_fil != prev_phase and len(status_phases_frame_fil) > 0:
                keyframes.append((file_name, [phase[0] for phase in status_phases_frame_fil]))
                print(f"phase change at frame {file_name}")
                prev_phase = status_phases_frame_fil

            """# if the previous phase is different from the phase in the current image, a phase change has happened and the current frame is a keyframe.
            if status_phases_frame_fil != prev_phase:
                if len(status_phases_frame_fil) > 0:
                    keyframes.append((file_name, [phase[0] for phase in status_phases_frame_fil]))
                else:
                    keyframes.append(status_phases_frame_fil)
                print(f"phase change at frame {file_name}")
                prev_phase = status_phases_frame_fil"""

            # collect status phases of all frames
            take_status_phases[file_name] = status_phases_frame_fil

    with open(f"data/status_phases_all_frames/{os.path.basename(take_base_path)}.json", "w") as f:
        json.dump(take_status_phases, f, indent=4)

    return keyframes


def get_status_phase_take_grey(take_base_path):
    """
    Extracts the surgical phase from all frames in the take corresponding to the given path.
    The phase extraction is done with log_text recognition on the right bottom side of the frame.
    Keyphrases following the keyword "MakoLabels"
    :param take_base_path: base path to the frames of the take.
    :return: list of keyframes of this take
    """
    take_status_phases = {}
    prev_phase_name = ""
    prev_phase_frame = ""
    keyframes = {}
    extraced_phase_scores = {}

    # iterate through all frames in the take and find out their phase
    for file_name in tqdm(sorted(os.listdir(take_base_path))):
        full_path = os.path.join(take_base_path, file_name)

        if not os.path.isfile(full_path) or not file_name.lower().endswith(".jpg"):
            continue

        # extract the time from the file name
        file_name_stripped = str(int(re.search(r'_0*(\d+)\.', file_name).group(1)))


        current_image = cv2.imread(full_path)
        phase_current = phase_recognition_frame_grey(current_image)
        phase_current_cor, score = find_closest_phrase(phase_current, PHASES_MAKO_LABEL)
        extraced_phase_scores[file_name] = phase_current.strip(), score

        # if frame has no phase, the frame is in between two phases -> ignore
        if phase_current_cor is None:
            take_status_phases[file_name] = []
            continue

        # if the phase changes, set the keyframe to the last frame of the last phase to jump over the loading screen
        # update running variables
        if prev_phase_name != phase_current_cor:
            keyframes[prev_phase_frame if prev_phase_name != "" else file_name_stripped] = phase_current_cor
            prev_phase_name = phase_current_cor

        take_status_phases[file_name] = phase_current_cor
        prev_phase_frame = file_name_stripped

    return keyframes, take_status_phases, extraced_phase_scores



def all_takes_phase_recognition_green():
    takes_base_path = '/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings'
    gray = ["003_TKA", "005_TKA", "007_TKA", "009_TKA", "011_TKA", "037_TKA", "038_TKA"]

    for take_name in sorted(os.listdir(takes_base_path)):
        if take_name in gray:
            continue

        full_path = os.path.join(takes_base_path, take_name)
        if os.path.isdir(full_path):
            keyframes = get_status_phases_take_green(full_path)

            with open(f"data/keyframes_rec/{os.path.basename(take_name)}.json", "w") as f:
                json.dump(keyframes, f, indent=4)

    # Load the image
    image_path = '/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings/001_PKA/camera01_001177.jpg'  # Replace with your image path
    image = cv2.imread(image_path)

    # Crop the image at surgical phase indication region
    status_phases = phase_recognition_frame_green(image=image)
    print(status_phases)


def all_takes_phase_recognition_grey(base_path_all_takes, take_names):
    """
    extracts the surgical phases for each frame for each take and all surgical phase changes in all takes.
    Additionally, the similarity score between the chosen surgical phase and the extracted one is computed for easier debugging.
    Writes the results into respective json files.
    :param base_path_all_takes: Base path of the takes
    :param take_names: name of the takes
    :return: None
    """
    for take_name in sorted(os.listdir(base_path_all_takes)):
        if take_name not in take_names:
            continue

        full_path = os.path.join(base_path_all_takes, take_name)
        if os.path.isdir(full_path):
            keyframes, take_status_phases, extracted_phase_scores = get_status_phase_take_grey(full_path)

            with open(f"data/keyframes_rec/{os.path.basename(take_name)}.json", "w") as f:
                json.dump(keyframes, f, indent=4)
            with open(f"data/status_phases_all_frames/{os.path.basename(take_name)}.json", "w") as f:
                json.dump(take_status_phases, f, indent=4)
            with open(f"data/rec_phase_scores/{os.path.basename(take_name)}", "w") as f:
                json.dump(extracted_phase_scores, f, indent=4)

        print("finished take: ", take_name)



if __name__ == '__main__':

    # keyframes, take_status_phases, extracted_phase_scores = get_status_phase_take_grey("data/test/phase_extraction_04PKA")

    all_takes_phase_recognition_grey(RECORDINGS_BASE_PATH, GRAY_RECS)
    all_takes_phase_recognition_grey(RECORDINGS_BASE_PATH, GREEN_RECS)

    """# Load the image
    image_path = '/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings/003_TKA/camera01_004496.jpg'  # Replace with your image path
    image = cv2.imread(image_path)
    # Crop the image at surgical phase indication region
    status_phase = phase_recognition_frame_grey(image=image)
    print(status_phase)"""


