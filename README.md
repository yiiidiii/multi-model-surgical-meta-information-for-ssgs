# Integrating Multi-Model Robot Meta-Information into Scene Graphs for holistic OR Modeling


## Goal
Modern ORs are using an increasing amount of technology and data sources that help us better understand and optimize surgical procedures. 
Currently, OR modeling primarily relies on Semantic Scene Graphs, or SSGs, which provide both logical and visual representations of surgical scenes and interventions.
But the holistic aspect of OR modeling can be improved by incorporating information from **multiple domains and modalities**.

Nowadays, with a rise in medical robots during surgery, the amount of surgical information from robots also naturally increases.
The Mako robot from the company stryker for example, offers not only more visual information on its screen, but also raw information from log files.
We think that information from medical robots has the potential to be incorporated into OR modeling for creating a more holistic representation of the OR. 

In this project, we integrate multi-modal (robot) information into the generation of surgical SSGs. 


## Relevant Data Types in MM-OR and Dataset Structure
- 38 takes of simulated total/partial knee replacement surgeries 
- Raw Log files of Mako robot
- Screen recording of Mako surgical robot
- Other mp4 video files showing the surgical scene from different viewpoints
- SSG relationship annotations for each surgery.

The dataset can be found [here](https://github.com/egeozsoy/MM-OR/tree/master).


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


## Log Files Filtering
Raw log files contain large amount of redundant information. So before we use them for our project, we filter the raw log files for lines with more value. 
Content that was filtered out include:
  - Warnings
  - Error messages
  - Robot memory 
  - Other hardware specific stats
  - Stryker specific strings 
  - ...

The specific entries that are filtered out can be found in `clean_log_v2(...)` in `extraction/logs_processing.py `.
The filtered logs can be found in the folder `data/cleaned_logs_final`.


## Synchronization with rest of MM-OR dataset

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
We created a synchronized view between the four simstation recordings of each surgery and the corresponding log entries. 
The recordings are on the left while the log lines are on the right side of the window. Workflow in `merge_videos(...)` in `synchronization/synch_simstations.py`
- **Simstation**: The simstation recordings are formated so that screen recording of the robot is on top of the remaining
3 recordings and bigger.
  - Details in combine_views(...) in `synchronization/synch_simstations.py`.
- **Log Lines**: For each frame, the previous log lines and the current ones are shown on the video, while the previous ones are displayed in grey and have an upper limit
of 3 log entries. For each entry, the log line gets cut off at max 490 characters to save space and show all log lines. 
  - Details in `create_frame_with_text(...)` in `synchronization/synch_video_log.py`.
  
Results can be seen in the folder `data/videos/<take num>`.

## Synchronization with the Rest of MM-OR Dataset
To be able to synchronize the Mako robot log information with the rest of the MM-OR dataset and create extended surgical scene graph for each
defined timepoint of the dataset, we have to convert the log information into a format that is compatible with MM-OR.

### Postprocess Log Information
In `post_process/log_json_generation.py`, we create json files that contain the log lines for each second of the operation. 
  - The time is synchronized with the corresponding recording (by using the offset calculated during the matching and synchronization step) 
    and starts at time point 0.
  - Due to the inconsistencies in the log files, some of them contain very big time jumps that don't make sense for the scale of one surgery. After more investigation, 
    these time jumps do not affect a significant amount of important log information, therefor we decided to discard any log lines that are outside of a 6 hour time window 
    centered at the  median time point of the surgery.
  - The resulting json files to the corresponding log lines can be found in the folder `data/logs_json_format`.

### Static Augmented Metadata
For each take, we defined a set of metadata that is static for all timepoints in the surgery. 
This information includes augmented attributes of the medical staff and the patient. We created this meta information to stress the concept of extending SSGs with multi-modal metadata -   
Not only in form of medical robots, but also from human actors in the OR. 
The static metadata for each take can be found in the folder `data/node_meta_info`. 

### Merging Everything Together
Now we have the Mako robot log information, the augmented metadata from the patient and medical staff, and have to fuse it with the SSG relationship information from the 
MM-OR dataset. 

First, we merge the log information and the metadata together in `scene_graph_extension/fuse_log_and_metadata.py`. The resulting json files contain the constant metadata as
well as the log information for every time point of the take. The json files can be found in `data/fused_log_metadata`.

Afterward, we can merge the fused metadata-log lines information with the [relationships](https://github.com/egeozsoy/MM-OR/tree/master/scene_graph_generation/data) from MM-OR. The main logic for the merge is can be found in `scene_graph_extension/load_relations.py`, 
the resulting json files in the folder `data/fused_log_metadata_rels`. Since not all timepoints are annotated with relationship labels, the json files will have 
timepoints with empty relationship labels. 


## Resulting Data Structure
- Individual filtered log files: json file for each take with second as key and log lines as value
- Synchronized information with rest of dataset: json file for each take with all metadata for each second of surgery. 