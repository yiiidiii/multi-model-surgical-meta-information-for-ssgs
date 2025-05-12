import json
import re
import datetime
import sys
from collections import defaultdict

from PIL.ImageChops import offset

from extraction.logs_processing import get_duration

timestamp_pattern = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})')
timestamp_format = '%Y-%m-%d %H:%M:%S'

def get_median_time(log_lines):
    median_idx = len(log_lines) // 2
    match = timestamp_pattern.search(log_lines[median_idx].strip()).group()
    # median_time_str = str(match)
    median_time = datetime.datetime.strptime(match, timestamp_format)
    return median_time


def parse_log_to_json(log_content, offset):
    median_time = get_median_time(log_content) # in datetime format

    # Parse each line
    parsed_lines = []
    start_time = None
    end_time = None
    for line in log_content:

        # Parse the timestamp
        timestamp_str = timestamp_pattern.search(line.strip()).group()
        if timestamp_str:
            timestamp = datetime.datetime.strptime(timestamp_str, timestamp_format)

            # check whether it is "valid" timestamp. If not, discard
            if timestamp < median_time - datetime.timedelta(hours=6) or timestamp > median_time + datetime.timedelta(hours=6):
                continue

            # Set start time if this is the first timestamp, update end time
            if start_time is None:
                start_time = timestamp
            end_time = timestamp

            # Calculate seconds from start and create line entry
            seconds_from_start = int((timestamp - start_time).total_seconds())
            parsed_lines.append({
                'timestamp': timestamp_str,
                'seconds_from_start': seconds_from_start,
                'raw_line': line
            })

    if not parsed_lines:
        return {}  # Return empty dict if no valid log lines

    # Initialize dictionary with empty lists for all seconds in range
    total_seconds = int((end_time - start_time).total_seconds())
    result = {}
    for sec in range(total_seconds + 1 + offset):
        result[f"{sec:0>6}"] = []

    # Add log lines to their respective seconds
    for line in parsed_lines:
        result[f"{line['seconds_from_start']+offset:0>6}"].append(line['raw_line'])

    return result




# get matching results
with open("data/matching_results/matching_final.json", "r") as matched_res:
    matching_results = json.load(matched_res)

# write the logs into jsons
for take, match in matching_results.items():
    log_path = match["log_file_path"]
    offset = match["offset"]

    with open(log_path, "r") as log_file:
        log_lines = log_file.readlines()
    log_json = parse_log_to_json(log_lines, offset)

    with open(f"data/logs_json_format/{take}_log.json", "w") as l:
        json.dump(log_json, l, indent=4)
