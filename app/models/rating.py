from app import db
from datetime import datetime

class Rating(db.Model):
    """Модель рейтинга/отзыва"""
    __tablename__ = 'ratings'
    
    id = db.Column(db.Integer, primary_key=True)
    rater_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    rated_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Оценка
    rating = db.Column(db.Integer, nullable=False)  # от 1 до 5
    comment = db.Column(db.Text)
    
    # Тип взаимодействия
    transaction_type = db.Column(db.String(50))  # 'buyer', 'seller', 'exchange'
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Rating {self.rating}/5 from {self.rater.username}>'
