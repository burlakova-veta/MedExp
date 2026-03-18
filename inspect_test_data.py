#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
from pathlib import Path
import pydicom
import json
from collections import defaultdict
import cv2
import numpy as np


def inspect_dataset(data_dir: str, dataset_name: str = "dataset"):
    """
    Подробный просмотр структуры данных (работает и с train, и с test)
    """
    data_path = Path(data_dir)

    if not data_path.exists():
        print(f"❌ Директория {data_dir} не найдена")
        return

    print("\n" + "=" * 70)
    print(f"ИНСПЕКЦИЯ {dataset_name.upper()}")
    print("=" * 70)

    # Собираем статистику
    stats = {
        'total_items': 0,
        'folders': 0,
        'files': 0,
        'dicom_files': 0,
        'jpeg_files': 0,
        'other_files': 0,
        'structure': defaultdict(int),
        'ids': [],
        'classes': set(),
        'age_groups': set()
    }

    def get_file_type(file_path: Path) -> str:
        """Определяет тип файла"""
        if file_path.suffix.lower() == '.dcm':
            return 'dicom'
        elif file_path.suffix.lower() in ['.jpg', '.jpeg']:
            return 'jpeg'
        else:
            return 'other'

    def extract_id_from_path(path: Path, depth: int = 0) -> str:
        """Извлекает ID из пути"""
        parts = path.parts

        # Ищем паттерны ID
        for part in parts:
            # subjectXXXX
            if part.startswith('subject') and part[7:].isdigit():
                return part
            # Папки с ID (1OGQ64, 28v1xk и т.д.)
            if len(part) in [6, 7] and any(c.isalpha() for c in part) and any(c.isdigit() for c in part):
                if not part.isdigit():
                    return part
        return None

    def extract_class_from_path(path: Path) -> str:
        """Извлекает класс из пути (норма/патология)"""
        path_str = str(path).lower()
        if 'норма' in path_str or 'norm' in path_str:
            return 'normal'
        elif 'патология' in path_str or 'pathology' in path_str:
            return 'pathology'
        return 'unknown'

    def extract_age_from_path(path: Path) -> str:
        """Извлекает возрастную группу из пути"""
        path_str = str(path).lower()
        if '6 мес' in path_str or '6мес' in path_str or '6_month' in path_str:
            return '6_months'
        return 'unknown'

    def inspect_dir(path: Path, depth: int = 0, parent_class: str = 'unknown', parent_age: str = 'unknown'):
        """Рекурсивный обход директории"""
        try:
            items = list(path.iterdir())
        except PermissionError:
            return

        current_class = extract_class_from_path(path)
        if current_class != 'unknown':
            parent_class = current_class
            stats['classes'].add(current_class)

        current_age = extract_age_from_path(path)
        if current_age != 'unknown':
            parent_age = current_age
            stats['age_groups'].add(parent_age)

        for item in items:
            stats['total_items'] += 1

            if item.is_dir():
                stats['folders'] += 1
                stats['structure'][depth] += 1

                # Проверяем, является ли папка ID
                item_id = extract_id_from_path(item)
                if item_id:
                    stats['ids'].append({
                        'id': item_id,
                        'path': str(item),
                        'class': parent_class,
                        'age': parent_age,
                        'type': 'folder'
                    })

                inspect_dir(item, depth + 1, parent_class, parent_age)
            else:
                stats['files'] += 1
                file_type = get_file_type(item)
                stats[f'{file_type}_files'] += 1

                # Проверяем, является ли файл ID
                if file_type == 'dicom' or file_type == 'jpeg':
                    item_id = item.stem  # имя без расширения
                    # Проверяем паттерн ID
                    if len(item_id) in [6, 7] and any(c.isalpha() for c in item_id) and any(
                            c.isdigit() for c in item_id):
                        stats['ids'].append({
                            'id': item_id,
                            'path': str(item),
                            'class': parent_class,
                            'age': parent_age,
                            'type': 'file',
                            'format': file_type
                        })

                    print("\nАнализ структуры...")
                    inspect_dir(data_path)

                    print("\n" + "=" * 70)
                    print("СТАТИСТИКА:")
                    print("=" * 70)
                    print(f"Всего элементов: {stats['total_items']}")
                    print(f"  - Папок: {stats['folders']}")
                    print(f"  - Файлов: {stats['files']}")
                    print(f"    * DICOM файлов (.dcm): {stats['dicom_files']}")
                    print(f"    * JPEG файлов: {stats['jpeg_files']}")
                    print(f"    * Других файлов: {stats['other_files']}")

                    print(f"\nГлубина структуры:")
                    for depth, count in sorted(stats['structure'].items()):
                        print(f"  - Уровень {depth}: {count} папок")

                    print(f"\nНайдено классов:")
                    for class_name in stats['classes']:
                        print(f"  - {class_name}")

                    if stats['age_groups']:
                        print(f"\nВозрастные группы:")
                        for age in stats['age_groups']:
                            print(f"  - {age}")

                    print(f"\nНайдено ID объектов: {len(stats['ids'])}")

                    # Группируем ID по классам
                    ids_by_class = defaultdict(list)
                    for id_info in stats['ids']:
                        ids_by_class[id_info['class']].append(id_info)

                    print(f"\nID по классам:")
                    for class_name, ids in ids_by_class.items():
                        print(f"\n  {class_name.upper()}: {len(ids)} объектов")
                        # Показываем первые 5 примеров
                        for id_info in ids[:5]:
                            print(f"    - {id_info['id']} ({id_info['type']}, {id_info.get('format', 'folder')})")
                        if len(ids) > 5:
                            print(f"    ... и еще {len(ids) - 5}")

                    # Сохраняем информацию в JSON
                    output_file = Path(f"{dataset_name}_structure.json")
                    with open(output_file, 'w', encoding='utf-8') as f:
                        # Конвертируем defaultdict в обычный dict для JSON
                        stats_json = dict(stats)
                        stats_json['structure'] = dict(stats['structure'])
                        stats_json['ids'] = stats['ids']
                        stats_json['classes'] = list(stats['classes'])
                        stats_json['age_groups'] = list(stats['age_groups'])
                        json.dump(stats_json, f, indent=2, ensure_ascii=False, default=str)

                    print(f"\n✅ Детальная информация сохранена в {output_file}")
                    print("=" * 70)

                def preview_dicom_file(file_path: Path):
                    """Просмотр информации о DICOM файле"""
                    try:
                        ds = pydicom.dcmread(file_path, force=True)
                        print(f"\n📄 DICOM информация для {file_path.name}:")
                        print(f"  - Modality: {getattr(ds, 'Modality', 'N/A')}")
                        print(f"  - Patient ID: {getattr(ds, 'PatientID', 'N/A')}")
                        print(f"  - Patient Age: {getattr(ds, 'PatientAge', 'N/A')}")
                        print(f"  - Patient Sex: {getattr(ds, 'PatientSex', 'N/A')}")
                        print(f"  - Study Date: {getattr(ds, 'StudyDate', 'N/A')}")
                        print(f"  - Image Size: {getattr(ds, 'Rows', 'N/A')} x {getattr(ds, 'Columns', 'N/A')}")
                        return ds
                    except Exception as e:
                        print(f"❌ Ошибка чтения DICOM: {e}")
                        return None

                def preview_jpeg_file(file_path: Path):
                    """Просмотр информации о JPEG файле"""
                    try:
                        img = cv2.imread(str(file_path))
                        if img is not None:
                            print(f"\n🖼️ JPEG информация для {file_path.name}:")
                            print(f"  - Размер: {img.shape[1]} x {img.shape[0]}")
                            print(f"  - Каналы: {img.shape[2] if len(img.shape) > 2 else 1}")
                            print(f"  - Тип данных: {img.dtype}")
                            return img
                    except Exception as e:
                        print(f"❌ Ошибка чтения JPEG: {e}")
                    return None

                if __name__ == "__main__":
                    import sys

                    if len(sys.argv) > 1:
                        data_dir = sys.argv[1]
                        dataset_name = sys.argv[2] if len(sys.argv) > 2 else Path(data_dir).name
                        inspect_dataset(data_dir, dataset_name)

                        # Спрашиваем, хочет ли пользователь просмотреть пример файла
                        print("\n" + "=" * 70)
                        response = input("Хотите просмотреть пример DICOM/JPEG файла? (y/n): ")
                        if response.lower() == 'y':
                            # Ищем первый файл
                            for root, dirs, files in os.walk(data_dir):
                                for file in files:
                                    file_path = Path(root) / file
                                    if file_path.suffix.lower() == '.dcm':
                                        preview_dicom_file(file_path)
                                        break
                                    elif file_path.suffix.lower() in ['.jpg', '.jpeg']:
                                        preview_jpeg_file(file_path)
                                        break
                                break
                    else:
                        print("Использование: python inspect_test_data.py <путь_к_данным> [имя_датасета]")
                        print("Пример: python inspect_test_data.py data/train train")
                        print("Пример: python inspect_test_data.py data/test test")
