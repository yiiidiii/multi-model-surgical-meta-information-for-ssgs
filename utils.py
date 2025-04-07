import glob

import cv2
import numpy as np
import matplotlib.pyplot as plt
import pytesseract
from typing import Tuple, Optional, List
import Levenshtein
from config import PHASES_MAKO_LABEL



def visualize_clahe_variations(image):
    """
    Create a visual comparison of different CLAHE parameters applied to an image.
    """
    # Create figure for comparison
    plt.figure(figsize=(15, 5))

    # Original image
    plt.subplot(141)
    plt.imshow(image, cmap='gray')
    plt.title('Original')
    plt.axis('off')


    alpha = 1.0  # Contrast control (1.0-3.0)
    beta = -50  # Brightness control (-50 to 50)
    # CLAHE with 4x4 grid (larger tiles)
    clahe_4x4 = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4))
    enhanced_4x4 = clahe_4x4.apply(image)
    # 2. Linear contrast stretching
    enhanced_4x4 = cv2.convertScaleAbs(enhanced_4x4, alpha=alpha, beta=beta)
    # 3. Apply threshold to make log_text more prominent
    _, enhanced_4x4 = cv2.threshold(enhanced_4x4, 127, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    plt.subplot(143)
    plt.imshow(enhanced_4x4, cmap='gray')
    plt.title('CLAHE 4x4 Grid')
    plt.axis('off')


    plt.tight_layout()
    plt.show()

    return enhanced_4x4  # Return the standard 8x8 enhancement


# For log_text extraction after enhancement:
def extract_text(enhanced_image):
    """
    Extract log_text from the enhanced image using pytesseract
    """
    # Add any additional preprocessing if needed
    _, binary = cv2.threshold(enhanced_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # OCR
    text = pytesseract.image_to_string(enhanced_image, lang='deu')
    return text.strip()


def find_closest_phrase(
        input_text: str,
        valid_phrases: List[str],
        threshold: float = 0.6
) -> Tuple[Optional[str], float]:
    """
    Find the most similar phrase from a list of valid phrases using Levenshtein distance.

    Args:
        input_text (str): The input log_text to match (e.g., from OCR)
        valid_phrases (List[str]): List of valid phrases to match against
        threshold (float): Minimum similarity score (0-1) required for a match
                         0 means completely different, 1 means exact match

    Returns:
        Tuple[Optional[str], float]: A tuple containing:
            - The closest matching phrase, or None if no match above threshold
            - The similarity score of the match (0-1)
    """
    if not input_text or not valid_phrases:
        return None, 0.0

    # Clean and normalize input log_text
    input_text = input_text.strip()

    best_match = None
    best_score = 0.0

    for phrase in valid_phrases:
        # Calculate Levenshtein distance
        distance = Levenshtein.distance(input_text.lower(), phrase.lower())

        # Convert distance to similarity score (0-1)
        max_len = max(len(input_text), len(phrase))
        score = 1 - (distance / max_len)

        if score > best_score:
            best_score = score
            best_match = phrase

    # Return None if best match is below threshold
    if best_score < threshold:
        return None, best_score

    return best_match, best_score



def get_all_files_recursively(base_path):
    all_files = glob.glob(base_path, recursive=True)
    return all_files




"""image = cv2.imread("test_image_grey.png")

contrast_image = visualize_clahe_variations(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))

print(extract_text(contrast_image))"""

match, score = find_closest_phrase("", PHASES_MAKO_LABEL)

print(match, score)
