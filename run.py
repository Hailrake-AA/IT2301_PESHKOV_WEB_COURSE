#!/usr/bin/env python
"""
Точка входа в приложение
"""
import os
from dotenv import load_dotenv
from app import create_app, db
from app.models import User, Category, Announcement

# Загрузить переменные окружения
load_dotenv()

app = create_app(os.environ.get('FLASK_ENV', 'development'))

@app.shell_context_processor
def make_shell_context():
    """Контекст для оболочки Flask"""
    return {
        'db': db,
        'User': User,
        'Category': Category,
        'Announcement': Announcement
    }

def init_db():
    """Инициализировать базу данных"""
    with app.app_context():
        db.create_all()
        
        # Добавить категории по умолчанию
        categories_data = [
            {'name': 'Электроника', 'slug': 'electronics'},
            {'name': 'Мебель', 'slug': 'furniture'},
            {'name': 'Одежда', 'slug': 'clothing'},
            {'name': 'Книги', 'slug': 'books'},
            {'name': 'Спорт', 'slug': 'sports'},
            {'name': 'Услуги', 'slug': 'services'},
            {'name': 'Другое', 'slug': 'other'},
        ]
        
        for cat_data in categories_data:
            existing = Category.query.filter_by(slug=cat_data['slug']).first()
            if not existing:
                cat = Category(name=cat_data['name'], slug=cat_data['slug'])
                db.session.add(cat)
        
        db.session.commit()
        print("База данных инициализирована!")

if __name__ == '__main__':
    # Инициализировать БД при первом запуске или при отсутствии категорий
    with app.app_context():
        if not db.engine.dialect.has_table(db.engine.connect(), 'categories') or Category.query.count() == 0:
            init_db()
    
    app.run(debug=True)
