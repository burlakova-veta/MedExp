import sys
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from typing import Optional

# Добавляем путь к проекту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.engine import DiagnosticEngine
from ui.doctor_mode import DoctorMode
from ui.education_mode import EducationMode


class MainWindow(QMainWindow):
    """
    Главное окно приложения
    """

    def __init__(self):
        super().__init__()
        self.engine = DiagnosticEngine()
        self.current_image: Optional[np.ndarray] = None
        self.current_result = None
        self.current_mode = 'doctor'  # 'doctor' или 'education'

        # Диагностика путей
        print("=" * 60)
        print("ДИАГНОСТИКА ЗАПУСКА")
        print("=" * 60)
        print(f"Текущая директория: {os.getcwd()}")
        print(f"Путь к файлу: {__file__}")
        print(f"Путь к проекту: {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}")

        # Проверка структуры папок
        modules_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "modules")
        if os.path.exists(modules_path):
            print(f"✓ Папка modules существует: {modules_path}")
            print(f"  Содержимое: {os.listdir(modules_path)}")
        else:
            print(f"✗ Папка modules не найдена: {modules_path}")

        hip_module_path = os.path.join(modules_path, "hip_module") if os.path.exists(modules_path) else None
        if hip_module_path and os.path.exists(hip_module_path):
            print(f"✓ Папка hip_module существует")
            if os.path.exists(os.path.join(hip_module_path, "config.yaml")):
                print(f"  ✓ config.yaml найден")
            else:
                print(f"  ✗ config.yaml не найден")
        else:
            print(f"✗ Папка hip_module не найдена")

        print("=" * 60)

        self.init_ui()
        self.load_default_module()

    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle("Диагностика дисплазии тазобедренных суставов")
        self.setGeometry(100, 100, 1400, 900)

        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Основной layout
        main_layout = QVBoxLayout(central_widget)

        # Верхняя панель инструментов
        toolbar = self.create_toolbar()
        main_layout.addWidget(toolbar)

        # Контейнер для режимов
        self.mode_stack = QStackedWidget()
        main_layout.addWidget(self.mode_stack)

        # Создаем режимы
        self.doctor_mode = DoctorMode()
        self.education_mode = EducationMode()

        self.mode_stack.addWidget(self.doctor_mode)
        self.mode_stack.addWidget(self.education_mode)

        # Статус бар
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Готов к работе")

    def enhance_image_display(self, image):
        """Улучшение отображения изображения"""
        if image is None:
            return None

        # Если изображение слишком большое, уменьшаем
        h, w = image.shape[:2]
        max_size = 800
        if max(h, w) > max_size:
            scale = max_size / max(h, w)
            new_w = int(w * scale)
            new_h = int(h * scale)
            image = cv2.resize(image, (new_w, new_h))

        # Улучшение контраста для медицинских изображений
        if len(image.shape) == 3:
            # Конвертируем в grayscale для обработки
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # Применяем CLAHE (Contrast Limited Adaptive Histogram Equalization)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # Конвертируем обратно в BGR
            image = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)

        return image

    def create_toolbar(self):
        """Создание панели инструментов"""
        toolbar = QToolBar()
        toolbar.setIconSize(QSize(32, 32))

        # Загрузка изображения
        load_action = QAction("📁 Загрузить снимок", self)
        load_action.triggered.connect(self.load_image)
        toolbar.addAction(load_action)

        toolbar.addSeparator()

        # Переключение режимов
        self.doctor_btn = QAction("👨‍⚕️ Режим врача", self)
        self.doctor_btn.setCheckable(True)
        self.doctor_btn.setChecked(True)
        self.doctor_btn.triggered.connect(lambda: self.switch_mode('doctor'))

        self.education_btn = QAction("📚 Режим обучения", self)
        self.education_btn.setCheckable(True)
        self.education_btn.triggered.connect(lambda: self.switch_mode('education'))

        toolbar.addAction(self.doctor_btn)
        toolbar.addAction(self.education_btn)

        toolbar.addSeparator()

        # Анализ
        analyze_action = QAction("🔍 Выполнить анализ", self)
        analyze_action.triggered.connect(self.analyze_image)
        toolbar.addAction(analyze_action)

        toolbar.addSeparator()

        # Сохранение результатов
        save_action = QAction("💾 Сохранить результат", self)
        save_action.triggered.connect(self.save_results)
        toolbar.addAction(save_action)

        toolbar.addSeparator()

        # Кнопка очистки
        clear_action = QAction("🗑️ Очистить", self)
        clear_action.triggered.connect(self.clear_image)
        toolbar.addAction(clear_action)

        return toolbar

    def load_default_module(self):
        """Загрузка модуля по умолчанию с подробной диагностикой"""
        try:
            from PyQt5.QtWidgets import QMessageBox

            # Пробуем разные пути к конфигу
            possible_paths = [
                os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "modules", "hip_module", "config.yaml"),
                os.path.join(os.getcwd(), "modules", "hip_module", "config.yaml"),
                "modules/hip_module/config.yaml",
                "../modules/hip_module/config.yaml"
            ]

            config_path = None
            for path in possible_paths:
                print(f"Проверка пути: {path}")
                if os.path.exists(path):
                    config_path = path
                    print(f"✓ Найден конфиг: {config_path}")
                    break

            if config_path is None:
                error_msg = "Файл конфигурации не найден!\n"
                error_msg += "Проверенные пути:\n"
                for path in possible_paths:
                    error_msg += f"  - {path}\n"
                print(error_msg)
                self.status_bar.showMessage("Ошибка: конфиг не найден")
                return

            # Загружаем модуль
            print(f"Загрузка модуля из: {config_path}")
            self.engine.load_module("hip_module", config_path)

            # Проверяем, что модель загрузилась
            if self.engine.model is not None:
                self.status_bar.showMessage("Модуль успешно загружен")
                print("✓ Модуль успешно загружен")
            else:
                self.status_bar.showMessage("Модуль загружен, но модель не инициализирована")
                print("⚠ Модуль загружен, но модель не инициализирована")

        except Exception as e:
            error_msg = f"Ошибка загрузки модуля: {str(e)}"
            print(f"✗ {error_msg}")
            import traceback
            traceback.print_exc()
            self.status_bar.showMessage(error_msg)

            # Показываем пользователю предупреждение
            QMessageBox.warning(self, "Предупреждение",
                                f"Не удалось загрузить модуль анализа.\n"
                                f"Ошибка: {str(e)}\n\n"
                                "Программа будет работать в ограниченном режиме.\n"
                                "Проверьте наличие файла config.yaml в папке modules/hip_module/")

    def clear_image(self):
        """Очистка текущего изображения"""
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Очистить текущее изображение?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.current_image = None
            self.current_result = None

            # Очищаем виджеты
            self.doctor_mode.clear()
            self.education_mode.clear()

            self.status_bar.showMessage("Изображение очищено")

    def load_image(self):
        """Загрузка изображения (поддерживает DICOM, JPEG, файлы без расширения)"""
        # Создаем диалог выбора файла
        dialog = QFileDialog(self, "Выберите рентгеновский снимок")
        dialog.setFileMode(QFileDialog.ExistingFile)

        # Устанавливаем фильтры - обратите внимание на "*" в конце для файлов без расширения
        dialog.setNameFilters([
            "Все поддерживаемые форматы (*.dcm *.jpg *.jpeg *.png *.bmp *.DCM *.JPG *.JPEG *)",
            "DICOM файлы (*.dcm *.DCM *)",
            "JPEG файлы (*.jpg *.jpeg *.JPG *.JPEG)",
            "PNG файлы (*.png *.PNG)",
            "Все файлы (*.*)"
        ])

        # Важно: выбираем первый фильтр по умолчанию
        dialog.selectNameFilter("Все поддерживаемые форматы (*.dcm *.jpg *.jpeg *.png *.bmp *.DCM *.JPG *.JPEG *)")

        if dialog.exec_():
            file_path = dialog.selectedFiles()[0]

            # Для отладки - тестируем файл
            self.test_load_file(file_path)

            # Пытаемся загрузить
            try:
                # Определяем тип файла по содержимому, а не по расширению
                with open(file_path, 'rb') as f:
                    # Проверяем DICOM сигнатуру
                    f.seek(128)
                    magic = f.read(4)
                    is_dicom = (magic == b'DICM')

                    # Возвращаемся в начало
                    f.seek(0)
                    header = f.read(2)
                    is_jpeg = (header == b'\xff\xd8')

                if is_dicom:
                    print("Обнаружен DICOM файл по сигнатуре")
                    self.load_dicom_file(file_path)
                elif is_jpeg:
                    print("Обнаружен JPEG файл по сигнатуре")
                    self.load_image_file(file_path)
                else:
                    print("Тип не определен по сигнатуре, пробуем разные методы")
                    # Пробуем как DICOM
                    try:
                        self.load_dicom_file(file_path)
                    except:
                        try:
                            self.load_image_file(file_path)
                        except Exception as e:
                            raise Exception(f"Не удалось загрузить файл ни как DICOM, ни как изображение: {e}")

            except Exception as e:
                QMessageBox.critical(self, "Ошибка загрузки",
                                     f"Не удалось загрузить файл:\n{str(e)}\n\n"
                                     f"Файл: {os.path.basename(file_path)}\n"
                                     f"Размер: {os.path.getsize(file_path)} байт")

    def process_image_file(self, file_path):
        """Обработка загруженного файла (определяет тип и загружает)"""
        try:
            # Проверяем существование файла
            if not os.path.exists(file_path):
                QMessageBox.warning(self, "Ошибка", f"Файл не найден: {file_path}")
                return

            file_size = os.path.getsize(file_path)
            file_ext = os.path.splitext(file_path)[1].lower()
            file_name = os.path.basename(file_path)

            print(f"Загрузка файла: {file_name}")
            print(f"  Расширение: '{file_ext}'")
            print(f"  Размер: {file_size} байт")

            # Определяем тип файла
            if file_ext == '.dcm' or file_ext == '':
                # Пробуем как DICOM
                try:
                    self.load_dicom_file(file_path)
                except Exception as e:
                    print(f"Ошибка загрузки как DICOM: {e}")
                    # Если не DICOM, пробуем как обычное изображение
                    self.load_image_file(file_path)
            else:
                # Обычное изображение
                self.load_image_file(file_path)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка загрузки", f"Не удалось загрузить файл:\n{str(e)}")

    def display_current_image(self):
        """Отображение изображения в текущем режиме"""
        if self.current_image is None:
            return

        # Улучшаем отображение
        enhanced_image = self.enhance_image_display(self.current_image.copy())

        # Конвертируем OpenCV BGR в RGB для Qt
        rgb_image = cv2.cvtColor(enhanced_image, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)

        # Масштабируем для отображения с сохранением пропорций
        scaled_pixmap = pixmap.scaled(
            self.doctor_mode.image_widget.width(),
            self.doctor_mode.image_widget.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        # Отображаем в зависимости от режима
        if self.current_mode == 'doctor':
            self.doctor_mode.display_image(scaled_pixmap)
        else:
            self.education_mode.display_image(scaled_pixmap)

    def analyze_image(self):
        """Анализ загруженного изображения"""
        if self.current_image is None:
            QMessageBox.warning(self, "Предупреждение", "Сначала загрузите изображение")
            return

        # Проверяем, загружен ли модуль
        if self.engine is None:
            QMessageBox.critical(self, "Ошибка", "Движок диагностики не инициализирован")
            return

        # Проверяем, загружена ли модель
        if not hasattr(self.engine, 'model') or self.engine.model is None:
            # Пробуем загрузить модуль еще раз
            self.status_bar.showMessage("Повторная попытка загрузки модуля...")
            self.load_default_module()

            if self.engine.model is None:
                QMessageBox.warning(self, "Предупреждение",
                                    "Модуль анализа не загружен.\n"
                                    "Проверьте наличие файла config.yaml\n"
                                    "и установите все зависимости.")
                return

        self.status_bar.showMessage("Анализ...")
        QApplication.processEvents()

        try:
            # Анализ через движок
            print("Запуск анализа...")
            self.current_result = self.engine.analyze(self.current_image, self.current_mode)
            print(f"Результат получен: класс {self.current_result.get('class')}")

            # Визуализация
            print("Создание визуализации...")
            visualized = self.engine.visualize(self.current_image, self.current_result, self.current_mode)

            # Конвертируем для отображения в Qt
            rgb_image = cv2.cvtColor(visualized, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)

            # Масштабируем
            scaled_pixmap = pixmap.scaled(
                self.doctor_mode.image_widget.width() or 800,
                self.doctor_mode.image_widget.height() or 600,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )

            # Отображаем в зависимости от режима
            if self.current_mode == 'doctor':
                self.doctor_mode.display_result(scaled_pixmap, self.current_result)
            else:
                self.education_mode.display_result(scaled_pixmap, self.current_result)

            self.status_bar.showMessage("Анализ завершен")
            print("✓ Анализ завершен успешно")

        except Exception as e:
            error_msg = f"Ошибка анализа: {str(e)}"
            print(f"✗ {error_msg}")
            import traceback
            traceback.print_exc()
            self.status_bar.showMessage(error_msg)
            QMessageBox.critical(self, "Ошибка", f"Ошибка при анализе:\n{str(e)}")

    def switch_mode(self, mode: str):
        """Переключение между режимами"""
        self.current_mode = mode

        # Обновляем состояние кнопок
        self.doctor_btn.setChecked(mode == 'doctor')
        self.education_btn.setChecked(mode == 'education')

        # Переключаем стек
        if mode == 'doctor':
            self.mode_stack.setCurrentWidget(self.doctor_mode)
        else:
            self.mode_stack.setCurrentWidget(self.education_mode)

        # Обновляем отображение, если есть изображение
        if self.current_result is not None and self.current_image is not None:
            self.analyze_image()  # Перезапускаем анализ для нового режима
        elif self.current_image is not None:
            self.display_current_image()

    def save_results(self):
        """Сохранение результатов"""
        if self.current_result is None:
            QMessageBox.warning(self, "Предупреждение", "Нет результатов для сохранения")
            return

        # Выбираем директорию
        dir_path = QFileDialog.getExistingDirectory(self, "Выберите директорию для сохранения")
        if not dir_path:
            return

        try:
            # Сохраняем визуализацию
            if self.current_image is not None:
                visualized = self.engine.visualize(self.current_image, self.current_result, 'education')
                cv2.imwrite(os.path.join(dir_path, "result.png"), visualized)

            # Сохраняем метрики в текстовый файл
            with open(os.path.join(dir_path, "metrics.txt"), 'w', encoding='utf-8') as f:
                f.write("РЕЗУЛЬТАТЫ АНАЛИЗА\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"Диагноз: {self.current_result.get('diagnosis', 'Не определен')}\n")
                f.write(f"Класс: {'Патология' if self.current_result.get('class') == 1 else 'Норма'}\n")
                f.write(f"Уверенность: {self.current_result.get('confidence', 0):.1%}\n\n")

                if 'metrics' in self.current_result:
                    f.write("МЕТРИКИ:\n")
                    for key, value in self.current_result['metrics'].items():
                        if not isinstance(value, dict):
                            f.write(f"  {key}: {value}\n")

            self.status_bar.showMessage(f"Результаты сохранены в {dir_path}")
            QMessageBox.information(self, "Успех", "Результаты успешно сохранены")

        except Exception as e:
            self.status_bar.showMessage(f"Ошибка сохранения: {e}")
            QMessageBox.critical(self, "Ошибка", str(e))

    def load_dicom_file(self, file_path):
        """Загрузка DICOM файла"""
        import pydicom

        print(f"Чтение как DICOM: {file_path}")
        ds = pydicom.dcmread(file_path, force=True)

        if hasattr(ds, 'pixel_array'):
            self.current_image = ds.pixel_array

            # Нормализация для медицинских изображений
            if self.current_image.dtype != np.uint8:
                self.current_image = self.current_image.astype(np.float32)
                self.current_image = (self.current_image - self.current_image.min()) / (
                            self.current_image.max() - self.current_image.min() + 1e-8)
                self.current_image = (self.current_image * 255).astype(np.uint8)

            # Конвертируем в 3-канальное если нужно
            if len(self.current_image.shape) == 2:
                self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_GRAY2BGR)

            print(f"✓ DICOM загружен, размер: {self.current_image.shape}")
        else:
            raise Exception("Нет пиксельных данных в DICOM файле")

        # Отображаем
        self.display_current_image()
        self.status_bar.showMessage(f"Загружено: {os.path.basename(file_path)} (DICOM)")

    def load_image_file(self, file_path):
        """Загрузка обычного изображения (JPEG, PNG и т.д.)"""
        print(f"Чтение как изображение: {file_path}")

        # Пробуем загрузить через OpenCV
        self.current_image = cv2.imread(file_path)

        if self.current_image is None:
            # Если OpenCV не смог, пробуем через PIL
            try:
                from PIL import Image
                pil_image = Image.open(file_path)
                self.current_image = np.array(pil_image)

                # Конвертируем RGB в BGR для OpenCV
                if len(self.current_image.shape) == 3 and self.current_image.shape[2] == 3:
                    self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_RGB2BGR)
                elif len(self.current_image.shape) == 2:
                    self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_GRAY2BGR)

                print(f"✓ Изображение загружено через PIL")
            except Exception as pil_error:
                print(f"PIL тоже не смог: {pil_error}")
                raise Exception(f"Не удалось загрузить изображение: {file_path}")
        else:
            print(f"✓ Изображение загружено через OpenCV")

        # Конвертируем в 3-канальное если нужно
        if len(self.current_image.shape) == 2:
            self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_GRAY2BGR)
        elif len(self.current_image.shape) == 3 and self.current_image.shape[2] == 4:
            # RGBA -> BGR
            self.current_image = cv2.cvtColor(self.current_image, cv2.COLOR_RGBA2BGR)

        print(f"  Размер: {self.current_image.shape}")

        # Отображаем
        self.display_current_image()
        self.status_bar.showMessage(f"Загружено: {os.path.basename(file_path)}")

    def test_load_file(self, file_path):
        """Тестирование загрузки файла (для отладки)"""
        print("\n" + "=" * 50)
        print(f"ТЕСТ ЗАГРУЗКИ: {file_path}")
        print("=" * 50)

        # Проверка существования
        if not os.path.exists(file_path):
            print("❌ Файл не существует")
            return

        # Информация о файле
        file_size = os.path.getsize(file_path)
        file_ext = os.path.splitext(file_path)[1]
        print(f"Размер: {file_size} байт")
        print(f"Расширение: '{file_ext}'")

        # Чтение первых байт для определения типа
        try:
            with open(file_path, 'rb') as f:
                header = f.read(20)
                print(f"Заголовок (hex): {' '.join([f'{b:02x}' for b in header])}")

                # Проверка на DICOM
                f.seek(128)
                magic = f.read(4)
                if magic == b'DICM':
                    print("✅ Обнаружена DICOM сигнатура")
                else:
                    print("❌ Не DICOM сигнатура")

                # Проверка на JPEG
                if header.startswith(b'\xff\xd8'):
                    print("✅ Похоже на JPEG (начинается с FF D8)")

                # Проверка на PNG
                if header.startswith(b'\x89PNG'):
                    print("✅ Похоже на PNG")

        except Exception as e:
            print(f"Ошибка чтения заголовка: {e}")

        print("=" * 50)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
