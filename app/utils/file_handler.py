"""
Утилиты для обработки файлов
"""
import os
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'heic', 'heif'}

def allowed_file(filename):
    """Проверить, допустимо ли расширение файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_upload_file(file, folder='general'):
    """Сохранить загруженный файл и вернуть путь относительно uploads/"""
    if not file or file.filename == '':
        return None
    
    if not allowed_file(file.filename):
        return None
    
    filename = secure_filename(file.filename)
    
    # Генерировать уникальное имя
    import time
    unique_filename = f"{int(time.time())}_{filename}"
    
    upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], folder)
    os.makedirs(upload_path, exist_ok=True)
    
    file_path = os.path.join(upload_path, unique_filename)
    
    # Конвертировать HEIC в JPEG перед сохранением
    file_extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    if file_extension in ('heic', 'heif'):
        try:
            # Пытаемся конвертировать HEIC в JPEG
            from pillow_heif import register_heif_opener
            register_heif_opener()
            heif_image = Image.open(file)
            heif_image = heif_image.convert('RGB')
            # Меняем расширение на jpg
            unique_filename = unique_filename.rsplit('.', 1)[0] + '.jpg'
            file_path = os.path.join(upload_path, unique_filename)
            heif_image.save(file_path, 'JPEG', quality=85)
        except ImportError:
            # Если pillow-heif не установлен, пробуем сохранить как есть
            file.save(file_path)
            compress_image(file_path)
        except Exception as e:
            print(f"Ошибка конвертации HEIC: {e}")
            return None
    else:
        file.save(file_path)
        # Сжать изображение
        compress_image(file_path)
    
    # Возвращаем путь относительно папки uploads
    return os.path.join(folder, unique_filename).replace('\\', '/')

def compress_image(image_path, max_size=(1200, 1200)):
    """Сжать изображение до максимального размера"""
    try:
        image = Image.open(image_path)
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Определяем формат по расширению файла
        file_extension = image_path.rsplit('.', 1)[1].lower() if '.' in image_path else ''
        
        if file_extension == 'png':
            # Для PNG сохраняем с оптимизацией, но без потери качества
            image.save(image_path, optimize=True, compress_level=6)
        elif file_extension in ('jpg', 'jpeg'):
            # Для JPEG используем качество
            image.save(image_path, 'JPEG', quality=85, optimize=True)
        else:
            # Для других форматов используем стандартное сохранение
            image.save(image_path, quality=85, optimize=True)
    except Exception as e:
        print(f"Ошибка сжатия изображения: {e}")

def delete_file(filepath):
    """Удалить файл"""
    try:
        full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filepath)
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
    except Exception as e:
        print(f"Ошибка удаления файла: {e}")
    return False
