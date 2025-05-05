import json
import os.path
import re
from datetime import datetime
from config import ORIGINAL_LOG_BASE_PATH, MESSAGES_TO_REMOVE, PHASES_MAKO_LABEL


def get_lines_at_time(time, log_lines):
    res_lines = []
    timestamp_pattern = re.compile(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}')
    timestamp_format = "%Y-%m-%d %H:%M:%S"

    i = 0
    try:
        while True:
            if i > len(log_lines):
                return res_lines, []

            curr_line = log_lines[i]
            curr_line_time = timestamp_pattern.search(curr_line)
            if curr_line_time is None:
                i = i + 1
                continue
            curr_line_time = curr_line_time.group()
            curr_line_time = datetime.strptime(curr_line_time, timestamp_format)

            # if the log line happens before or at the same time as the given second
            if time < curr_line_time:
                break

            res_lines.append(curr_line)
            i = i + 1

    except IndexError:
        pass
    except StopIteration:
        pass

    # delete lines from log_lines
    log_lines = log_lines[i:]
    return res_lines, log_lines



def get_time_difference(first_line, second_line):
    # regex for timestamp
    timestamp_format = "%Y-%m-%d %H:%M:%S"
    timestamp_pattern = re.compile(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}')

    # Extract the timestamps from the first and last lines
    start_time_str = timestamp_pattern.search(first_line).group()
    end_time_str = timestamp_pattern.search(second_line).group()

    # Convert the timestamp strings to datetime objects
    start_time = datetime.strptime(start_time_str, timestamp_format)
    end_time = datetime.strptime(end_time_str, timestamp_format)

    time_difference = end_time - start_time
    return time_difference


def get_duration(log_lines):
    duration = 0

    first_line = log_lines[0]
    last_line = log_lines[-1]
    duration = get_time_difference(first_line, last_line)

    return duration


def get_start_time(log_lines):
    timestamp_format = "%Y-%m-%d %H:%M:%S"
    timestamp_pattern = re.compile(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}')
    start_time_str = timestamp_pattern.search(log_lines[0]).group()

    start_time = datetime.strptime(start_time_str, timestamp_format)
    return start_time


# Adding patterns for 'robot start cache' and 'frame start cache'
def clean_log_v2(log_lines):
    cleaned_log = []

    # Regex patterns for unwanted entries
    warning_pattern = re.compile(r'WARNG')
    error_suppression_pattern = re.compile(r'ERROR|suppress|gray', re.IGNORECASE)
    file_path_pattern = re.compile(r'(/[\w/._-]+)')
    image_info_pattern = re.compile(r'Image|png|jpg|jpeg|bmp', re.IGNORECASE)
    robot_cache_pattern = re.compile(r'robot start cache', re.IGNORECASE)
    frame_cache_pattern = re.compile(r'frame start cache', re.IGNORECASE)
    caught_error_pattern = re.compile(r'CAUGHT AN ERROR:', re.IGNORECASE)
    loop_pattern = re.compile(r'Loop', re.IGNORECASE)
    send_cmd_pattern = re.compile(r'_SendCmd', re.IGNORECASE)
    button_text_pattern = re.compile(r'BUTTON TEXT TOO LONG', re.IGNORECASE)
    data_set_pattern = re.compile(r'Data::Set', re.IGNORECASE)
    create_haptic_pattern = re.compile(r'Create Haptic', re.IGNORECASE)
    triple_closing_brace_pattern = re.compile(r'^}}}')
    session_pattern = re.compile(r'Session', re.IGNORECASE)
    get_preference_pattern = re.compile(r'GetPreference', re.IGNORECASE)
    ndi_pattern = re.compile(r'NDI_type', re.IGNORECASE)
    crisis_pattern = re.compile(r'CRISIS', re.IGNORECASE)
    memory_pattern = re.compile(r'vmstat:|free:', re.IGNORECASE)
    application_pattern = re.compile(r'Application Version|Version:|Guidance Module', re.IGNORECASE)
    thread_pattern = re.compile(r'Thread GetSharedVal', re.IGNORECASE)


    for line in log_lines:
        # Skip lines that match unwanted patterns
        if (warning_pattern.search(line) or
            error_suppression_pattern.search(line) or
            file_path_pattern.search(line) or
            image_info_pattern.search(line) or
            robot_cache_pattern.search(line) or
            frame_cache_pattern.search(line) or
            caught_error_pattern.search(line) or
            loop_pattern.search(line) or
            send_cmd_pattern.search(line) or
            button_text_pattern.search(line) or
            data_set_pattern.search(line) or
            create_haptic_pattern.search(line) or
            triple_closing_brace_pattern.search(line) or
            session_pattern.search(line) or
            get_preference_pattern.search(line) or
            ndi_pattern.search(line) or
            crisis_pattern.search(line) or
            memory_pattern.search(line) or
            application_pattern.search(line) or
            thread_pattern.search(line)):
            continue

        # Append the cleaned log line if it passes all filters
        cleaned_log.append(line)

    return cleaned_log


# Remove lines with specific error messages
def filter_lines(file_path, messages_to_remove):
    filtered_lines = []
    with open(file_path, 'r') as file:
        for line in file:
            if not any(message in line for message in messages_to_remove):
                filtered_lines.append(line)
    return filtered_lines


