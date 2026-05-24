from app import db
from datetime import datetime

class ModerationFlag(db.Model):
    """Модель флага нарушения (жалоба на объявление)"""
    __tablename__ = 'moderation_flags'
    
    id = db.Column(db.Integer, primary_key=True)
    announcement_id = db.Column(db.Integer, db.ForeignKey('announcements.id'), nullable=False, index=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Причина жалобы
    reason = db.Column(db.String(100), nullable=False)  # spam, abuse, illegal, wrong_price и т.д.
    details = db.Column(db.Text)
    
    # Статус
    status = db.Column(db.String(20), default='pending')  # pending, reviewed, resolved, dismissed
    resolution = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    reviewed_at = db.Column(db.DateTime)
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Отношение для модератора
    reviewed_by = db.relationship('User', foreign_keys=[reviewed_by_id], backref='moderation_reviews')
    # Отношение для того, кто подал жалобу
    reporter = db.relationship('User', foreign_keys=[reporter_id], backref='reported_flags')
    # Отношение к объявлению (backref 'announcement' уже определен в Announcement.moderation_flags)
    
    def __repr__(self):
        return f'<ModerationFlag for announcement {self.announcement_id}>'

class ModerationReport(db.Model):
    """Модель отчета модератора"""
    __tablename__ = 'moderation_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    moderator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    # Объект модерации
    object_type = db.Column(db.String(50), nullable=False)  # announcement, user, message
    object_id = db.Column(db.Integer, nullable=False)
    
    # Действие
    action = db.Column(db.String(50), nullable=False)  # approved, rejected, removed, warning
    reason = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Отношение
    moderator = db.relationship('User', backref='moderation_reports')
    
    def __repr__(self):
        return f'<ModerationReport {self.action} on {self.object_type}>'
