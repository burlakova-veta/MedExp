#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Модуль для генерации сабмишенов для хакатона
Поддерживает сложную структуру тестовой выборки с вложенными папками
и различными форматами файлов (DICOM, JPEG)
"""

import os
import cv2
import pandas as pd
import numpy as np
from tqdm import tqdm
import yaml
import logging
from pathlib import Path
import pydicom
from typing import List, Dict, Tuple, Optional, Any
import shutil
from collections import defaultdict
import json
from datetime import datetime
import warnings

warnings.filterwarnings('ignore', category=UserWarning)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('submission_generation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Добавляем путь к проекту
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from core.engine import DiagnosticEngine
except ImportError as e:
    logger.error(f"Не удалось импортировать DiagnosticEngine: {e}")
    logger.error("Убедитесь, что структура проекта правильная и все зависимости установлены")
    sys.exit(1)


class SubmissionGenerator:
    """
    Генератор сабмишенов для тестовой выборки хакатона.

    Поддерживает сложную структуру директорий:
    - Вложенные папки с ID (1OGQ64/26022616/00000001)
    - Прямые DICOM файлы (71dphp.dcm)
    - Файлы без расширения (определяет DICOM по сигнатуре)
    - Различные форматы (DICOM, JPEG, PNG)

    Атрибуты:
        test_dir (Path): Путь к тестовой директории
        output_dir (Path): Путь для сохранения результатов
        engine (DiagnosticEngine): Движок диагностики
        stats (dict): Статистика обработки
    """

    # Поддерживаемые форматы файлов
    SUPPORTED_FORMATS = {
        'dicom': ['.dcm'],
        'image': ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
    }

    # DICOM сигнатура (для файлов без расширения)
    DICOM_SIGNATURE = b'DICM'
    DICOM_OFFSET = 128

    def __init__(self, test_dir: str, output_dir: str, config_path: str = None):
        """
        Инициализация генератора сабмишенов.

        Args:
            test_dir: Путь к тестовой выборке
            output_dir: Путь для сохранения результатов
            config_path: Путь к конфигурационному файлу (опционально)
        """
        self.test_dir = Path(test_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Создаем необходимые поддиректории
        self.viz_dir = self.output_dir / "visualizations"
        self.viz_dir.mkdir(exist_ok=True)

        self.metrics_dir = self.output_dir / "metrics"
        self.metrics_dir.mkdir(exist_ok=True)

        self.temp_dir = self.output_dir / "temp"
        self.temp_dir.mkdir(exist_ok=True)

        # Инициализируем движок
        self.engine = self._init_engine(config_path)

        # Статистика обработки
        self.stats = {
            'start_time': datetime.now().isoformat(),
            'end_time': None,
            'total_files_found': 0,
            'files_processed': 0,
            'errors': 0,
            'skipped': 0,
            'unique_ids': set(),
            'file_types': defaultdict(int),
            'error_details': [],
            'processing_time': 0
        }

        # Кэш для уже обработанных ID (избегаем дубликатов)
        self.processed_ids = set()

        logger.info(f"Инициализирован SubmissionGenerator")
        logger.info(f"  Тестовая директория: {self.test_dir}")
        logger.info(f"  Директория вывода: {self.output_dir}")

        # Проверяем существование тестовой директории
        if not self.test_dir.exists():
            logger.error(f"Тестовая директория {test_dir} не существует!")
            raise FileNotFoundError(f"Директория {test_dir} не найдена")

    def _init_engine(self, config_path: Optional[str] = None) -> DiagnosticEngine:
        """
                Инициализация диагностического движка.

                Args:
                    config_path: Путь к конфигурации модуля

                Returns:
                    DiagnosticEngine: Инициализированный движок
                """
        try:
            engine = DiagnosticEngine()

            # Используем конфиг по умолчанию если не указан
            if config_path is None:
                config_path = "modules/hip_module/config.yaml"

            # Проверяем существование конфига
            if not Path(config_path).exists():
                logger.warning(f"Конфиг {config_path} не найден, создаем базовый")
                self._create_default_config(config_path)

            # Загружаем модуль
            engine.load_module("hip_module", config_path)
            logger.info("Диагностический движок успешно инициализирован")

            return engine

        except Exception as e:
            logger.error(f"Ошибка инициализации движка: {e}")
            raise

    def _create_default_config(self, config_path: str):
        """
        Создает конфиг по умолчанию если его нет.
        """
        config = {
            'module_name': 'hip_dysplasia',
            'version': '1.0.0',
            'weights_path': 'modules/hip_module/weights/hip_keypoints_model.pth',
            'normal_values': {
                'acetabular_angle': {
                    'min': 15,
                    'max': 30,
                    'unit': 'degrees'
                },
                'head_position': {
                    'normal_quadrant': 'нижне-внутренний'
                }
            },
            'classification_thresholds': {
                'acetabular_angle_warning': 25,
                'acetabular_angle_critical': 30
            }
        }

        # Создаем директорию если нужно
        Path(config_path).parent.mkdir(parents=True, exist_ok=True)

        # Сохраняем конфиг
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True)

        logger.info(f"Создан конфиг по умолчанию: {config_path}")

    def find_image_files(self, directory: Optional[Path] = None) -> List[Path]:
        """
        Рекурсивно находит все файлы изображений в директории.

        Args:
            directory: Директория для поиска (по умолчанию test_dir)

        Returns:
            List[Path]: Список путей к файлам изображений
        """
        if directory is None:
            directory = self.test_dir

        image_files = []

        try:
            for item in directory.iterdir():
                if item.is_dir():
                    # Рекурсивно обходим поддиректории
                    image_files.extend(self.find_image_files(item))
                else:
                    # Проверяем, является ли файл изображением
                    if self._is_image_file(item):
                        image_files.append(item)

        except PermissionError:
            logger.warning(f"Нет доступа к директории {directory}")
        except Exception as e:
            logger.error(f"Ошибка при обходе {directory}: {e}")

        return image_files

    def _is_image_file(self, file_path: Path) -> bool:
        """
        Проверяет, является ли файл изображением (DICOM или обычное).

        Args:
            file_path: Путь к файлу

        Returns:
            bool: True если файл является изображением
        """
        # Проверка по расширению
        suffix = file_path.suffix.lower()

        # Проверяем поддерживаемые форматы
        for category, extensions in self.SUPPORTED_FORMATS.items():
            if suffix in extensions:
                self.stats['file_types'][category] += 1
                return True

        # Если нет расширения, проверяем DICOM сигнатуру
        if suffix == '':
            try:
                with open(file_path, 'rb') as f:
                    f.seek(self.DICOM_OFFSET)
                    magic = f.read(4)
                    if magic == self.DICOM_SIGNATURE:
                        self.stats['file_types']['dicom_no_ext'] += 1
                        return True

                    # Пробуем прочитать как DICOM через pydicom
                    try:
                        pydicom.dcmread(file_path, stop_before_pixels=True, force=True)
                        self.stats['file_types']['dicom_no_ext'] += 1
                        return True
                    except:
                        pass
            except:
                pass

        return False

    def extract_id_from_path(self, file_path: Path) -> Optional[str]:
        """
        Извлекает ID объекта из полного пути к файлу.

        Args:
            file_path: Путь к файлу

        Returns:
            Optional[str]: ID объекта или None если не удалось извлечь
        """
        parts = file_path.parts

        # Паттерны для поиска ID
        id_patterns = [
            # Папки верхнего уровня с ID (1OGQ64, 28v1xk)
            lambda p: len(p) in [6, 7] and
                     any(c.isalpha() for c in p) and
                     any(c.isdigit() for c in p) and
                     not p.isdigit(),

            # Имена файлов с ID (71dphp.dcm -> 71dphp)
            lambda p: file_path.suffix and
                     len(p) in [6, 7] and
                     any(c.isalpha() for c in p) and
                     any(c.isdigit() for c in p),

            # Subject папки (subject0001)
            lambda p: p.startswith('subject') and p[7:].isdigit(),

            # Числовые ID (если это единственная папка с числами)
            lambda p: p.isdigit() and len(p) > 5 and
                     any(part.isalpha() for part in parts if part != p)
        ]

        # Ищем ID в пути
        for part in parts:
            for pattern in id_patterns:
                try:
                    if pattern(part):
                        logger.debug(f"Найден ID '{part}' в пути {file_path}")
                        return part
                except:
                    continue

        # Если не нашли по паттернам, берем имя родительской папки
        if len(parts) >= 2:
            parent = parts[-2]
            logger.debug(f"ID не найден, используем родительскую папку: {parent}")
            return parent

        logger.warning(f"Не удалось извлечь ID из {file_path}")
        return None

    def read_image(self, file_path: Path) -> Optional[np.ndarray]:
        """
        Читает изображение из файла (поддерживает DICOM и обычные форматы).

        Args:
            file_path: Путь к файлу

        Returns:
            Optional[np.ndarray]: Изображение в формате numpy array или None
        """
        try:
            suffix = file_path.suffix.lower()

            # DICOM файлы
            if suffix == '.dcm' or suffix == '':
                return self._read_dicom(file_path)

            # Обычные изображения
            elif suffix in self.SUPPORTED_FORMATS['image']:
                return self._read_image_file(file_path)

            else:
                logger.warning(f"Неподдерживаемый формат: {file_path}")
                return None

        except Exception as e:
            logger.error(f"Ошибка чтения {file_path}: {e}")
            self.stats['error_details'].append({
                'file': str(file_path),
                'error': str(e),
                'type': 'read_error'
            })
            return None

    def _read_dicom(self, file_path: Path) -> Optional[np.ndarray]:
        """
        Читает DICOM файл и конвертирует в numpy array.

        Args:
            file_path: Путь к DICOM файлу

        Returns:
            Optional[np.ndarray]: Изображение
        """
        try:
            # Читаем DICOM
            ds = pydicom.dcmread(str(file_path), force=True)
            if not hasattr(ds, 'pixel_array'):
                logger.warning(f"Нет пиксельных данных в {file_path}")
                return None

                # Получаем изображение
            image = ds.pixel_array

            # Нормализация для лучшего отображения
            if image.dtype != np.uint8:
                image = image.astype(np.float32)
                image = (image - image.min()) / (image.max() - image.min() + 1e-8)
                image = (image * 255).astype(np.uint8)

            # Конвертируем в 3-канальное если нужно
            if len(image.shape) == 2:
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            elif len(image.shape) == 3 and image.shape[2] == 1:
                image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

            # Извлекаем метаданные для лога
            metadata = {
                'modality': getattr(ds, 'Modality', 'Unknown'),
                'rows': getattr(ds, 'Rows', 'Unknown'),
                'columns': getattr(ds, 'Columns', 'Unknown'),
                'patient_id': getattr(ds, 'PatientID', 'Unknown'),
                'study_date': getattr(ds, 'StudyDate', 'Unknown')
            }
            logger.debug(f"DICOM метаданные {file_path.name}: {metadata}")

            return image

        except Exception as e:
            logger.error(f"Ошибка чтения DICOM {file_path}: {e}")
            return None


def _read_image_file(self, file_path: Path) -> Optional[np.ndarray]:
    """
    Читает обычный файл изображения (JPEG, PNG и т.д.).

    Args:
        file_path: Путь к файлу изображения

    Returns:
        Optional[np.ndarray]: Изображение
    """
    try:
        # Читаем изображение
        image = cv2.imread(str(file_path))

        if image is None:
            logger.warning(f"Не удалось прочитать {file_path}")
            return None

        # Конвертируем в 3-канальное если нужно
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        elif len(image.shape) == 3 and image.shape[2] == 1:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

        logger.debug(f"Загружено изображение {file_path.name}: {image.shape}")

        return image

    except Exception as e:
        logger.error(f"Ошибка чтения {file_path}: {e}")
        return None


def preprocess_image(self, image: np.ndarray) -> np.ndarray:
    """
    Предобработка изображения перед анализом.

    Args:
        image: Исходное изображение

    Returns:
        np.ndarray: Предобработанное изображение
    """
    try:
        # Изменяем размер для ускорения
        target_size = (512, 512)
        if image.shape[:2] != target_size:
            image = cv2.resize(image, target_size)

        # Улучшение контраста для медицинских изображений
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            image = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)

        return image

    except Exception as e:
        logger.error(f"Ошибка предобработки: {e}")
        return image


def analyze_image(self, image: np.ndarray, file_path: Path) -> Dict[str, Any]:
    """
    Анализирует изображение с помощью диагностического движка.

    Args:
        image: Изображение для анализа
        file_path: Путь к файлу (для логирования)

    Returns:
        Dict[str, Any]: Результаты анализа
    """
    try:
        # Предобработка
        processed_image = self.preprocess_image(image)
        # Анализ
        result = self.engine.analyze(processed_image, mode='education')

        # Добавляем метаданные
        result['file_path'] = str(file_path)
        result['image_shape'] = image.shape

        return result

    except Exception as e:
        logger.error(f"Ошибка анализа {file_path}: {e}")
        self.stats['error_details'].append({
            'file': str(file_path),
            'error': str(e),
            'type': 'analysis_error'
        })
        return {
            'class': 0,
            'confidence': 0.0,
            'diagnosis': f"Ошибка анализа: {e}",
            'error': str(e)
        }

    def create_visualization(self, image: np.ndarray, result: Dict[str, Any],
                             item_id: str) -> np.ndarray:
        """
        Создает визуализацию результатов анализа.

        Args:
            image: Исходное изображение
            result: Результаты анализа
            item_id: ID объекта

        Returns:
            np.ndarray: Изображение с визуализацией
        """
        try:
            # Визуализация через движок
            visualized = self.engine.visualize(image, result, mode='education')

            # Добавляем информационную панель
            h, w = visualized.shape[:2]

            # Добавляем ID и класс
            class_text = f"ID: {item_id} | Класс: {'ПАТОЛОГИЯ' if result.get('class') == 1 else 'НОРМА'}"
            confidence = result.get('confidence', 0)

            cv2.putText(visualized, class_text, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(visualized, f"Уверенность: {confidence:.1%}", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

            # Добавляем временную метку
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(visualized, timestamp, (w - 200, h - 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100, 100, 100), 1)

            return visualized

        except Exception as e:
            logger.error(f"Ошибка создания визуализации для {item_id}: {e}")
            return image

    def save_results(self, item_id: str, result: Dict[str, Any],
                     visualization: np.ndarray):
        """
        Сохраняет результаты анализа для одного объекта.

        Args:
            item_id: ID объекта
            result: Результаты анализа
            visualization: Визуализированное изображение
        """
        try:
            # Сохраняем визуализацию
            viz_path = self.viz_dir / f"{item_id}.png"
            cv2.imwrite(str(viz_path), visualization)

            # Сохраняем метрики в JSON
            metrics = {
                'id': item_id,
                'class': result.get('class', 0),
                'confidence': float(result.get('confidence', 0)),
                'diagnosis': result.get('diagnosis', 'Не определено'),
                'metrics': result.get('metrics', {}),
                'timestamp': datetime.now().isoformat()
            }

            metrics_path = self.metrics_dir / f"{item_id}.json"
            with open(metrics_path, 'w', encoding='utf-8') as f:
                json.dump(metrics, f, indent=2, ensure_ascii=False)

            # Также сохраняем текстовую версию для удобства
            text_path = self.metrics_dir / f"{item_id}.txt"
            with open(text_path, 'w', encoding='utf-8') as f:
                f.write(f"ID: {item_id}\n")
                f.write(f"Класс: {'Патология' if result.get('class') == 1 else 'Норма'}\n")
                f.write(f"Уверенность: {result.get('confidence', 0):.1%}\n")
                f.write(f"Диагноз: {result.get('diagnosis', 'Не определено')}\n\n")

                if 'metrics' in result:
                    f.write("МЕТРИКИ:\n")
            for key, value in result['metrics'].items():
                if not isinstance(value, dict):
                    f.write(f"  {key}: {value}\n")

            logger.debug(f"Результаты сохранены для {item_id}")

        except Exception as e:
            logger.error(f"Ошибка сохранения результатов для {item_id}: {e}")


def process_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
    """
    Обрабатывает один файл: читает, анализирует, сохраняет результаты.

    Args:
        file_path: Путь к файлу

    Returns:
        Optional[Dict[str, Any]]: Результат анализа или None
    """
    try:
        # Извлекаем ID
        item_id = self.extract_id_from_path(file_path)
        if not item_id:
            self.stats['skipped'] += 1
            logger.debug(f"Пропущен файл без ID: {file_path}")
            return None

        # Проверяем дубликаты
        if item_id in self.processed_ids:
            logger.debug(f"ID {item_id} уже обработан, пропускаем")
            self.stats['skipped'] += 1
            return None

        logger.info(f"Обработка {file_path} (ID: {item_id})")

        # Читаем изображение
        image = self.read_image(file_path)
        if image is None:
            self.stats['errors'] += 1
            return None

        # Анализируем
        result = self.analyze_image(image, file_path)

        # Создаем визуализацию
        visualization = self.create_visualization(image, result, item_id)

        # Сохраняем результаты
        self.save_results(item_id, result, visualization)

        # Обновляем статистику
        self.stats['files_processed'] += 1
        self.stats['unique_ids'].add(item_id)
        self.processed_ids.add(item_id)

        return {
            'id': item_id,
            'class': result.get('class', 0),
            'confidence': result.get('confidence', 0),
            'diagnosis': result.get('diagnosis', ''),
            'file': str(file_path)
        }

    except Exception as e:
        logger.error(f"Критическая ошибка при обработке {file_path}: {e}")
        self.stats['errors'] += 1
        self.stats['error_details'].append({
            'file': str(file_path),
            'error': str(e),
            'type': 'critical_error'
        })
        return None


def generate_csv(self, results: List[Dict[str, Any]]) -> Path:
    """
    Генерирует CSV файл с результатами для отправки.

    Args:
        results: Список результатов анализа

    Returns:
        Path: Путь к созданному CSV файлу
    """
    if not results:
        logger.error("Нет результатов для сохранения в CSV")
        return None

    # Создаем DataFrame
    df = pd.DataFrame([{
        'id': r['id'],
        'class': r['class']
    } for r in results])

    # Убираем дубликаты
    df = df.drop_duplicates(subset=['id'])

    # Сортируем по ID
    df = df.sort_values('id')

    # Сохраняем
    csv_path = self.output_dir / "predictions.csv"
    df.to_csv(csv_path, index=False)

    logger.info(f"CSV файл сохранен: {csv_path}")
    logger.info(f"Статистика классов в CSV:")
    logger.info(f"  - Класс 0 (норма): {(df['class'] == 0).sum()}")
    logger.info(f"  - Класс 1 (патология): {(df['class'] == 1).sum()}")
    logger.info(f"  - Всего записей: {len(df)}")

    # Сохраняем также с расширенной информацией
    detailed_df = pd.DataFrame(results)
    detailed_path = self.output_dir / "predictions_detailed.csv"
    detailed_df.to_csv(detailed_path, index=False)

    return csv_path

    def generate_report(self, results: List[Dict[str, Any]]):
        """
        Генерирует подробный отчет о обработке.
        Args:
            results: Список результатов анализа
        """
        report_path = self.output_dir / "report.txt"

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("ОТЧЕТ ПО ОБРАБОТКЕ ТЕСТОВОЙ ВЫБОРКИ\n")
            f.write("=" * 60 + "\n\n")

            f.write("ИНФОРМАЦИЯ О ЗАПУСКЕ:\n")
            f.write(f"  Начало: {self.stats['start_time']}\n")
            f.write(f"  Конец: {datetime.now().isoformat()}\n")
            f.write(f"  Тестовая директория: {self.test_dir}\n")
            f.write(f"  Директория вывода: {self.output_dir}\n\n")

            f.write("СТАТИСТИКА ОБРАБОТКИ:\n")
            f.write(f"  Всего найдено файлов: {self.stats['total_files_found']}\n")
            f.write(f"  Успешно обработано: {self.stats['files_processed']}\n")
            f.write(f"  Ошибок: {self.stats['errors']}\n")
            f.write(f"  Пропущено: {self.stats['skipped']}\n")
            f.write(f"  Уникальных ID: {len(self.stats['unique_ids'])}\n\n")

            f.write("ТИПЫ ФАЙЛОВ:\n")
            for file_type, count in self.stats['file_types'].items():
                f.write(f"  {file_type}: {count}\n")

            f.write("\nРЕЗУЛЬТАТЫ АНАЛИЗА:\n")
            if results:
                classes = [r['class'] for r in results]
                f.write(f"  Класс 0 (норма): {classes.count(0)}\n")
                f.write(f"  Класс 1 (патология): {classes.count(1)}\n")

                avg_confidence = np.mean([r['confidence'] for r in results])
                f.write(f"  Средняя уверенность: {avg_confidence:.1%}\n")

            f.write("\nСПИСОК ОБРАБОТАННЫХ ID:\n")
            for r in sorted(results, key=lambda x: x['id']):
                f.write(f"  {r['id']}: класс {r['class']} (уверенность {r['confidence']:.1%})\n")

            if self.stats['error_details']:
                f.write("\nДЕТАЛИ ОШИБОК:\n")
                for error in self.stats['error_details'][:10]:  # Первые 10 ошибок
                    f.write(f"  {error['file']}: {error['error']}\n")
                if len(self.stats['error_details']) > 10:
                    f.write(f"  ... и еще {len(self.stats['error_details']) - 10} ошибок\n")

        logger.info(f"Отчет сохранен: {report_path}")

    def save_statistics(self):
        """
        Сохраняет статистику обработки в JSON.
        """
        self.stats['end_time'] = datetime.now().isoformat()
        self.stats['unique_ids'] = list(self.stats['unique_ids'])
        self.stats['file_types'] = dict(self.stats['file_types'])

        stats_path = self.output_dir / "statistics.json"
        with open(stats_path, 'w', encoding='utf-8') as f:
            json.dump(self.stats, f, indent=2, ensure_ascii=False, default=str)

        logger.info(f"Статистика сохранена: {stats_path}")

    def cleanup(self):
        """
        Очищает временные файлы.
        """
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                logger.info("Временные файлы удалены")
        except Exception as e:
            logger.warning(f"Ошибка при удалении временных файлов: {e}")

    def run(self) -> List[Dict[str, Any]]:
        """
        Запускает полный процесс генерации сабмишена.

        Returns:
            List[Dict[str, Any]]: Список результатов анализа
        """
        logger.info("=" * 60)
        logger.info("ЗАПУСК ГЕНЕРАЦИИ САБМИШЕНА")
        logger.info("=" * 60)

        try:
            # Находим все файлы
            logger.info("Поиск файлов изображений...")
            all_files = self.find_image_files()
            self.stats['total_files_found'] = len(all_files)

            logger.info(f"Найдено {len(all_files)} файлов")

            if not all_files:
                logger.warning("Не найдено файлов для обработки!")
                return []

            # Обрабатываем файлы

            results = []
            for file_path in tqdm(all_files, desc="Обработка файлов"):
                result = self.process_file(file_path)
                if result:
                    results.append(result)

            # Генерируем выходные файлы
            if results:
                self.generate_csv(results)
                self.generate_report(results)
                self.save_statistics()

                logger.info("=" * 60)
                logger.info("ГЕНЕРАЦИЯ ЗАВЕРШЕНА УСПЕШНО")
                logger.info(f"Обработано ID: {len(results)}")
                logger.info(f"Результаты сохранены в: {self.output_dir}")
                logger.info("=" * 60)
            else:
                logger.error("Не удалось получить результаты ни для одного файла")

            return results

        except Exception as e:
            logger.error(f"Критическая ошибка в процессе генерации: {e}")
            raise

        finally:
            self.cleanup()


def preview_results(self, results: List[Dict[str, Any]], n: int = 5):
    """
    Показывает предпросмотр результатов.

    Args:
        results: Список результатов
        n: Количество записей для показа
    """
    if not results:
        print("\nНет результатов для предпросмотра")
        return

    print("\n" + "=" * 60)
    print("ПРЕДПРОСМОТР РЕЗУЛЬТАТОВ")
    print("=" * 60)

    # Показываем первые n результатов
    for i, r in enumerate(results[:n]):
        print(f"\n{i + 1}. ID: {r['id']}")
        print(f"   Класс: {r['class']} ({'патология' if r['class'] == 1 else 'норма'})")
        print(f"   Уверенность: {r['confidence']:.1%}")
        print(
            f"   Диагноз: {r['diagnosis'][:100]}..." if len(r['diagnosis']) > 100 else f"   Диагноз: {r['diagnosis']}")

    # Показываем статистику
    print("\n" + "-" * 40)
    classes = [r['class'] for r in results]
    print(f"Всего записей: {len(results)}")
    print(f"Норма (0): {classes.count(0)}")
    print(f"Патология (1): {classes.count(1)}")
    print(f"Средняя уверенность: {np.mean([r['confidence'] for r in results]):.1%}")
    print("=" * 60)


def main():
    """
    Точка входа для командной строки.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Генерация сабмишена для хакатона по диагностике дисплазии ТБС",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        Примеры использования:
          python generate_submission.py --test_dir ../data/test --output_dir ../submissions
          python generate_submission.py --test_dir ../data/test --output_dir ../submissions --config custom_config.yaml
          python generate_submission.py --test_dir ../data/test --output_dir ../submissions --preview 10
                """
    )

    parser.add_argument('--test_dir', type=str, default='../data/test',
                        help='Путь к тестовой выборке (по умолчанию: ../data/test)')

    parser.add_argument('--output_dir', type=str, default='../submissions',
                        help='Путь для сохранения результатов (по умолчанию: ../submissions)')

    parser.add_argument('--config', type=str, default=None,
                        help='Путь к конфигурационному файлу модуля')

    parser.add_argument('--preview', type=int, default=5,
                        help='Количество записей для предпросмотра (по умолчанию: 5)')

    parser.add_argument('--verbose', action='store_true',
                        help='Подробный вывод в консоль')

    args = parser.parse_args()

    # Настройка уровня логирования
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        # Создаем генератор
        generator = SubmissionGenerator(
            test_dir=args.test_dir, output_dir=args.output_dir,
            config_path=args.config
        )

        # Запускаем обработку
        results = generator.run()

        # Показываем предпросмотр
        if results:
            generator.preview_results(results, n=args.preview)

            # Показываем путь к CSV
            csv_path = generator.output_dir / "predictions.csv"
            if csv_path.exists():
                print(f"\n✅ CSV файл готов: {csv_path}")
                print(f"   Размер: {csv_path.stat().st_size / 1024:.1f} KB")

    except KeyboardInterrupt:
        logger.info("\n\nПроцесс прерван пользователем")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