# Function to extract relative timestamps of key actions
def extract_key_actions(log_content, key_actions):
    start_line = log_content[0]
    key_action_timestamp = {}
    timestamp_pattern = r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"

    for line in log_content:
        # Extract the timestamp from the line
        timestamp_match = re.match(timestamp_pattern, line)
        if timestamp_match:
            # timestamp = timestamp_match.group(1)

            # Check if any key action is present in the line
            for action in key_actions:
                if action in line:
                    # Store the action with the corresponding timestamp
                    key_action_timestamp[get_time_difference(start_line, line)] = action.replace("MakoLabel ", "")

    # Sort the dictionary by timestamps
    # sorted_key_actions = sorted(key_action_dict.items())

    return key_action_timestamp


def filter_all_log_files():
    """
    filters the log files from all takes defined at ORIGINAL_LOG_BASE_PATH and saves them into the folder "data/cleaned_logs_final"
    :return: None
    """

    take_paths = sorted(os.listdir(ORIGINAL_LOG_BASE_PATH))
    take_paths = [path for path in take_paths if not path.endswith(".gz")]

    # iterate through each take
    for log_dir in take_paths:
        log_dir_path = os.path.join(ORIGINAL_LOG_BASE_PATH, log_dir)  # .../AllSimulatedSessions/archive,4...
        dir_name = os.path.basename(log_dir_path)
        FILTERED_LOGDIR_BASE_PATH = os.path.join("../data/cleaned_logs_final/", dir_name)
        os.makedirs(FILTERED_LOGDIR_BASE_PATH, exist_ok=True)

        # check if current file is a dir
        if os.path.isdir(log_dir_path):
            log_dir_paths = []
            log = ""
            # log files can be in either the folder "log" or "logs"
            if os.path.isdir(os.path.join(log_dir_path, "log")):
                log_dir_paths = [path for path in os.listdir(os.path.join(log_dir_path, "log")) if path.startswith("vplog")]
                log_dir_paths = [path for path in log_dir_paths if not path.endswith(".gz")]
                log = "log"
            elif os.path.isdir(os.path.join(log_dir_path, "logs")):
                log_dir_paths = [path for path in os.listdir(os.path.join(log_dir_path, "logs")) if path.startswith("vplog")]
                log_dir_paths = [path for path in log_dir_paths if not path.endswith(".gz")]
                log = "logs"

            # for each log file in the log folder, filter out unnecessary entries and save them into a new log file in "data/cleaned_logs"
            for log_file in sorted(log_dir_paths):  # .../AllSimulatedSessions/archive,4.../log
                LOG_FILE_PATH = os.path.join(log_dir_path, log, log_file)  # .../AllSimulatedSessions/archive,4.../log/vplog...
                with open(LOG_FILE_PATH, "r") as f:
                    log_content = f.readlines()
                    print("duration: ", get_duration(log_content))

                # Clean the log file with the new filters
                FILTERED_FILE_PATH = os.path.join(FILTERED_LOGDIR_BASE_PATH, log_file + '_filtered.log')
                cleaned_log_content = filter_lines(LOG_FILE_PATH, MESSAGES_TO_REMOVE)
                cleaned_log_content = clean_log_v2(cleaned_log_content)

                # Save the further cleaned log to a new file
                with open(FILTERED_FILE_PATH, 'w') as cleaned_file:
                    cleaned_file.writelines(cleaned_log_content)


def extract_keyactions_all_takes(cleared_logs_path, key_actions):
    """
    takes the filtered log files from the directory "data/cleaned_logs" and iterates through all takes and logs files to extract
    the key action from them. They are each saved in a json in the folder "data/keyframes_log"
    :return: None
    """

    cleared_logs_paths = os.listdir(cleared_logs_path)

    for take_name in sorted(cleared_logs_paths):
        take_path = os.path.join(cleared_logs_path, take_name)
        KEY_ACTIONS_PATH = f"keyframes_log/{take_name}"
        os.makedirs(KEY_ACTIONS_PATH, exist_ok=True)

        if not os.path.isdir(take_path):
            continue

        log_paths = os.listdir(take_path)
        for log_name in sorted(log_paths):
            LOG_FILE_PATH = os.path.join(take_path, log_name)

            with open(LOG_FILE_PATH) as f:
                log_content = f.readlines()

            # Extract and display the key actions with timestamps
            sorted_key_actions = extract_key_actions(log_content, key_actions)
            print(sorted_key_actions)  # Display results to check

            # save the key actions
            with open(os.path.join(KEY_ACTIONS_PATH, log_name + "_key_actions.json"), "w") as f:
                json_key_actions = {str(td.total_seconds()): event for td, event in sorted_key_actions.items()}
                json.dump(json_key_actions, f, indent=4)


def main():
    key_actions = ["MakoLabel " + action for action in PHASES_MAKO_LABEL]
    cleared_logs_path = "../data/cleaned_logs"

    extract_keyactions_all_takes(cleared_logs_path, key_actions)


if __name__ == '__main__':
    filter_all_log_files()

    """log_path = "data/cleaned_logs/archive,4.tar.dir/vplog.2018-11-21-03_58_58_filtered"
    with open(log_path + ".log") as l:
        log_content = l.readlines()

    log_filtered = clean_log_v2(log_content)

    with open(log_path + "_n.log", "w") as f:
        f.writelines(log_filtered)
"""