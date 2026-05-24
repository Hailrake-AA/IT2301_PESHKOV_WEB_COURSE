from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import os

db = SQLAlchemy()
login_manager = LoginManager()

def create_app(config_name='development'):
    """Factory функция для создания Flask приложения"""
    app = Flask(__name__)
    
    # Загрузка конфигурации
    from config import config
    app.config.from_object(config[config_name])
    
    # Создание папки uploads если не существует
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Инициализация расширений
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Пожалуйста, войдите в аккаунт.'
    login_manager.login_message_category = 'info'
    
    # Регистрация blueprint'ов
    from app.routes import auth, announcements, messages, profile, moderation, api
    
    app.register_blueprint(auth.bp)
    app.register_blueprint(announcements.bp)
    app.register_blueprint(messages.bp)
    app.register_blueprint(profile.bp)
    app.register_blueprint(moderation.bp)
    app.register_blueprint(api.bp)
    
    # Создание таблиц БД
    with app.app_context():
        db.create_all()
    
    # Хендлеры ошибок
    register_error_handlers(app)
    
    return app

def register_error_handlers(app):
    """Регистрация обработчиков ошибок"""
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Страница не найдена'}, 404
    
    @app.errorhandler(500)
    def server_error(error):
        return {'error': 'Ошибка сервера'}, 500
    
    @app.errorhandler(403)
    def forbidden(error):
        return {'error': 'Доступ запрещен'}, 403
