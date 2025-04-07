import json
import os
from itertools import product
from sklearn.linear_model import RANSACRegressor
from sklearn.metrics import mean_squared_error
import numpy as np
import glob
from config import LOG_TKA_PATHS, REC_TKA_PATHS, LOG_PKA_PATHS, REC_PKA_PATHS, LOG_REST_PATHS, REC_REST_PATHS
from pathlib import Path
from ransac import ransac_alignment, calc_alignment_score, extract_timestamps_and_labels, find_common_events


# load json
# Load all JSON files
log_files = glob.glob("data/keyframes_log/*/*.json")
recording_files = glob.glob("data/keyframes_rec/*.json")



def preprocess_rec_keyframe(rec_keyframe_json):
    new_keyframe_json = {}
    prev_action = ""

    for entry in rec_keyframe_json:
        frame = entry[0]
        action = entry[1]
        if prev_action == "":
            prev_action = action[0]
            new_keyframe_json[frame] = prev_action
            continue
        if len(action) == 1 and action[0] == prev_action:
            continue
        for a in action:
            if a != prev_action:
                prev_action = a
                new_keyframe_json[frame] = a
                break

    return new_keyframe_json


def load_time_key_events_from_json(file_path):
    """Load key events from JSON file."""
    with open(file_path, 'r', encoding='utf-8') as file:
        return {float(k): v for k, v in json.load(file).items()}



def match_all_tkas(log_paths, rec_paths):
    # initializations
    all_tka_logs_paths = [os.path.join(take, path) for take in log_paths for path in os.listdir(take)]
    matched_files = {}
    all_takes_scores = {}

    # for all recording files, calc the matching score with each log file and sort them accordingly
    for rec_path in rec_paths:
        rec_file_name = os.path.basename(rec_path)
        rec_dict = load_time_key_events_from_json(rec_path)
        scores = {}

        for log_path in all_tka_logs_paths:
            log_dict = load_time_key_events_from_json(log_path)

            # extract timestamps and events separately
            timestamp_rec, events_rec = extract_timestamps_and_labels(rec_dict)
            timestamp_log, events_log = extract_timestamps_and_labels(log_dict)

            # find common event pairs between recording and log events
            matching_pairs = find_common_events(events_rec, events_log)
            if not matching_pairs:
                print("no matching events!")
            else:
                # do the ransac alignment and calc the best offset and how many events have been successfully matched
                offset, inlier_mask = ransac_alignment(timestamp_rec, timestamp_log, matching_pairs)
                if offset is None:
                    print("RANSAC could not be performed!")
                else:
                    # calc the score of this pair
                    final_score, mse_score, matched_ratio = calc_alignment_score(offset, inlier_mask, timestamp_rec, timestamp_log, matching_pairs)
                    log_file_name = os.path.basename(log_path)
                    parent_dir = os.path.basename(os.path.dirname(log_path))
                    scores[os.path.join(parent_dir, log_file_name)] = final_score, mse_score, matched_ratio

        # update resulting jsons, add all matching scores for the current recording sorted by score. The best matching log file is the first in the list.
        all_takes_scores[rec_file_name] = sorted(scores.items(), key=lambda item: item[1][2], reverse=True)
        sorted_scores = sorted(scores.items(), key=lambda item: item[1][2], reverse=True)
        sorted_scores = {k: v for k, v in sorted_scores}
        matched_files[rec_file_name] = list(sorted_scores.items())[0]

    return all_takes_scores, matched_files



def test():
    # Load the key event data from JSON files
    recording_key_events = load_time_key_events_from_json("../data/keyframes_rec/001_PKA.json")
    log_key_events = load_time_key_events_from_json("../data/keyframes_log/archive,4.tar.dir/vplog.2018-11-21-03_58_58_filtered.log_key_actions.json")

    # Extract timestamps and labels
    timestamps_rec, labels_rec = extract_timestamps_and_labels(recording_key_events)
    timestamps_log, labels_log = extract_timestamps_and_labels(log_key_events)

    # Find matching events based on labels
    matching_pairs = find_common_events(labels_rec, labels_log)
    if not matching_pairs:
        print("No common key events found between recording and log.")
    else:
        # Perform RANSAC alignment and calculate score
        offset, inlier_mask = ransac_alignment(timestamps_rec, timestamps_log, matching_pairs)
        if offset is not None:
            final_score, mse_score, matched_ratio = calc_alignment_score(offset, inlier_mask, timestamps_rec, timestamps_log, matching_pairs)
            print(f"Best alignment offset: {offset:.2f}")
            print(f"Final compatibility score: {final_score:.2f}")
            print(f"Mean Squared Error (MSE): {mse_score:.2f}")
            print(f"Matching ratio (inliers/total events): {matched_ratio:.2%}")
        else:
            print("Alignment could not be performed.")


if __name__ == '__main__':

    mode = "REST" # take from {"PKA", "TKA", "REST"}
    all_files_scores, matched_files = match_all_tkas(LOG_REST_PATHS, REC_REST_PATHS)
    # save matching results
    with open(f"data/matching_results/all_takes_scores_{mode}.json", "w") as f:
        json.dump(all_files_scores, f, indent=4)
    with open(f"data/matching_results/matched_files_{mode}.json", "w") as f:
        json.dump(matched_files, f, indent=4)

    log_files_path = "../data/keyframes_log/archive,4.tar.dir"
    recordings_path = "data/keyframes_rec_filtered"


    """pka = "036"
    with open(f"data/keyframes_rec/{pka}_PKA.json", "r") as f:
        keyactions_rec = json.load(f)

    processed_rec_json = preprocess_rec_keyframe(keyactions_rec)

    with open(f"data/keyframes_rec_filtered/{pka}_PKA.json", "w") as f:
        json.dump(processed_rec_json, f, indent=4)
"""
