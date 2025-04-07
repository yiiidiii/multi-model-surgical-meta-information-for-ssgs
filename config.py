# Define the file paths
import glob
import os.path
import cv2

ORIGINAL_LOG_BASE_PATH = '/Users/yidima/UNI/Master/Semester_2/IDP/AllSimulatedSessions'  # Replace with the path to your original log file
RECORDINGS_BASE_PATH = '/Users/yidima/UNI/Master/Semester_2/IDP/screen_recordings'
ALL_LOG_KEYFRAMES_PATHS = glob.glob("data/keyframes_log")

GRAY_RECS = ["003_TKA", "005_TKA", "007_TKA", "009_TKA", "011_TKA", "037_TKA", "038_TKA"]
GREEN_RECS = ["001_PKA", "002_PKA", "004_PKA", "006_PKA", "008_PKA", "010_PKA", "012_PKA", "014_PKA", "015-018_PKA",
              "019-022_PKA", "023-032_PKA", "033_PKA", "035_PKA", "036_PKA"]
REST_RECS = ["007_TKA", "038_TKA", "010_PKA", "012_PKA"]

LOG_TKA = ["", ",8", ",4", ",123", ",124", ",131", ",132", ",133", ",134", ",137", ",138", ",139", ",140", ",143"] # 123, 124, 137 identical
LOG_PKA = [",125", ",126", ",127", ",128", ",135", ",141", ",142"] # (127, 130) (126, 129) identical
LOG_REST = ["", ",8", ",9", ",131", ",132", ",133", ",134", ",135"] # 125, 128 identical. 141, 125 ppbly matched to 002, 008

LOG_TKA_PATHS = [os.path.join("data/keyframes_log", f"archive{name}.tar.dir") for name in LOG_TKA]
REC_TKA_PATHS = [os.path.join("data/keyframes_rec", f"{name}.json") for name in GRAY_RECS]

LOG_PKA_PATHS = [os.path.join("data/keyframes_log", f"archive{name}.tar.dir") for name in LOG_PKA]
REC_PKA_PATHS = [os.path.join("data/keyframes_rec", f"{name}.json") for name in GREEN_RECS]

LOG_REST_PATHS = [os.path.join("data/keyframes_log", f"archive{name}.tar.dir") for name in LOG_TKA + LOG_PKA]
REC_REST_PATHS = [os.path.join("data/keyframes_rec", f"{name}.json") for name in REST_RECS]



# List of messages to remove
MESSAGES_TO_REMOVE = [
    "Robot suppressing error",
    "Robot Start cache",
    "Frame Start cache",
    "Robot _CeCommand",
    "Robot Stop cache",
    "Loop Pause",
    "GetPreference NumDisplay",
    "Loop Stopped",
    "Loop Start"
]

KEY_ACITONS = [
    "MakoMenubutton Fallplanung", 
    "MakoMenubutton RIO-Kontrolle vor OP", 
    "MakoMenubutton Knochenregistrierung", 
    "MakoMenubutton Knochenvorbereitung", 
    "MakoMenubutton Intra-Op Planung", 
    "MakoMenubutton Abschluss des Falls",
    "MakoMenuButton Optionen"
]

BALKENABSCHNITTE = {
    "Fallplanung": (0, 1*(1/6)), 
    "RIO-Kontrolle vor OP": (1*(1/6), 2*(1/6)), 
    "Knochenregistrierung": (2*(1/6), 3*(1/6)),
    "Intra-OP Planung": (3*(1/6), 4*(1/6)),
    "Knochenvorbereitung": (4*(1/6), 5*(1/6)),
    "Abschluss des Falls": (5*(1/6), 1)
}


SURGICAL_PHASE_REGION = [0.89, 0.92, 0.83, 0.96]


PHASES_MAKO_LABEL = [
    "Sondenkontrolle",
    "RIO-Konfig.",
    "RIO-Registrierung",
    "CT laden",
    "Band-Ausbalancier.",
    "Patientendaten",
    "Implantationsplanung",
    "Zeitüberschreitung Patient",
    "Patienten-Referenzmarken",
    "Kontrollpunkte",
    "Knochenregistrierung",
    "Knochenvorbereitung",
    "Archivieren und Beenden",
    "Ausbalancieren des Gelenks"
]


FONT_DATA = {
    "font": cv2.FONT_HERSHEY_PLAIN,
    "font_scale": 1,
    "thickness": 1
}
