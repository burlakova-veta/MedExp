import numpy as np
from typing import Dict, Any, Tuple


class SimpleHipModel:
    """Упрощенная модель для тестирования без зависимостей от тяжелых библиотек"""

    def __init__(self):
        self.last_confidence = 0.95
        print("SimpleHipModel инициализирован")

    def load_model(self, model_path: str) -> None:
        print(f"SimpleHipModel.load_model({model_path})")

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """Простая предобработка"""
        return image

    def predict(self, image: np.ndarray) -> Dict[str, Any]:
        """Генерация тестовых ключевых точек"""
        h, w = image.shape[:2]

        # Генерируем правдоподобные точки для теста
        keypoints = {
            'right_iliac': (int(w * 0.3), int(h * 0.5)),
            'left_iliac': (int(w * 0.7), int(h * 0.5)),
            'right_roof': (int(w * 0.35), int(h * 0.4)),
            'left_roof': (int(w * 0.65), int(h * 0.4)),
            'right_head': (int(w * 0.4), int(h * 0.6)),
            'left_head': (int(w * 0.6), int(h * 0.6))
        }

        # Рассчитываем углы
        right_angle = np.random.uniform(20, 35)
        left_angle = np.random.uniform(20, 35)

        # Определяем класс (0 - норма, 1 - патология)
        is_pathological = right_angle > 30 or left_angle > 30

        self.last_confidence = 0.85 if is_pathological else 0.95

        return {
            'keypoints': keypoints,
            'confidence': self.last_confidence,
            'class': 1 if is_pathological else 0,
            'diagnosis': 'Тестовая диагностика',
            'metrics': {
                'right_acetabular': round(right_angle, 1),
                'left_acetabular': round(left_angle, 1),
                'head_positions': {
                    'right_head': {
                        'quadrant': 'нижне-внутренний',
                        'is_normal': True
                    },
                    'left_head': {
                        'quadrant': 'нижне-внутренний',
                        'is_normal': True
                    }
                }
            }
        }

    def get_confidence(self) -> float:
        return self.last_confidence