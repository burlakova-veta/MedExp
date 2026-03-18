#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Модуль режима обучения.
Подробная визуализация с объяснением всех этапов анализа.
"""

import cv2
import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QFrame, QScrollArea, QTextEdit, QGroupBox,
                             QCheckBox, QSlider, QPushButton)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QFont, QImage

from ui.components.image_widget import ImageWidget


class EducationMode(QWidget):
    """
    Режим обучения - подробная визуализация с объяснениями.

    Отображает:
    - Загруженное изображение с ключевыми точками и линиями
    - Пошаговое объяснение процесса диагностики
    - Детальные метрики с пояснениями
    - Возможность включать/отключать отображение различных элементов
    """

    # Сигналы
    image_loaded = pyqtSignal(object)
    visualization_changed = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_image = None
        self.current_result = None
        self.visualization_params = {
            'show_landmarks': True,
            'show_lines': True,
            'show_angles': True,
            'show_quadrants': True,
            'show_labels': True,
            'opacity': 0.8
        }
        self.init_ui()

    def init_ui(self):
        """Инициализация пользовательского интерфейса"""
        # Основной горизонтальный layout
        main_layout = QHBoxLayout()
        self.setLayout(main_layout)

        # Левая панель - изображение с визуализацией
        left_panel = self._create_visualization_panel()
        main_layout.addWidget(left_panel, 3)  # 3/4 ширины

        # Правая панель - объяснения
        right_panel = self._create_explanation_panel()
        main_layout.addWidget(right_panel, 1)  # 1/4 ширины

    def _create_visualization_panel(self) -> QWidget:
        """
        Создает панель с визуализацией.

        Returns:
            QWidget: Панель с визуализацией
        """
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Заголовок
        title = QLabel("РЕЖИМ ОБУЧЕНИЯ: Детальная визуализация")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 14, QFont.Bold))
        title.setStyleSheet("""
            color: #2c3e50;
            padding: 10px;
            background-color: #ecf0f1;
            border-radius: 5px;
        """)
        layout.addWidget(title)

        # Область для изображения
        self.image_widget = ImageWidget()
        self.image_widget.setMinimumSize(800, 600)
        self.image_widget.setStyleSheet("""
            QLabel {
                border: 2px solid #3498db;
                border-radius: 5px;
                background-color: #f5f5f5;
            }
        """)
        layout.addWidget(self.image_widget)

        # Панель управления визуализацией
        controls = self._create_visualization_controls()
        layout.addWidget(controls)

        return panel

    def _create_visualization_controls(self) -> QGroupBox:
        """
        Создает панель управления визуализацией.

        Returns:
            QGroupBox: Панель с контролами
        """
        group = QGroupBox("Настройки отображения")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        layout = QHBoxLayout()
        group.setLayout(layout)

        # Чекбоксы для управления отображением
        self.landmarks_cb = QCheckBox("Ключевые точки")
        self.landmarks_cb.setChecked(True)
        self.landmarks_cb.stateChanged.connect(self._update_visualization)
        layout.addWidget(self.landmarks_cb)

        self.lines_cb = QCheckBox("Линии")
        self.lines_cb.setChecked(True)
        self.lines_cb.stateChanged.connect(self._update_visualization)
        layout.addWidget(self.lines_cb)

        self.angles_cb = QCheckBox("Углы")
        self.angles_cb.setChecked(True)
        self.angles_cb.stateChanged.connect(self._update_visualization)
        layout.addWidget(self.angles_cb)

        self.quadrants_cb = QCheckBox("Квадранты")
        self.quadrants_cb.setChecked(True)
        self.quadrants_cb.stateChanged.connect(self._update_visualization)
        layout.addWidget(self.quadrants_cb)

        self.labels_cb = QCheckBox("Подписи")
        self.labels_cb.setChecked(True)
        self.labels_cb.stateChanged.connect(self._update_visualization)
        layout.addWidget(self.labels_cb)

        # Ползунок прозрачности
        layout.addWidget(QLabel("Прозрачность:"))
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(80)
        self.opacity_slider.valueChanged.connect(self._update_visualization)
        layout.addWidget(self.opacity_slider)

        return group

    def _create_explanation_panel(self) -> QWidget:
        """
        Создает панель с объяснениями.

        Returns:
            QWidget: Панель с объяснениями
        """
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Область для объяснений с прокруткой
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background-color: #f8f9fa;
            }
        """)

        scroll_content = QWidget()
        self.explanation_layout = QVBoxLayout(scroll_content)

        # Заголовок
        title = QLabel("📚 ОБЪЯСНЕНИЕ ДИАГНОЗА")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 12, QFont.Bold))
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        self.explanation_layout.addWidget(title)

        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        self.explanation_layout.addWidget(line)

        # Основной текст объяснения
        self.explanation_text = QTextEdit()
        self.explanation_text.setReadOnly(True)
        self.explanation_text.setStyleSheet("""
            QTextEdit {
                border: none;
                background-color: transparent;
                font-size: 11px;
                line-height: 1.6;
            }
        """)
        self.explanation_layout.addWidget(self.explanation_text)

        # Разделитель
        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setFrameShadow(QFrame.Sunken)
        self.explanation_layout.addWidget(line2)

        # Детальные метрики
        metrics_title = QLabel("📊 ДЕТАЛЬНЫЕ МЕТРИКИ")
        metrics_title.setFont(QFont("Arial", 11, QFont.Bold))
        metrics_title.setStyleSheet("color: #34495e; padding: 5px;")
        self.explanation_layout.addWidget(metrics_title)

        # Создаем виджеты для метрик
        self.metrics_widgets = {}
        metrics_list = [
            ("right_angle", "Правый ацетабулярный угол"),
            ("left_angle", "Левый ацетабулярный угол"),
            ("right_head", "Положение правой головки"),
            ("left_head", "Положение левой головки"),
            ("shenton", "Линия Шентона"),
            ("h_distance", "Высота (h)"),
            ("d_distance", "Дистанция (d)")
        ]

        for key, label in metrics_list:
            widget = QLabel(f"{label}: --")
            widget.setStyleSheet("padding: 2px; color: #7f8c8d;")
            self.metrics_widgets[key] = widget

        self.explanation_layout.addWidget(widget)

        # Добавляем растяжку
        self.explanation_layout.addStretch()

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

        # Кнопка сохранения объяснения
        save_btn = QPushButton("💾 Сохранить объяснение")
        save_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #27ae60;
                        color: white;
                        padding: 8px;
                        border-radius: 5px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #229954;
                    }
                """)
        save_btn.clicked.connect(self._save_explanation)
        layout.addWidget(save_btn)

        return panel

    def _update_visualization(self):
        """Обновляет визуализацию в соответствии с настройками"""
        if self.current_result is None or self.current_image is None:
            return

        # Обновляем параметры
        self.visualization_params['show_landmarks'] = self.landmarks_cb.isChecked()
        self.visualization_params['show_lines'] = self.lines_cb.isChecked()
        self.visualization_params['show_angles'] = self.angles_cb.isChecked()
        self.visualization_params['show_quadrants'] = self.quadrants_cb.isChecked()
        self.visualization_params['show_labels'] = self.labels_cb.isChecked()
        self.visualization_params['opacity'] = self.opacity_slider.value() / 100.0

        # Создаем визуализацию с новыми параметрами, передавая current_result
        visualized = self._create_custom_visualization(
            self.current_image,
            self.current_result
        )

        # Отображаем
        self._display_visualization(visualized)

        # Отправляем сигнал
        self.visualization_changed.emit(self.visualization_params)

    def _create_custom_visualization(self, image: np.ndarray, result: dict) -> np.ndarray:
        """
        Создает кастомную визуализацию на основе параметров и результатов анализа.

        Args:
            image: Исходное изображение
            result: Результаты анализа с ключевыми точками и метриками

        Returns:
            np.ndarray: Визуализированное изображение
        """
        if image is None:
            return None

        # Копируем изображение
        img = image.copy()
        h, w = img.shape[:2]

        # Создаем полупрозрачный слой для визуализации
        overlay = np.zeros_like(img)

        keypoints = result.get('keypoints', {})
        metrics = result.get('metrics', {})

        # Рисуем квадранты (полупрозрачные)
        if self.visualization_params['show_quadrants'] and 'right_iliac' in keypoints:
            cx, cy = keypoints['right_iliac']
            alpha = self.visualization_params['opacity']

            # Рисуем линии квадрантов
            cv2.line(overlay, (cx - 50, cy), (cx + 50, cy), (100, 100, 255), 1)
            cv2.line(overlay, (cx, cy - 50), (cx, cy + 50), (100, 100, 255), 1)

            # Добавляем подписи квадрантов
            if self.visualization_params['show_labels']:
                # Верхне-внутренний
                cv2.putText(overlay, "ВВ", (cx - 40, cy - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)
                # Верхне-наружный
                cv2.putText(overlay, "ВН", (cx + 10, cy - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)
                # Нижне-внутренний
                cv2.putText(overlay, "НВ", (cx - 40, cy + 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)
                # Нижне-наружный
                cv2.putText(overlay, "НН", (cx + 10, cy + 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 255), 1)

        # Рисуем ключевые точки
        if self.visualization_params['show_landmarks']:
            for name, (x, y) in keypoints.items():
                # Определяем цвет в зависимости от типа точки
                if 'iliac' in name:
                    color = (255, 0, 0)  # синий для подвздошных костей
                elif 'roof' in name:
                    color = (0, 255, 0)  # зеленый для крыши вертлужной впадины
                elif 'head' in name:
                    color = (0, 0, 255)  # красный для головки бедра
                else:
                    color = (255, 255, 0)  # желтый для остальных

                # Рисуем точку
                cv2.circle(overlay, (x, y), 5, color, -1)

                # Добавляем подпись
                if self.visualization_params['show_labels']:
                    # Сокращаем название для читаемости
                    short_name = name.replace('right_', 'R_').replace('left_', 'L_')
                    cv2.putText(overlay, short_name, (x + 10, y - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        # Рисуем линии и углы
        if self.visualization_params['show_lines']:
            # Линия Хильгенрейнера (горизонтальная линия через нижние края подвздошных костей)
            if 'right_iliac' in keypoints:
                y_line = keypoints['right_iliac'][1]
                cv2.line(overlay, (0, y_line), (w, y_line), (255, 255, 0), 2)

                if self.visualization_params['show_labels']:
                    cv2.putText(overlay, "Линия Хильгенрейнера", (10, y_line - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

            # Ацетабулярные линии и углы для правого сустава
            if 'right_iliac' in keypoints and 'right_roof' in keypoints:
                p1 = keypoints['right_iliac']
                p2 = keypoints['right_roof']

                # Рисуем линию от нижнего края до крыши
                cv2.line(overlay, p1, p2, (0, 255, 255), 2)

                # Рисуем угол
                if self.visualization_params['show_angles']:
                    angle = metrics.get('right_acetabular', 0)
                    mid = ((p1[0] + p2[0])//2, (p1[1] + p2[1])//2)
                    cv2.putText(overlay, f"{angle}°", mid,
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

            # Ацетабулярные линии и углы для левого сустава
            if 'left_iliac' in keypoints and 'left_roof' in keypoints:
                p1 = keypoints['left_iliac']
                p2 = keypoints['left_roof']

                # Рисуем линию от нижнего края до крыши
                cv2.line(overlay, p1, p2, (0, 255, 255), 2)

                # Рисуем угол
                if self.visualization_params['show_angles']:
                    angle = metrics.get('left_acetabular', 0)
                    mid = ((p1[0] + p2[0])//2, (p1[1] + p2[1])//2)
                    cv2.putText(overlay, f"{angle}°", mid,
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)

            # Линия Шентона (дуга от шейки бедра к лобковой кости)
            if self.visualization_params['show_angles'] and 'right_head' in keypoints:
                # Упрощенная визуализация линии Шентона
                head = keypoints['right_head']
                # Рисуем пунктирную дугу
                center = (head[0] - 30, head[1] + 20)
                axes = (50, 30)
                cv2.ellipse(overlay, center, axes, 0, 0, 180, (255, 0, 255), 1, cv2.LINE_AA)

                if self.visualization_params['show_labels']:
                    cv2.putText(overlay, "Линия Шентона", (head[0] - 80, head[1] + 40),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)

        # Добавляем информационную панель с метриками прямо на изображение
        if self.visualization_params['show_labels']:
            # Создаем полупрозрачную панель для текста в правом верхнем углу
            panel_x = w - 250
            panel_y = 10
            panel_w = 240
            panel_h = 120

            # Рисуем фон панели
            cv2.rectangle(overlay, (panel_x, panel_y),
                          (panel_x + panel_w, panel_y + panel_h),
                          (50, 50, 50), -1)

            # Добавляем текст с метриками
            y_offset = panel_y + 20
            cv2.putText(overlay, "МЕТРИКИ:", (panel_x + 10, y_offset),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

            if 'right_acetabular' in metrics:
                y_offset += 20
                cv2.putText(overlay, f"R AI: {metrics['right_acetabular']}°",
                            (panel_x + 10, y_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

            if 'left_acetabular' in metrics:
                y_offset += 20
                cv2.putText(overlay, f"L AI: {metrics['left_acetabular']}°",
                            (panel_x + 10, y_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

            if 'head_positions' in metrics:
                positions = metrics['head_positions']
                if 'right_head' in positions:
                    y_offset += 20
                    status = "✓" if positions['right_head']['is_normal'] else "⚠"
                    cv2.putText(overlay, f"R head: {status}",
                                (panel_x + 10, y_offset),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

            # Смешиваем overlay с оригинальным изображением
        alpha = self.visualization_params['opacity']
        result_img = cv2.addWeighted(img, 1, overlay, alpha, 0)

        return result_img

    def _display_visualization(self, image: np.ndarray):
        """
        Отображает визуализированное изображение.

        Args:
            image: Визуализированное изображение
        """
        if image is None:
            return

        # Конвертируем для Qt
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)

        # Масштабируем для отображения с сохранением пропорций
        scaled_pixmap = pixmap.scaled(
            self.image_widget.width(),
            self.image_widget.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.image_widget.set_image(scaled_pixmap)

    def display_image(self, pixmap: QPixmap):
        """
        Отображает изображение без визуализации.

        Args:
            pixmap: QPixmap с изображением
        """
        self.image_widget.set_image(pixmap)

        # Сохраняем изображение для последующей визуализации
        # Конвертируем QPixmap обратно в numpy array
        image = pixmap.toImage()
        if not image.isNull():
            width = image.width()
            height = image.height()

            ptr = image.bits()
            ptr.setsize(height * width * 4)
            arr = np.array(ptr).reshape(height, width, 4)

            # Конвертируем в BGR для OpenCV
            self.current_image = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)

    def display_result(self, pixmap: QPixmap, result: dict):
        """
        Отображает результаты анализа в режиме обучения.

        Args:
            pixmap: QPixmap с визуализацией
            result: Словарь с результатами анализа
        """
        # Сохраняем результат
        self.current_result = result

        # Конвертируем QPixmap в numpy array
        image = pixmap.toImage()
        if not image.isNull():
            width = image.width()
            height = image.height()

            ptr = image.bits()
            ptr.setsize(height * width * 4)
            arr = np.array(ptr).reshape(height, width, 4)

            # Конвертируем в BGR для OpenCV
            self.current_image = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)

        # Обновляем визуализацию
        self._update_visualization()

        # Обновляем объяснения
        self._update_explanations(result)

        # Обновляем метрики
        self._update_metrics(result)

    def _update_explanations(self, result: dict):
        """
        Обновляет текст объяснения.

        Args:
            result: Результаты анализа
        """
        is_pathological = result.get('class', 0) == 1
        diagnosis = result.get('diagnosis', 'Не определено')
        confidence = result.get('confidence', 0)

        # Формируем объяснение
        explanation = "<h3>Анализ рентгенограммы тазобедренных суставов</h3>"

        if is_pathological:
            explanation += "<p><font color='red'><b>⚠ Обнаружены признаки патологии</b></font></p>"
        else:
            explanation += "<p><font color='green'><b>✓ Патологии не обнаружено</b></font></p>"

        explanation += f"<p><b>Уверенность модели:</b> {confidence:.1%}</p>"

        explanation += "<h4>Детальный анализ:</h4>"

        # Добавляем анализ по метрикам
        metrics = result.get('metrics', {})

        if 'right_acetabular' in metrics:
            angle = metrics['right_acetabular']
            status = "в норме" if angle <= 25 else "повышен"
            color = "green" if angle <= 25 else "red"
            explanation += f"<p><b>Правый ацетабулярный угол:</b> {angle}° "
            explanation += f"(<font color='{color}'>{status}</font>)</p>"

        if 'left_acetabular' in metrics:
            angle = metrics['left_acetabular']
            status = "в норме" if angle <= 25 else "повышен"
            color = "green" if angle <= 25 else "red"
            explanation += f"<p><b>Левый ацетабулярный угол:</b> {angle}° "
            explanation += f"(<font color='{color}'>{status}</font>)</p>"

        if 'head_positions' in metrics:
            positions = metrics['head_positions']

            if 'right_head' in positions:
                pos = positions['right_head']
                color = "green" if pos['is_normal'] else "red"
                explanation += f"<p><b>Правая головка:</b> {pos['quadrant']} "
                explanation += f"(<font color='{color}'>{pos['description']}</font>)</p>"

            if 'left_head' in positions:
                pos = positions['left_head']
                color = "green" if pos['is_normal'] else "red"
                explanation += f"<p><b>Левая головка:</b> {pos['quadrant']} "
                explanation += f"(<font color='{color}'>{pos['description']}</font>)</p>"

        if 'shenton_line' in metrics:
            shenton = metrics['shenton_line']
            if isinstance(shenton, dict):
                for side, value in shenton.items():
                    status = "не нарушена" if value else "нарушена"
                    color = "green" if value else "red"
                    side_name = "Правая" if 'right' in side else "Левая"
                    explanation += f"<p><b>{side_name} линия Шентона:</b> "
                    explanation += f"<font color='{color}'>{status}</font></p>"

        explanation += f"<h4>Заключение:</h4>"
        explanation += f"<p>{diagnosis}</p>"

        # Добавляем клинические рекомендации
        explanation += "<h4>Клинические рекомендации:</h4>"
        if is_pathological:
            explanation += "<p>• Рекомендована консультация детского ортопеда</p>"
            explanation += "<p>• При необходимости - УЗИ тазобедренных суставов</p>"
            explanation += "<p>• Динамическое наблюдение через 3 месяца</p>"
        else:
            explanation += "<p>• Патологии не выявлено</p>"
            explanation += "<p>• Плановое наблюдение по возрасту</p>"

        self.explanation_text.setHtml(explanation)

    def _update_metrics(self, result: dict):
        """
        Обновляет детальные метрики.

        Args:
            result: Результаты анализа
        """
        metrics = result.get('metrics', {})

        # Обновляем виджеты метрик
        if 'right_acetabular' in metrics:
            self.metrics_widgets['right_angle'].setText(
                f"Правый ацетабулярный угол: {metrics['right_acetabular']}°"
            )

        if 'left_acetabular' in metrics:
            self.metrics_widgets['left_angle'].setText(
                f"Левый ацетабулярный угол: {metrics['left_acetabular']}°"
            )

        if 'head_positions' in metrics:
            positions = metrics['head_positions']

            if 'right_head' in positions:
                pos = positions['right_head']
                status = "норма" if pos['is_normal'] else f"смещено ({pos['quadrant']})"
                self.metrics_widgets['right_head'].setText(
                    f"Положение правой головки: {status}"
                )

            if 'left_head' in positions:
                pos = positions['left_head']
                status = "норма" if pos['is_normal'] else f"смещено ({pos['quadrant']})"
                self.metrics_widgets['left_head'].setText(
                    f"Положение левой головки: {status}"
                )

        if 'shenton_line' in metrics:
            shenton = metrics['shenton_line']
            if isinstance(shenton, dict):
                statuses = []
                for side, value in shenton.items():
                    side_name = "Прав." if 'right' in side else "Лев."
                    statuses.append(f"{side_name}: {'норма' if value else 'нарушена'}")
                self.metrics_widgets['shenton'].setText(
                    f"Линия Шентона: {', '.join(statuses)}"
                )

        # h и d расстояния если есть
        if 'h_distance' in metrics:
            self.metrics_widgets['h_distance'].setText(
                f"Высота (h): {metrics['h_distance']:.1f} мм"
            )

        if 'd_distance' in metrics:
            self.metrics_widgets['d_distance'].setText(
                f"Дистанция (d): {metrics['d_distance']:.1f} мм"
            )

    def _save_explanation(self):
        """Сохраняет объяснение в текстовый файл"""
        if not self.current_result:
            return

        from PyQt5.QtWidgets import QFileDialog

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить объяснение",
            "",
            "HTML files (*.html);;Text files (*.txt);;All files (*)"
        )

        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                if file_path.endswith('.html'):
                    f.write(self.explanation_text.toHtml())
                else:
                    # Простой текст
                    text = self.explanation_text.toPlainText()
                    f.write(text)

    def get_visualization_params(self) -> dict:
        """
        Возвращает текущие параметры визуализации.

        Returns:
            dict: Параметры визуализации
        """
        return self.visualization_params.copy()

    def clear(self):
        """Очищает все поля"""
        self.current_image = None
        self.current_result = None
        self.image_widget.clear()
        self.explanation_text.clear()

        # Сбрасываем метрики
        for key, widget in self.metrics_widgets.items():
            widget.setText(f"{widget.text().split(':')[0]}: --")
