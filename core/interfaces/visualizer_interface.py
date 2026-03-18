# core/interfaces/visualizer_interface.py
from abc import ABC, abstractmethod
import numpy as np
from typing import Dict, Any, Tuple


class BaseVisualizer(ABC):
    """Абстрактный базовый класс для всех визуализаторов"""

    @abstractmethod
    def draw_doctor_view(self, image: np.ndarray, result: Dict[str, Any]) -> np.ndarray:
        """
        Отрисовка результатов в режиме врача (минималистично)

        Args:
            image: Исходное изображение
            result: Результаты анализа

        Returns:
            np.ndarray: Изображение с визуализацией
        """
        pass

    @abstractmethod
    def draw_education_view(self, image: np.ndarray, result: Dict[str, Any]) -> np.ndarray:
        """
        Отрисовка результатов в режиме обучения (подробно)

        Args:
            image: Исходное изображение
            result: Результаты анализа

        Returns:
            np.ndarray: Изображение с визуализацией
        """
        pass