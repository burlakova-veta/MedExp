#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Модуль режима врача.
Минималистичный интерфейс для быстрой диагностики.
"""

import cv2
import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QFrame, QGridLayout, QScrollArea, QPushButton)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QFont, QColor, QPalette

from ui.components.image_widget import ImageWidget
from ui.components.metrics_panel import MetricsPanel


class DoctorMode(QWidget):
    """
    Режим врача - минималистичный интерфейс для быстрой диагностики.

    Отображает:
    - Загруженное изображение
    - Ключевые метрики (ацетабулярный угол, положение головки)
    - Вердикт (норма/патология)
    - Уверенность модели
    """

    # Сигналы
    image_loaded = pyqtSignal(object)  # Сигнал о загрузке изображения
    analysis_requested = pyqtSignal()  # Сигнал запроса анализа

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_image = None
        self.current_result = None
        self.init_ui()

    def init_ui(self):
        """Инициализация пользовательского интерфейса"""
        # Основной layout
        main_layout = QHBoxLayout()
        self.setLayout(main_layout)

        # Левая панель - изображение
        left_panel = self._create_image_panel()
        main_layout.addWidget(left_panel, 2)  # 2/3 ширины

        # Правая панель - метрики и результаты
        right_panel = self._create_results_panel()
        main_layout.addWidget(right_panel, 1)  # 1/3 ширины

        # Устанавливаем стили
        self._setup_styles()

    def _create_image_panel(self) -> QWidget:
        """
        Создает панель с изображением.

        Returns:
            QWidget: Панель с изображением
        """
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Заголовок
        title = QLabel("Рентгеновский снимок")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(title)

        # Область для изображения
        self.image_widget = ImageWidget()
        self.image_widget.setMinimumSize(600, 500)
        self.image_widget.setStyleSheet("""
            QLabel {
                border: 2px solid #ccc;
                border-radius: 5px;
                background-color: #f5f5f5;
            }
        """)
        layout.addWidget(self.image_widget)

        # Информация об изображении
        self.image_info = QLabel("Изображение не загружено")
        self.image_info.setAlignment(Qt.AlignCenter)
        self.image_info.setStyleSheet("color: #666; font-style: italic;")
        layout.addWidget(self.image_info)

        return panel

    def _create_results_panel(self) -> QWidget:
        """
        Создает панель с результатами анализа.

        Returns:
            QWidget: Панель с результатами
        """
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Заголовок
        title = QLabel("РЕЗУЛЬТАТЫ АНАЛИЗА")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 14, QFont.Bold))
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        layout.addWidget(title)

        # Разделитель
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)

        # Вердикт (норма/патология)
        self.verdict_label = QLabel("Ожидание анализа...")
        self.verdict_label.setAlignment(Qt.AlignCenter)
        self.verdict_label.setFont(QFont("Arial", 16, QFont.Bold))
        self.verdict_label.setStyleSheet("""
            QLabel {
                padding: 20px;
                border-radius: 5px;
                background-color: #ecf0f1;
                margin: 10px;
            }
        """)
        layout.addWidget(self.verdict_label)
        # Панель с метриками
        metrics_title = QLabel("Ключевые метрики")
        metrics_title.setFont(QFont("Arial", 12, QFont.Bold))
        metrics_title.setStyleSheet("color: #34495e; margin-top: 10px;")
        layout.addWidget(metrics_title)

        # Создаем сетку для метрик
        self.metrics_grid = QGridLayout()

        # Ацетабулярный угол справа
        self.right_angle_label = self._create_metric_widget(
            "Правый ацетабулярный угол:", "---°"
        )
        self.metrics_grid.addWidget(self.right_angle_label[0], 0, 0)
        self.metrics_grid.addWidget(self.right_angle_label[1], 0, 1)

        # Ацетабулярный угол слева
        self.left_angle_label = self._create_metric_widget(
            "Левый ацетабулярный угол:", "---°"
        )
        self.metrics_grid.addWidget(self.left_angle_label[0], 1, 0)
        self.metrics_grid.addWidget(self.left_angle_label[1], 1, 1)

        # Положение головки справа
        self.right_head_label = self._create_metric_widget(
            "Положение головки (правая):", "---"
        )
        self.metrics_grid.addWidget(self.right_head_label[0], 2, 0)
        self.metrics_grid.addWidget(self.right_head_label[1], 2, 1)

        # Положение головки слева
        self.left_head_label = self._create_metric_widget(
            "Положение головки (левая):", "---"
        )
        self.metrics_grid.addWidget(self.left_head_label[0], 3, 0)
        self.metrics_grid.addWidget(self.left_head_label[1], 3, 1)

        # Линия Шентона
        self.shenton_label = self._create_metric_widget(
            "Линия Шентона:", "---"
        )
        self.metrics_grid.addWidget(self.shenton_label[0], 4, 0)
        self.metrics_grid.addWidget(self.shenton_label[1], 4, 1)

        layout.addLayout(self.metrics_grid)

        # Разделитель
        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line2)

        # Уверенность модели
        confidence_title = QLabel("Уверенность модели")
        confidence_title.setFont(QFont("Arial", 12, QFont.Bold))
        confidence_title.setStyleSheet("color: #34495e; margin-top: 10px;")
        layout.addWidget(confidence_title)

        self.confidence_bar = QLabel()
        self.confidence_bar.setMinimumHeight(30)
        self.confidence_bar.setStyleSheet("""
                    QLabel {
                        background-color: #ecf0f1;
                        border-radius: 5px;
                        padding: 5px;
                    }
                """)
        layout.addWidget(self.confidence_bar)

        self.confidence_value = QLabel("0%")
        self.confidence_value.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.confidence_value)

        # Добавляем растяжку
        layout.addStretch()

        # Кнопка для экспорта
        export_btn = QPushButton("📄 Экспортировать результат")
        export_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #3498db;
                        color: white;
                        padding: 10px;
                        border-radius: 5px;
                        font-size: 12px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #2980b9;
                    }
                """)
        export_btn.clicked.connect(self._export_results)
        layout.addWidget(export_btn)

        return panel

    def _create_metric_widget(self, label_text: str, value_text: str) -> tuple:
        """
        Создает виджет для отображения метрики.

        Args:
            label_text: Текст названия метрики
            value_text: Текст значения

        Returns:
            tuple: (QLabel для названия, QLabel для значения)
        """
        label = QLabel(label_text)
        label.setFont(QFont("Arial", 10))
        label.setStyleSheet("color: #7f8c8d;")

        value = QLabel(value_text)
        value.setFont(QFont("Arial", 10, QFont.Bold))
        value.setAlignment(Qt.AlignRight)

        return label, value

    def _setup_styles(self):
        """Устанавливает стили для виджетов"""
        self.setStyleSheet("""
            QWidget {
                background-color: white;
            }
            QLabel {
                color: #2c3e50;
            }
        """)

    def display_image(self, pixmap: QPixmap):
        """
        Отображает изображение.

        Args:
            pixmap: QPixmap с изображением
        """
        self.image_widget.set_image(pixmap)
        self.image_info.setText(f"Размер: {pixmap.width()}x{pixmap.height()} пикселей")
        self.image_loaded.emit(pixmap)

    def display_result(self, pixmap: QPixmap, result: dict):
        """
        Отображает результаты анализа.

        Args:
            pixmap: QPixmap с визуализацией
            result: Словарь с результатами анализа
        """
        # Отображаем визуализацию
        self.image_widget.set_image(pixmap)

        # Сохраняем результат
        self.current_result = result

        # Обновляем вердикт
        is_pathological = result.get('class', 0) == 1
        confidence = result.get('confidence', 0)

        if is_pathological:
            self.verdict_label.setText("⚠ ПАТОЛОГИЯ")
            self.verdict_label.setStyleSheet("""
                QLabel {
                    padding: 20px;
                    border-radius: 5px;
                    background-color: #e74c3c;
                    color: white;
                    font-weight: bold;
                    margin: 10px;
                }
            """)
        else:
            self.verdict_label.setText("✓ НОРМА")
            self.verdict_label.setStyleSheet("""
                QLabel {
                    padding: 20px;
                    border-radius: 5px;
                    background-color: #27ae60;
                    color: white;
                    font-weight: bold;
                    margin: 10px;
                }
            """)

        # Обновляем метрики
        metrics = result.get('metrics', {})

        # Ацетабулярные углы
        if 'right_acetabular' in metrics:
            angle = metrics['right_acetabular']
            color = self._get_angle_color(angle)
            self.right_angle_label[1].setText(f"{angle}°")
            self.right_angle_label[1].setStyleSheet(f"color: {color}; font-weight: bold;")

        if 'left_acetabular' in metrics:
            angle = metrics['left_acetabular']
            color = self._get_angle_color(angle)
            self.left_angle_label[1].setText(f"{angle}°")
            self.left_angle_label[1].setStyleSheet(f"color: {color}; font-weight: bold;")

        # Положение головок
        if 'head_positions' in metrics:
            positions = metrics['head_positions']

            if 'right_head' in positions:
                pos = positions['right_head']
                color = "#27ae60" if pos['is_normal'] else "#e74c3c"
                self.right_head_label[1].setText(pos['quadrant'])
                self.right_head_label[1].setStyleSheet(f"color: {color}; font-weight: bold;")

            if 'left_head' in positions:
                pos = positions['left_head']
                color = "#27ae60" if pos['is_normal'] else "#e74c3c"
                self.left_head_label[1].setText(pos['quadrant'])
                self.left_head_label[1].setStyleSheet(f"color: {color}; font-weight: bold;")

        # Линия Шентона
        if 'shenton_line' in metrics:
            shenton = metrics['shenton_line']
            if shenton:
                self.shenton_label[1].setText("Не нарушена")
                self.shenton_label[1].setStyleSheet("color: #27ae60; font-weight: bold;")
            else:
                self.shenton_label[1].setText("Нарушена")
                self.shenton_label[1].setStyleSheet("color: #e74c3c; font-weight: bold;")

        # Обновляем уверенность
        self._update_confidence_bar(confidence)

    def _get_angle_color(self, angle: float) -> str:
        """
        Определяет цвет для угла в зависимости от значения.

        Args:
            angle: Значение угла

        Returns:
            str: Цвет в формате HEX
        """
        if angle <= 25:
            return "#27ae60"  # зеленый - норма
        elif angle <= 30:
            return "#f39c12"  # желтый - пограничное состояние
        else:
            return "#e74c3c"  # красный - патология

    def _update_confidence_bar(self, confidence: float):
        """
        Обновляет индикатор уверенности.

        Args:
            confidence: Значение уверенности (0-1)
        """
        percent = int(confidence * 100)
        self.confidence_value.setText(f"{percent}%")

        # Определяем цвет в зависимости от уверенности
        if confidence >= 0.8:
            color = "#27ae60"
        elif confidence >= 0.6:
            color = "#f39c12"
        else:
            color = "#e74c3c"

        # Создаем градиентный индикатор
        self.confidence_bar.setStyleSheet(f"""
            QLabel {{
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {color},
                    stop:{confidence} {color},
                    stop:{confidence} #ecf0f1,
                    stop:1 #ecf0f1);
                border-radius: 5px;
                padding: 5px;
            }}
        """)

    def _export_results(self):
        """Экспортирует результаты в текстовый файл"""
        if not self.current_result:
            return

        from PyQt5.QtWidgets import QFileDialog

        # Выбираем место сохранения
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить результаты",
            "",
            "Text files (*.txt);;All files (*)"
        )

        if file_path:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("РЕЗУЛЬТАТЫ ДИАГНОСТИКИ\n")
                f.write("=" * 50 + "\n\n")

                f.write(f"Вердикт: {'Патология' if self.current_result.get('class') == 1 else 'Норма'}\n")
                f.write(f"Уверенность: {self.current_result.get('confidence', 0):.1%}\n\n")

                f.write("МЕТРИКИ:\n")
                metrics = self.current_result.get('metrics', {})
                for key, value in metrics.items():
                    if not isinstance(value, dict):
                        f.write(f"  {key}: {value}\n")

                f.write(f"\nДиагноз: {self.current_result.get('diagnosis', 'Не определен')}\n")

    def clear(self):
        """Очищает все поля"""
        self.current_image = None
        self.current_result = None
        self.image_widget.clear()
        self.image_info.setText("Изображение не загружено")
        self.verdict_label.setText("Ожидание анализа...")
        self.verdict_label.setStyleSheet("""
            QLabel {
                padding: 20px;
                border-radius: 5px;
                background-color: #ecf0f1;
                margin: 10px;
            }
        """)

        # Сбрасываем метрики
        self.right_angle_label[1].setText("---°")
        self.left_angle_label[1].setText("---°")
        self.right_head_label[1].setText("---")
        self.left_head_label[1].setText("---")
        self.shenton_label[1].setText("---")

        # Сбрасываем уверенность
        self.confidence_bar.setStyleSheet("""
            QLabel {
                background-color: #ecf0f1;
                border-radius: 5px;
                padding: 5px;
            }
        """)
        self.confidence_value.setText("0%")