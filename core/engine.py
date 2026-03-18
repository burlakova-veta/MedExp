# core/engine.py
import numpy as np
from typing import Dict, Any, Optional
import yaml
import logging
import os
import sys

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ПРАВИЛЬНЫЕ ИМПОРТЫ - раздельные!
from core.interfaces.model_interface import BaseModel
from core.interfaces.visualizer_interface import BaseVisualizer  # Импортируем из правильного файла!


class DiagnosticEngine:
    """
    Основной движок системы. Загружает модули и управляет диагностикой.
    """

    def __init__(self):
        self.model: Optional[BaseModel] = None
        self.visualizer: Optional[BaseVisualizer] = None
        self.config: Dict = {}
        self.logger = logging.getLogger(__name__)

    def load_module(self, module_name: str, config_path: str):
        """
        Загружает модуль для конкретной диагностической задачи
        """
        self.logger.info(f"Loading module: {module_name}")

        # Динамическая загрузка модуля
        if module_name == "hip_module":
            try:
                from modules.hip_module.hip_model import HipModel
                from modules.hip_module.hip_visualizer import HipVisualizer

                self.model = HipModel()
                self.visualizer = HipVisualizer()
                self.logger.info("✓ Модуль hip_module загружен")
            except Exception as e:
                self.logger.error(f"Ошибка загрузки модуля: {e}")
                raise

        # Загрузка конфигурации
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            self.logger.info(f"✓ Конфигурация загружена из {config_path}")
        except Exception as e:
            self.logger.error(f"Ошибка загрузки конфигурации: {e}")
            self.config = {}

        # Загрузка весов модели
        try:
            weights_path = self.config.get('weights_path', f"modules/{module_name}/weights/model.pth")
            if os.path.exists(weights_path):
                self.model.load_model(weights_path)
                self.logger.info(f"✓ Веса загружены из {weights_path}")
            else:
                self.logger.warning(f"Файл весов не найден: {weights_path}")
        except Exception as e:
            self.logger.warning(f"Ошибка загрузки весов: {e}")

    def analyze(self, image: np.ndarray, mode: str = 'doctor') -> Dict[str, Any]:
        """
        Проводит полный анализ изображения
        """
        if self.model is None:
            raise ValueError("Module not loaded. Call load_module() first.")

        try:
            # Получаем предсказания от модели
            predictions = self.model.predict(image)

            # Рассчитываем метрики через калькулятор модуля
            if 'hip_module' in str(type(self.model)).lower():
                try:
                    from modules.hip_module.calculator import HipMetricsCalculator
                    calculator = HipMetricsCalculator()
                    metrics = calculator.calculate_all(predictions.get('keypoints', {}), self.config)
                    predictions['metrics'] = metrics
                except Exception as e:
                    self.logger.warning(f"Ошибка расчета метрик: {e}")

            # Формируем результат
            result = {
                'keypoints': predictions.get('keypoints', {}),
                'metrics': predictions.get('metrics', {}),
                'confidence': self.model.get_confidence(),
                'diagnosis': predictions.get('diagnosis', 'Не определено'),
                'class': predictions.get('class', 0)
            }

            return result

        except Exception as e:
            self.logger.error(f"Ошибка анализа: {e}")
            return {
                'class': 0,
                'confidence': 0.0,
                'diagnosis': f"Ошибка анализа: {e}",
                'keypoints': {},
                'metrics': {}
            }

    def visualize(self, image: np.ndarray, result: Dict[str, Any],
                  mode: str = 'doctor') -> np.ndarray:
        """
        Визуализирует результаты анализа
        """
        if self.visualizer is None:
            return image

        try:
            if mode == 'doctor':
                return self.visualizer.draw_doctor_view(image, result)
            else:
                return self.visualizer.draw_education_view(image, result)
        except Exception as e:
            self.logger.error(f"Ошибка визуализации: {e}")
            return image
