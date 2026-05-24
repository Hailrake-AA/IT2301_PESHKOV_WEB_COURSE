from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class User(UserMixin, db.Model):
    """Модель пользователя"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120))
    avatar = db.Column(db.String(255), default='default_avatar.png')
    bio = db.Column(db.Text)
    phone = db.Column(db.String(20))
    
    # Геолокация
    latitude = db.Column(db.Float)  # Широта
    longitude = db.Column(db.Float)  # Долгота
    city = db.Column(db.String(120))
    address = db.Column(db.String(255))
    
    # Статус
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)
    ban_reason = db.Column(db.Text)
    is_moderator = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Рейтинг и статистика
    average_rating = db.Column(db.Float, default=5.0)
    total_reviews = db.Column(db.Integer, default=0)
    
    # Отношения
    announcements = db.relationship('Announcement', backref='author', lazy='dynamic', 
                                   cascade='all, delete-orphan', foreign_keys='Announcement.author_id')
    sent_messages = db.relationship('Message', backref='sender', lazy='dynamic',
                                   cascade='all, delete-orphan', foreign_keys='Message.sender_id')
    received_messages = db.relationship('Message', backref='recipient', lazy='dynamic',
                                       cascade='all, delete-orphan', foreign_keys='Message.recipient_id')
    ratings_given = db.relationship('Rating', backref='rater', lazy='dynamic',
                                   cascade='all, delete-orphan', foreign_keys='Rating.rater_id')
    ratings_received = db.relationship('Rating', backref='rated_user', lazy='dynamic',
                                      cascade='all, delete-orphan', foreign_keys='Rating.rated_user_id')
    
    def set_password(self, password):
        """Установить пароль с хешированием"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Проверить пароль"""
        return check_password_hash(self.password_hash, password)
    
    def get_distance_from(self, latitude, longitude):
        """Получить расстояние от пользователя до точки (в км)"""
        if not self.latitude or not self.longitude:
            return None
        
        from geopy.distance import geodesic
        user_coords = (self.latitude, self.longitude)
        other_coords = (latitude, longitude)
        return geodesic(user_coords, other_coords).kilometers
    
    def get_average_rating(self):
        """Пересчитать среднюю оценку"""
        from app.models.rating import Rating
        ratings = Rating.query.filter_by(rated_user_id=self.id).all()
        if not ratings:
            return 5.0
        avg = sum(r.rating for r in ratings) / len(ratings)
        self.average_rating = round(avg, 2)
        self.total_reviews = len(ratings)
        return avg
    
    def get_unread_messages_count(self):
        """Получить количество непрочитанных сообщений"""
        from app.models.message import Message
        return Message.query.filter_by(recipient_id=self.id, is_read=False).count()
    
    def __repr__(self):
        return f'<User {self.username}>'

@login_manager.user_loader
def load_user(user_id):
    """Загрузить пользователя по ID"""
    return User.query.get(int(user_id))
