# core/utils/geometry_utils.py
import numpy as np
import math
from typing import Tuple, List, Dict, Optional


def calculate_angle(point1: Tuple[float, float],
                    point2: Tuple[float, float],
                    point3: Tuple[float, float]) -> float:
    """
    Расчет угла между тремя точками
    point2 - вершина угла

    Args:
        point1: Первая точка (x, y)
        point2: Вторая точка (x, y) - вершина
        point3: Третья точка (x, y)

    Returns:
        float: Угол в градусах
    """
    # Векторы от вершины
    v1 = np.array([point1[0] - point2[0], point1[1] - point2[1]])
    v2 = np.array([point3[0] - point2[0], point3[1] - point2[1]])

    # Нормализация
    norm_v1 = np.linalg.norm(v1)
    norm_v2 = np.linalg.norm(v2)

    if norm_v1 == 0 or norm_v2 == 0:
        return 0.0

    # Косинус угла
    cos_angle = np.dot(v1, v2) / (norm_v1 * norm_v2)
    cos_angle = np.clip(cos_angle, -1.0, 1.0)

    # Угол в радианах, затем в градусах
    angle = np.arccos(cos_angle)
    return math.degrees(angle)


def calculate_distance(point1: Tuple[float, float],
                       point2: Tuple[float, float]) -> float:
    """
    Расчет расстояния между двумя точками

    Args:
        point1: Первая точка (x, y)
        point2: Вторая точка (x, y)

    Returns:
        float: Расстояние в пикселях
    """
    return math.sqrt((point1[0] - point2[0]) ** 2 + (point1[1] - point2[1]) ** 2)


def find_horizontal_reference_line(keypoints: Dict[str, Tuple[float, float]]) -> Optional[float]:
    """
    Находит линию Хильгенрейнера (горизонтальная линия через нижние края подвздошных костей)

    Args:
        keypoints: Словарь с ключевыми точками

    Returns:
        Optional[float]: Y-координата линии или None
    """
    y_values = []

    if 'right_iliac' in keypoints:
        y_values.append(keypoints['right_iliac'][1])
    if 'left_iliac' in keypoints:
        y_values.append(keypoints['left_iliac'][1])

    if y_values:
        return sum(y_values) / len(y_values)
    return None


def determine_quadrant(point: Tuple[float, float],
                       center: Tuple[float, float]) -> str:
    """
    Определяет квадрант расположения точки относительно центра

    Args:
        point: Точка для определения квадранта (x, y)
        center: Центральная точка (x, y)

    Returns:
        str: Название квадранта
    """
    x, y = point
    cx, cy = center

    if x <= cx and y <= cy:
        return "верхне-внутренний"
    elif x > cx and y <= cy:
        return "верхне-наружный"
    elif x <= cx and y > cy:
        return "нижне-внутренний"
    else:
        return "нижне-наружный"