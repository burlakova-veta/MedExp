# core/utils/image_utils.py
import cv2
import numpy as np
from typing import Optional, Tuple


def load_image(path: str) -> Optional[np.ndarray]:
    """
    Загрузка изображения из файла

    Args:
        path: Путь к файлу

    Returns:
        Optional[np.ndarray]: Изображение или None
    """
    return cv2.imread(path)


def resize_image(image: np.ndarray, size: Tuple[int, int]) -> np.ndarray:
    """
    Изменение размера изображения

    Args:
        image: Исходное изображение
        size: Новый размер (width, height)

    Returns:
        np.ndarray: Измененное изображение
    """
    return cv2.resize(image, size)


def normalize_image(image: np.ndarray) -> np.ndarray:
    """
    Нормализация изображения в диапазон [0, 1]

    Args:
        image: Исходное изображение

    Returns:
        np.ndarray: Нормализованное изображение
    """
    if image.max() > 1:
        image = image.astype(np.float32) / 255.0
    return image


def enhance_contrast(image: np.ndarray) -> np.ndarray:
    """
    Улучшение контраста медицинского изображения

    Args:
        image: Исходное изображение

    Returns:
        np.ndarray: Изображение с улучшенным контрастом
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    # Применяем CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    if len(image.shape) == 3:
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)

    return enhanced