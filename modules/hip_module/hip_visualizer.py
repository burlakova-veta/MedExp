# modules/hip_module/hip_visualizer.py
import numpy as np
import cv2
from typing import Dict, Any, Tuple
import logging

from core.interfaces.visualizer_interface import BaseVisualizer


class HipVisualizer(BaseVisualizer):
    """
    Визуализатор для режимов врача и обучения
    Полная реализация всех абстрактных методов
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.colors = {
            'normal': (0, 255, 0),  # зеленый
            'warning': (0, 255, 255),  # желтый
            'pathological': (0, 0, 255),  # красный
            'landmark': (255, 0, 0),  # синий
            'line': (0, 255, 0),  # зеленый
            'text': (255, 255, 255)  # белый
        }
        print("✓ HipVisualizer инициализирован")

    def draw_doctor_view(self, image: np.ndarray, result: Dict[str, Any]) -> np.ndarray:
        """
        Режим врача - минималистичный, только важные метрики
        """
        img_copy = image.copy()
        h, w = img_copy.shape[:2]

        # Получаем данные из результата
        keypoints = result.get('keypoints', {})
        metrics = result.get('metrics', {})
        diagnosis_class = result.get('class', 0)
        confidence = result.get('confidence', 0)

        # Рисуем основные ключевые точки (маленькие, без подписей)
        for name, (x, y) in keypoints.items():
            if 'head' in name or 'iliac' in name:  # только основные точки
                cv2.circle(img_copy, (x, y), 4, self.colors['landmark'], -1)

        # Добавляем текстовую информацию в правом верхнем углу
        self._add_info_panel(img_copy, result, mode='doctor')

        # Добавляем вердикт в левом верхнем углу
        verdict = "НОРМА" if diagnosis_class == 0 else "ПАТОЛОГИЯ"
        color = self.colors['normal'] if diagnosis_class == 0 else self.colors['pathological']
        cv2.putText(img_copy, verdict, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)

        # Добавляем уверенность
        cv2.putText(img_copy, f"Уверенность: {confidence:.1%}", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        return img_copy

    def draw_education_view(self, image: np.ndarray, result: Dict[str, Any]) -> np.ndarray:
        """
        Режим обучения - подробная визуализация
        """
        img_copy = image.copy()
        h, w = img_copy.shape[:2]

        # Получаем данные
        keypoints = result.get('keypoints', {})
        metrics = result.get('metrics', {})

        # Рисуем квадранты
        self._draw_quadrants(img_copy, keypoints)

        # Рисуем ключевые точки с подписями
        self._draw_landmarks_with_labels(img_copy, keypoints)

        # Рисуем линии и углы
        self._draw_lines_and_angles(img_copy, keypoints, metrics)

        # Добавляем информационную панель
        self._add_info_panel(img_copy, result, mode='education')

        return img_copy

    def _draw_quadrants(self, image: np.ndarray, keypoints: Dict[str, Tuple[int, int]]):
        """Рисует квадранты для обучения"""
        if 'right_iliac' in keypoints:
            cx, cy = keypoints['right_iliac']
            # Горизонтальная линия
            cv2.line(image, (cx - 50, cy), (cx + 50, cy), (100, 100, 255), 1)
            # Вертикальная линия
            cv2.line(image, (cx, cy - 50), (cx, cy + 50), (100, 100, 255), 1)

            # Подписи квадрантов
            cv2.putText(image, "ВВ", (cx - 40, cy - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)
            cv2.putText(image, "ВН", (cx + 10, cy - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)
            cv2.putText(image, "НВ", (cx - 40, cy + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)
            cv2.putText(image, "НН", (cx + 10, cy + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)

    def _draw_landmarks_with_labels(self, image: np.ndarray, keypoints: Dict[str, Tuple[int, int]]):
        """Рисует ключевые точки с подписями"""
        for name, (x, y) in keypoints.items():
            # Определяем цвет
            if 'iliac' in name:
                color = (255, 0, 0)  # синий
                label = "Подвзд."
            elif 'roof' in name:
                color = (0, 255, 0)  # зеленый
                label = "Крыша"
            elif 'head' in name:
                color = (0, 0, 255)  # красный
                label = "Головка"
            else:
                color = (255, 255, 0)  # желтый
                label = name[:4]

            # Рисуем точку
            cv2.circle(image, (x, y), 5, color, -1)

            # Добавляем подпись
            cv2.putText(image, label, (x + 10, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

    def _draw_lines_and_angles(self, image: np.ndarray,
                               keypoints: Dict[str, Tuple[int, int]],
                               metrics: Dict[str, Any]):
        """Рисует линии и углы"""
        h, w = image.shape[:2]

        # Линия Хильгенрейнера
        if 'right_iliac' in keypoints:
            y_line = keypoints['right_iliac'][1]
            cv2.line(image, (0, y_line), (w, y_line), (255, 255, 0), 2)
            cv2.putText(image, "Линия Хильгенрейнера", (10, y_line - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

        # Правый ацетабулярный угол
        if 'right_iliac' in keypoints and 'right_roof' in keypoints:
            p1 = keypoints['right_iliac']
            p2 = keypoints['right_roof']
            cv2.line(image, p1, p2, (0, 255, 255), 2)

            angle = metrics.get('right_acetabular', 0)
            mid = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
            cv2.putText(image, f"{angle}°", mid,
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

        # Левый ацетабулярный угол
        if 'left_iliac' in keypoints and 'left_roof' in keypoints:
            p1 = keypoints['left_iliac']
            p2 = keypoints['left_roof']
            cv2.line(image, p1, p2, (0, 255, 255), 2)

            angle = metrics.get('left_acetabular', 0)
            mid = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
            cv2.putText(image, f"{angle}°", mid,
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

    def _add_info_panel(self, image: np.ndarray, result: Dict[str, Any], mode: str):
        """Добавляет информационную панель"""
        h, w = image.shape[:2]

        # Создаем полупрозрачную панель справа
        panel_width = 280
        panel_x = w - panel_width

        # Рисуем фон панели
        overlay = image.copy()
        cv2.rectangle(overlay, (panel_x, 0), (w, h), (30, 30, 30), -1)
        image = cv2.addWeighted(overlay, 0.7, image, 0.3, 0)

        y_offset = 40
        x_offset = panel_x + 15

        # Заголовок
        cv2.putText(image, "РЕЗУЛЬТАТЫ", (x_offset, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        y_offset += 40

        # Класс
        diagnosis_class = result.get('class', 0)
        class_text = "НОРМА" if diagnosis_class == 0 else "ПАТОЛОГИЯ"
        class_color = self.colors['normal'] if diagnosis_class == 0 else self.colors['pathological']
        cv2.putText(image, class_text, (x_offset, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, class_color, 2)
        y_offset += 30

        # Уверенность
        confidence = result.get('confidence', 0)
        cv2.putText(image, f"Уверенность: {confidence:.1%}", (x_offset, y_offset),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        y_offset += 30

        # Метрики
        metrics = result.get('metrics', {})

        if 'right_acetabular' in metrics:
            cv2.putText(image, f"Правый AI: {metrics['right_acetabular']}°",
                       (x_offset, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 255), 1)
            y_offset += 25

        if 'left_acetabular' in metrics:
            cv2.putText(image, f"Левый AI: {metrics['left_acetabular']}°",
                       (x_offset, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 255), 1)
            y_offset += 25

        # В режиме обучения добавляем диагноз
        if mode == 'education' and 'diagnosis' in result:
            y_offset += 10
            diagnosis = result['diagnosis']
            # Разбиваем длинный текст
            words = diagnosis.split()
            line = ""
            for word in words:
                if len(line + " " + word) < 30:
                    line += " " + word if line else word
                else:
                    cv2.putText(image, line, (x_offset, y_offset),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
                    y_offset += 20
                    line = word
            if line:
                cv2.putText(image, line, (x_offset, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)