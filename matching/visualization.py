import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch
import seaborn as sns
from ransac import calc_alignment_score, ransac_alignment, find_common_events, extract_timestamps_and_labels
from matching import load_time_key_events_from_json



def visualize_timeline_alignment(timestamp_rec, timestamp_log, matching_pairs, offset, inlier_mask):
    """
    Visualize the alignment of two timelines with RANSAC results.

    Args:
        timestamp_rec: List of timestamps from recording
        timestamp_log: List of timestamps from log
        matching_pairs: List of tuples containing indices of matching events
        offset: Time offset calculated by RANSAC
        inlier_mask: Boolean array indicating which pairs are inliers
    """
    # Create figure and axis
    plt.style.use('seaborn')
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 8), height_ratios=[1, 1])
    fig.suptitle('Timeline Alignment Visualization', fontsize=14)

    # Plot settings
    timeline_height = 0.3
    inlier_color = '#2ecc71'
    outlier_color = '#e74c3c'
    marker_size = 100

    """# Normalize timestamps for better visualization
    min_time = min(min(timestamp_rec), min(timestamp_log))
    timestamp_rec = np.array(timestamp_rec) - min_time
    timestamp_log = np.array(timestamp_log) - min_time"""

    # Plot recording timeline
    ax1.scatter(timestamp_rec, np.zeros_like(timestamp_rec),
                c='blue', s=marker_size, alpha=0.6, label='Recording Events')
    ax1.axhline(y=0, color='gray', linestyle='-', alpha=0.3)
    ax1.set_ylabel('Recording\nTimeline')

    # Plot log timeline (with offset applied)
    ax2.scatter(timestamp_log - offset, np.zeros_like(timestamp_log),
                c='red', s=marker_size, alpha=0.6, label='Log Events')
    ax2.axhline(y=0, color='gray', linestyle='-', alpha=0.3)
    ax2.set_ylabel('Log Timeline\n(Offset Applied)')

    # Draw connections between matching pairs
    for idx, (rec_idx, log_idx) in enumerate(matching_pairs):
        rec_time = timestamp_rec[rec_idx]
        log_time = timestamp_log[log_idx] - offset

        color = inlier_color if inlier_mask[idx] else outlier_color
        linestyle = '-' if inlier_mask[idx] else '--'
        alpha = 0.8 if inlier_mask[idx] else 0.3

        con = ConnectionPatch(
            xyA=(rec_time, 0), xyB=(log_time, 0),
            coordsA="data", coordsB="data",
            axesA=ax1, axesB=ax2,
            color=color, linestyle=linestyle, alpha=alpha
        )
        fig.add_artist(con)

    # Add legend for connections
    custom_lines = [plt.Line2D([0], [0], color=inlier_color, linestyle='-'),
                    plt.Line2D([0], [0], color=outlier_color, linestyle='--')]
    ax1.legend(custom_lines, ['Inliers', 'Outliers'])

    # Set axis labels and limits
    ax1.set_xticklabels([])
    max_time = max(max(timestamp_rec), max(timestamp_log + offset))
    ax1.set_xlim(-max_time * 0.05, max_time * 1.05)
    ax2.set_xlim(-max_time * 0.05, max_time * 1.05)

    # Add offset information
    plt.figtext(0.02, 0.02, f'Calculated offset: {offset:.2f} seconds',
                fontsize=10, ha='left')

    # Add statistics
    inlier_count = np.sum(inlier_mask)
    total_pairs = len(matching_pairs)
    inlier_ratio = inlier_count / total_pairs * 100
    stats_text = f'Inliers: {inlier_count}/{total_pairs} ({inlier_ratio:.1f}%)'
    plt.figtext(0.98, 0.02, stats_text, fontsize=10, ha='right')

    plt.tight_layout()
    return fig


def plot_error_distribution(timestamp_rec, timestamp_log, matching_pairs, offset, inlier_mask):
    """
    Plot the distribution of alignment errors to help visualize the RANSAC results.
    """
    # Calculate errors for all pairs
    errors = []
    for rec_idx, log_idx in matching_pairs:
        rec_time = timestamp_rec[rec_idx]
        log_time = timestamp_log[log_idx] + offset
        errors.append(abs(rec_time - log_time))

    errors = np.array(errors)

    # Create figure
    plt.figure(figsize=(10, 5))

    # Plot error distribution
    sns.histplot(errors, bins=30, color='gray', alpha=0.3)

    # Highlight inlier and outlier distributions
    sns.histplot(errors[inlier_mask], bins=30, color='green', alpha=0.5, label='Inliers')
    sns.histplot(errors[~inlier_mask], bins=30, color='red', alpha=0.5, label='Outliers')

    plt.title('Distribution of Alignment Errors')
    plt.xlabel('Absolute Error (seconds)')
    plt.ylabel('Count')
    plt.legend()

    return plt.gcf()


def test():
    # Load the key event data from JSON files
    log_p = "archive,4.tar.dir/vplog.2018-11-21-03_58_58_filtered.log_key_actions.json"
    recording_key_events = load_time_key_events_from_json("data/keyframes_rec/012_PKA.json")
    log_key_events = load_time_key_events_from_json(f"data/keyframes_log/{log_p}")

    # Extract timestamps and labels
    timestamps_rec, labels_rec = extract_timestamps_and_labels(recording_key_events)
    timestamps_log, labels_log = extract_timestamps_and_labels(log_key_events)

    # Find matching events based on labels
    matching_pairs = find_common_events(labels_rec, labels_log)
    if not matching_pairs:
        print("No common key events found between recording and log.")
    else:
        # Perform RANSAC alignment
        offset, inlier_mask = ransac_alignment(timestamps_rec, timestamps_log, matching_pairs)
        if offset is not None:
            print("Offset: ", offset)
            fig1 = visualize_timeline_alignment(timestamps_rec, timestamps_log, matching_pairs, offset, inlier_mask)
            fig1.savefig('matching/timeline_alignment.png', dpi=300, bbox_inches='tight')
        else:
            print("Alignment could not be performed.")


if __name__ == '__main__':
    test()

# Example usage:
"""
# After running your RANSAC alignment:
fig1 = visualize_timeline_alignment(timestamp_rec, timestamp_log, matching_pairs, offset, inlier_mask)
fig2 = plot_error_distribution(timestamp_rec, timestamp_log, matching_pairs, offset, inlier_mask)

# Save or display the figures
fig1.savefig('timeline_alignment.png', dpi=300, bbox_inches='tight')
fig2.savefig('error_distribution.png', dpi=300, bbox_inches='tight')
plt.show()
"""