from app import db
from datetime import datetime
from sqlalchemy import Index

class Category(db.Model):
    """Модель категории объявлений"""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(255))
    
    # Отношение
    announcements = db.relationship('Announcement', backref='category', lazy='dynamic',
                                   cascade='all, delete-orphan')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Announcement(db.Model):
    """Модель объявления"""
    __tablename__ = 'announcements'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float)  # Цена (может быть None для обмена)
    
    # Категория и тип
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False, index=True)
    is_exchange = db.Column(db.Boolean, default=False)  # True если предложение обмена
    exchange_description = db.Column(db.Text)
    
    # Автор
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Геолокация
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    city = db.Column(db.String(120), nullable=False, index=True)
    address = db.Column(db.String(255))
    
    # Изображения
    main_image = db.Column(db.String(255))
    images = db.Column(db.Text)  # JSON список путей к изображениям
    
    # Статус
    status = db.Column(db.String(20), default='active', index=True)  # active, sold, expired
    is_featured = db.Column(db.Boolean, default=False)  # Спец предложение
    views_count = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expired_at = db.Column(db.DateTime)
    
    # Отношения
    messages = db.relationship('Message', lazy='dynamic',
                              cascade='all, delete-orphan')
    moderation_flags = db.relationship('ModerationFlag', backref='announcement', lazy='dynamic',
                                      cascade='all, delete-orphan')
    
    # Индексы для оптимизации поиска
    __table_args__ = (
        Index('idx_author_status', 'author_id', 'status'),
        Index('idx_category_status', 'category_id', 'status'),
        Index('idx_city_status', 'city', 'status'),
    )
    
    def increment_views(self):
        """Увеличить счетчик просмотров"""
        self.views_count += 1
    
    def mark_as_sold(self):
        """Отметить как проданное"""
        self.status = 'sold'
    
    def get_images_list(self):
        """Получить список изображений"""
        import json
        if self.images:
            try:
                return json.loads(self.images)
            except:
                return []
        return []
    
    def set_images_list(self, images_list):
        """Установить список изображений"""
        import json
        self.images = json.dumps(images_list) if images_list else None
    
    def get_distance_from(self, latitude, longitude):
        """Получить расстояние от объявления до точки (в км)"""
        from geopy.distance import geodesic
        announcement_coords = (self.latitude, self.longitude)
        other_coords = (latitude, longitude)
        return geodesic(announcement_coords, other_coords).kilometers
    
    def __repr__(self):
        return f'<Announcement {self.title}>'
