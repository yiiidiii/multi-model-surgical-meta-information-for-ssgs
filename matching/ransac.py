from sklearn.linear_model import RANSACRegressor
from sklearn.metrics import mean_squared_error
from sklearn.linear_model import LinearRegression
import numpy as np


def extract_timestamps_and_labels(events_dict):
    timestamps = list(events_dict.keys())
    events = list(events_dict.values())
    return timestamps, events


def find_common_events(labels_rec, labels_log):
    common_events = set(labels_log).intersection(set(labels_rec))
    common_events = [(i, j) for i, label_rec in enumerate(labels_rec) for j, label_log in enumerate(labels_log) if label_rec == label_log
                     and label_rec in common_events]
    return common_events


class FixedSlopeRegressor(LinearRegression):
    def fit(self, X, y):
        self.coef_ = np.array([1.0])
        self.intercept_ = np.mean(y - X.ravel())
        return self


def ransac_alignment(timestamp_rec, timestamp_log, matching_pairs):
    """
    Aligns events/actions from the recoding and log with ransac and returns the optimal offset and the inlier mask
    :param timestamp_rec: timestamps and corresponding actions from the recording file -> List[Tuple]
    :param timestamp_log: timestamps and corresponding actions from the log file -> List[Tuple]
    :param matching_pairs: indices of matching action pairs -> List[(rec_index, log_index)]
    :return: offset and inlier mask of ransac
    """
    # if less than 2 matching pair, not enough for ransac
    if len(matching_pairs) < 2:
        return None, None

    rec_times = np.array([timestamp_rec[i] for i, _ in matching_pairs]).reshape(-1, 1)
    log_times = np.array(([timestamp_log[j] for _, j in matching_pairs]))

    ransac = RANSACRegressor(estimator=FixedSlopeRegressor(), residual_threshold=10, min_samples=2)
    try:
        ransac.fit(rec_times, log_times)
    except ValueError:
        return None, None

    offset = ransac.estimator_.intercept_
    inlier_mask = ransac.inlier_mask_

    masked_pairs = [pair for i, pair in enumerate(matching_pairs) if inlier_mask[i]]
    print("matching pairs: ", masked_pairs)
    return offset, inlier_mask


def calc_alignment_score(offset, inlier_mask, timestamp_rec, timestamp_log, matching_pairs):
    # compute the score for the alignment of timestamps
    matched_diffs = []
    for i, j in matching_pairs:
        rec_time = timestamp_rec[i]
        log_time = timestamp_log[j] - offset
        matched_diffs.append(abs(rec_time-log_time))
    mse_score = mean_squared_error([0] * len(matched_diffs), matched_diffs)

    # calc matched ratio
    num_events = len(timestamp_rec) + len(timestamp_log)
    matched_ratio = sum(inlier_mask) / num_events

    # calc the final score based on mse and matched ratio. The lower the better the match
    final_score = (1 - matched_ratio) ** 3 * mse_score
    return final_score, mse_score, matched_ratio

