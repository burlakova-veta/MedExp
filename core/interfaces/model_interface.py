# core/interfaces/model_interface.py
from abc import ABC, abstractmethod
import numpy as np
from typing import Dict, Any, Optional


class BaseModel(ABC):
    """Абстрактный базовый класс для всех моделей"""

    @abstractmethod
    def load_model(self, model_path: str) -> None:
        """
        Загрузка весов модели

        Args:
            model_path: Путь к файлу с весами
        """
        pass

    @abstractmethod
    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """
        Предобработка изображения перед инференсом

        Args:
            image: Исходное изображение

        Returns:
            np.ndarray: Предобработанное изображение
        """
        pass

    @abstractmethod
    def predict(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Основной метод предсказания

        Args:
            image: Предобработанное изображение

        Returns:
            Dict с ключами:
                - 'keypoints': словарь ключевых точек
                - 'confidence': уверенность модели
                - 'class': класс (0 - норма, 1 - патология)
                - 'diagnosis': текстовый диагноз
                - 'metrics': словарь метрик
        """
        pass

    @abstractmethod
    def get_confidence(self) -> float:
        """
        Возвращает уверенность модели в последнем предсказании

        Returns:
            float: Уверенность от 0 до 1
        """
        pass
