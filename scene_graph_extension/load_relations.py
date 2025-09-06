import json
import os.path
from pathlib import Path

takes = ["001_PKA", "003_TKA", "004_PKA", "005_TKA", "006_PKA", "009_TKA", "011_TKA", "037_TKA"]
take_to_timestamps = {}
timestamp_base_path = "/Volumes/T9/IDP/MM-OR_data/MM-OR_processed/timestamp_to_pcd_and_frame_list"
log_and_meta_data_base_path = "/Volumes/T9/IDP/MM-OR_data/MM-OR_processed/log_with_metadata"

def load_robot_metadata(sample):
    take_name = sample["take_name"].replace('_MMOR', '')
    timestamp_path = os.path.join(timestamp_base_path, take_name, "timestamp_to_pcd_and_frames_list.json")
    with Path(timestamp_path).open("r") as f:
        timestamps = json.load(f)
    simstation_idx_str = timestamps[int(sample['frame_id'])][1]['simstation']
    return simstation_idx_str


def load_relations(take: str):
    """
    loads the samples (that contain the relations) of the given take form one of the relationships_split.json files
    :param take: take name as string
    :return: list of dict entries as {take_name, frame_id, relationships}
    """
    test_split = "data/relationships/relationships_test.json"
    train_split = "data/relationships/relationships_train.json"
    valid_split = "data/relationships/relationships_validation.json"
    
    with open(test_split, "r") as f:
        test_data = json.load(f)
    with open(train_split, "r") as f:
        train_data = json.load(f)
    with open(valid_split, "r") as f:
        valid_data = json.load(f)

    # search for the take within the three files
    take_rels = [sample for sample in test_data if sample["take_name"] == f"{take}_MMOR" ]
    if len(take_rels) == 0:
        take_rels = [sample for sample in valid_data if sample["take_name"]==f"{take}_MMOR"]
    if len(take_rels) == 0:
        take_rels = [sample for sample in train_data if sample["take_name"]==f"{take}_MMOR"]

    return take_rels


def load_log_with_metadata(take: str):
    """
    Loads the log lines with their metadata of the given take
    :param take: take name as string
    :return: dict with the log lines
    """
    log_path = os.path.join(log_and_meta_data_base_path, take+".json")
    with Path(log_path).open("r") as f:
        log_metadata = json.load(f)
    return log_metadata


def fuse_log_with_rels(take: str):
    """
    fuses the log lines with the respective relationships of the given take
    :param take: take name as string
    :return: dict that includes the log lines and the relationships for each frame
    """
    take_rels_samples = load_relations(take)
    log_metadata = load_log_with_metadata(take)

    fused = log_metadata.copy()
    metadata = fused["000000"]["meta_info"]
    # {"take_name": "004_PKA_MMOR", "frame_id": "000001", "relationships": [["drape", "operating_table", "lyingOn"], ["drape", "patient", "lyingOn"], ["patient", "drape", "lyingOn"], ["patient", "operating_table", "lyingOn"]]},
    # {"take_name": "004_PKA_MMOR", "frame_id": "000002", "relationships": [["drape", "operating_table", "lyingOn"], ["drape", "patient", "lyingOn"], ["patient", "drape", "lyingOn"], ["patient", "operating_table", "lyingOn"]]},
    for sample in take_rels_samples:
        relations = sample["relationships"]
        simstation_idx = load_robot_metadata(sample)

        if str(simstation_idx) not in fused:
            fused[str(simstation_idx)] = {}
            fused[str(simstation_idx)]["log_lines"] = []
            fused[str(simstation_idx)]["meta_info"] = metadata

        fused[str(simstation_idx)]["relations"] = relations

    return fused

if __name__ == "__main__":
    takes = ["001_PKA", "003_TKA", "004_PKA", "005_TKA", "006_PKA", "009_TKA", "011_TKA", "037_TKA"]

    for take in takes:
        fused = fuse_log_with_rels(take=take)
        with open(os.path.join("data/fused_log_metadata_rels", take+".json"), "w") as f:
            json.dump(fused, f, indent=4)
        print("finished with take ", take)


