import json
import os

rel_base_path = "data/relationships"
logs_base_path = "data/logs_json_format"
output_base_path = "data/fused_log_metadata"
meta_base_path = "data/node_meta_info"

def get_relations(take: str):
    with open(os.path.join(rel_base_path, "relationships_train.json"), "r") as f:
        rel_train = json.load(f)

    take_rels = [r for r in rel_train if r["take_name"] == f"{take}_MMOR"]
    return take_rels


def merge_log_with_constant_data(take: str):
    with open(os.path.join(logs_base_path, f"{take}_log.json"), "r") as log_file:
        logs_json = json.load(log_file)
    with open(os.path.join(meta_base_path, f"{take}.json"), "r") as meta_info:
        meta_info = json.load(meta_info)

    # enrich log lines with meta information
    output = {}
    for timestamp, log_lines in logs_json.items():
        output[timestamp] = {}
        output[timestamp]["log_lines"] = log_lines
        output[timestamp]["meta_info"] = meta_info

    # write into output file
    with open(os.path.join(output_base_path, f"{take}.json"), "w") as output_file:
        json.dump(output, output_file, indent=4)


if __name__ == '__main__':
    # ------- fuse meta information with each log line --------
    takes = ["001_PKA", "003_TKA", "004_PKA", "005_TKA", "006_PKA", "009_TKA", "011_TKA", "037_TKA"]
    for take in takes:
        merge_log_with_constant_data(take)
        print(f"finished with take {take}")