import numpy as np
from typing import Dict, Tuple, Any
import logging

from core.utils.geometry_utils import (
    calculate_angle,
    calculate_distance,
    find_horizontal_reference_line,
    determine_quadrant
)


class HipMetricsCalculator:
    """
    Калькулятор метрик для тазобедренных суставов
    Рассчитывает все необходимые параметры по ключевым точкам
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def calculate_acetabular_angles(self,
                                    keypoints: Dict[str, Tuple[float, float]],
                                    reference_y: float) -> Dict[str, float]:
        """
        Расчет ацетабулярных углов (справа и слева)
        Угол между линией Хильгенрейнера и линией от нижнего края до крыши
        """
        angles = {}

        # Правый сустав
        if 'right_iliac' in keypoints and 'right_roof' in keypoints:
            point_a = keypoints['right_iliac']  # нижний край
            point_b = keypoints['right_roof']  # край крыши

            # Создаем точку на горизонтальной линии
            horizontal_point = (point_b[0], reference_y)

            angle = calculate_angle(point_a, point_b, horizontal_point)
            angles['right_acetabular'] = round(angle, 1)

        # Левый сустав
        if 'left_iliac' in keypoints and 'left_roof' in keypoints:
            point_a = keypoints['left_iliac']
            point_b = keypoints['left_roof']
            horizontal_point = (point_b[0], reference_y)

            angle = calculate_angle(point_a, point_b, horizontal_point)
            angles['left_acetabular'] = round(angle, 1)

        return angles

    def calculate_head_positions(self,
                                 keypoints: Dict[str, Tuple[float, float]],
                                 acetabulum_centers: Dict[str, Tuple[float, float]]) -> Dict[str, Any]:
        """
        Определение положения ядер окостенения в квадрантах
        """
        positions = {}

        for side in ['right', 'left']:
            head_key = f'{side}_head'
            if head_key in keypoints and f'{side}_iliac' in keypoints:
                head = keypoints[head_key]
                center = keypoints[f'{side}_iliac']

                quadrant = determine_quadrant(head, center)
                is_normal = (quadrant == "нижне-внутренний")

                positions[f'{side}_head'] = {
                    'quadrant': quadrant,
                    'is_normal': is_normal,
                    'coordinates': head,
                    'description': 'Расположено правильно' if is_normal else 'Смещено кнаружи и вверх'
                }

        return positions

    def check_shenton_line(self,
                           keypoints: Dict[str, Tuple[float, float]],
                           image_shape: Tuple[int, int]) -> Dict[str, bool]:
        """
        Проверка непрерывности линии Шентона
        Упрощенная реализация на основе расстояний между точками
        """
        results = {}

        for side in ['right', 'left']:
            # В реальном проекте здесь должен быть более сложный алгоритм
            # Сейчас используем эвристику на основе расстояния между головкой и лобковой костью
            if f'{side}_head' in keypoints and f'{side}_pubic' in keypoints:
                head = keypoints[f'{side}_head']
                pubic = keypoints.get(f'{side}_pubic', head)  # если нет pubic, используем head

                distance = calculate_distance(head, pubic)
                # Эмпирическое правило: если расстояние больше нормы, линия нарушена
                is_broken = distance > 50  # пикселей, зависит от масштаба

                results[f'{side}_shenton'] = not is_broken

        return results

    def calculate_all(self,
                      keypoints: Dict[str, Tuple[float, float]],
                      config: Dict) -> Dict[str, Any]:
        """
        Расчет всех метрик и формирование диагноза
        """
        # Находим опорную горизонтальную линию
        reference_y = find_horizontal_reference_line(keypoints)

        # Рассчитываем углы
        angles = self.calculate_acetabular_angles(keypoints, reference_y)

        # Определяем положения головок
        positions = self.calculate_head_positions(keypoints, keypoints)

        # Проверяем линию Шентона
        shenton = self.check_shenton_line(keypoints, (1000, 1000))  # размер изображения будет передан

        # Формируем метрики
        metrics = {
            **angles,
            'head_positions': positions,
            'shenton_line': shenton
        }

        # Определяем класс (0 - норма, 1 - патология) на основе правил
        is_pathological = False
        diagnosis_parts = []

        # Проверка ацетабулярных углов
        for side in ['right', 'left']:
            angle_key = f'{side}_acetabular'
            if angle_key in angles:
                if angles[angle_key] > config['normal_values']['acetabular_angle']['max']:
                    is_pathological = True
                    diagnosis_parts.append(f"{side.capitalize()} ацетабулярный угол повышен ({angles[angle_key]}°)")

        # Проверка положения головок
        for side in ['right', 'left']:
            pos_key = f'{side}_head'
            if pos_key in positions:
                if not positions[pos_key]['is_normal']:
                    is_pathological = True
                    diagnosis_parts.append(f"{side.capitalize()} головка {positions[pos_key]['description']}")

        # Проверка линии Шентона
        for side in ['right', 'left']:
            shenton_key = f'{side}_shenton'
            if shenton_key in shenton:
                if not shenton[shenton_key]:
                    is_pathological = True
                    diagnosis_parts.append(f"{side.capitalize()} линия Шентона нарушена")

        # Формируем заключение
        if is_pathological:
            diagnosis = "Признаки дисплазии. " + " ".join(diagnosis_parts)
            metrics['class'] = 1
        else:
            diagnosis = "На момент осмотра без видимой патологии"
            metrics['class'] = 0

        metrics['diagnosis'] = diagnosis

        return metrics