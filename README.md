# Integrating Multi-Model Robot Meta-Information into Scene Graphs for holistic OR Modeling


## Goal
- Integration of multi modal (robot) information into generation of surgical semantic scene graphs
- More holistic modeling of operation rooms 
- Surgical Data Science

## Relevant Data Types in MMOR and Dataset Structure 
- 38 takes of simulated total/partial knee replacement surgeries 
- Raw Log files of Mako robot
- Screen recording of Mako surgical robot
- Other mp4 video files showing the surgical scene from different viewpoints

## Log Files Filtering 
- Raw log files contain large amount of redundant information
- Filter the raw log files for lines with more value 
- Content that was filtered out:
  - Warnings
  - Error messages
  - Robot memory 
  - Other hardware specific stats
  - Stryker specific strings 
  - ...
- Specific content in `clean_log_v2(...)` in `extraction/logs_processing.py `
- Filtered logs can be found in the folder `data/cleaned_logs_final`

## Config File
The config file (`config.py`) contains much information such as:
- Log and recording categories
  - Green and gray recordings
  - TKA and PKA log
  - REST logs and recordings, for which we could not find a final matching that we were sure about
- It also contains information on which log files are identical to each other, but have different names
- Base paths for log and recording directories
- Positions of the key phrases in the recordings used for matching 
- Messages to remove during log filtering
- Key phrases used for matching
- Font information for visualization of matching rec and recording


## Synchronization with rest of MMOR dataset

### Keyphrase Matching (between log and recording)

There are 21 screen recordings and 56 log files, meaning that there is an 1:n mapping between them. 
We find out which log file(s) belong to which screen recordings with key phase matching: 

- Keyphrase selection: There is a set of key phrases appearing in both log files and screen recordings.
  - Mostly button presses when switching surgical phases 
    - In recordings: Current surgical phase is displayed in the same position in the lower right corner in each frame.
    - In log files: Button presses for switching surgical phases generated a corresponding log line 
  - Specific key phrases are in the **PHASES_MAKO_LABEL** list in the `config.json` file
- Keyphrase extraction: Extract and match corresponding key moments in log files and screen recordings.
  - Extract all occurring surgical phases in screen recordings with OCR (`extraction/recs_processing.py`)
  - Extract all occurring surgical phases in log files with string matching (`extraction/logs_processing.py`)

  
**Difficulties**
- No 1:1 matching between log files and screen recordings, more log files than recordings
- Not all takes include a whole surgery
- Inconventional namings of log files that gives no hint to corresponding recording. Timestamps in the file names are incorrect and do not reflect the actual time or recording.


### Synchronization
Once the logs and recordings are matched, still have to be temporally aligned to know what log entries are generated at which second in the recording
temporal matching between matched log files and screen recordings. Here, we also have to consider the 1:n relationship and find the temporal offset of every log file 
matching to the same recording.

### RANSAC
We solve the matching and synchronization problem simultaneously with RANSAC (in `matching/ransac.py`): 
- Create pairs of identical key phrases between the log and recording (common events) and save their timestamps (`find_common_events(...)`)
- Perform RANSAC alignment to find offset between logs and recording (`ransac_alignment(...)`):
  - At least 2 pairs/common events must be present
  - A common event is considered a match if they happen within 10 seconds 
- Calculate an alignment score to rank each log and recording pair (`calc_alignment_score(...)`)
  - Score based on MSE of time difference between common events   
  - The pair with the lowest score is chosen as the "matched" log and recording pair.
- Calculates the temporal offset between every compared log-recording pair, so that the temporal alignment can be directly solved for matching pairs

**Visualization**

To visualize the resulting temporal alignment for a log-recording pair, generate an image showing both timelines and the timepoints of each common event (`matching/visualization.py`). 
For matching pairs, the common events should be vertically aligned. The resulting image can be found in `matching/timeline_alignment.png`. 
The offset is also shown on the bottom left. 

### Results
- Keyframes from each screen recording and log file containing the switches between surgical phases mentioned above
are documented in the folders `keyframes_log` and `keyframes_rec` respectively.
- Matched pairs of screen recordings and log files are documented in the json file: 
`data/matching_results/matching_final.json`


## Videos for Matched Recording and Log Files

## Synchronization with the Rest of MM-OR Dataset


## Resulting Data Structure
- Individual filtered log files: json file for each take with second as key and log lines as value
- Synchronized information with rest of dataset: json file for each take with all meta data for each second of surgery. 