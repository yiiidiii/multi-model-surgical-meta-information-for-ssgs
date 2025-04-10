# Integrating Multi-Model Robot Meta-Information into Scene Graphs for holistic OR Modeling


## Goal
- Integration of multi modal (robot) information into generation of surgical semantic scene graphs
- More holistic modeling of operation rooms 
- Surgical Data Science

## Relevant Data Types in MMOR and Dataset Structure 
- 38 takes of simulated total/partial knee replacement surgeries 
- Raw Log files of Mako robot
- Screen recording of Mako surgical robot
- Other mp4 video files showing the surgical scene

## Log Files Filtering 
- Raw log files contain large amount of redundant information
- Filter the raw log files for lines with more value 
- Content that was filtered out:
  - warnings
  - error messages
  - robot memory 
  - other hardware specific stats
  - ...


## Synchronization with rest of MMOR dataset

### Keymoment Matching 

Finding out which log file(s) belong to which screen recordings. 

- Extract and match corresponding key moments in log files and screen recordings
- Beginning of each surgical phase as key moments
- Extract all occurring surgical phases in screen recordings with OCR
- Extract all occurring surgical phases in log files with string matching 

**Difficulties**
- no 1:1 matching between log files and screen recordings, more log files than recordings
- not all takes include a whole surgery
- inconventional namings of log files that gives no hint to corresponding recording

### Synchronization

- temporal matching between matched log files and screen recordings
- use RANSAC to find offset between log and recording
- use temporal offset to align and synchronize information 
- visualize log files for every second/frame of the surgery with recordings 


## Resulting Data Structure
- Individual filtered log files: json file for each take with second as key and log lines as value
- Synchronized information with rest of dataset: json file for each take with all meta data for each second of surgery. 