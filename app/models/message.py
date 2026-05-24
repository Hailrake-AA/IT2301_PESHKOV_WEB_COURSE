from app import db
from datetime import datetime

class Message(db.Model):
    """Модель сообщения между пользователями"""
    __tablename__ = 'messages'
    
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    announcement_id = db.Column(db.Integer, db.ForeignKey('announcements.id'), index=True)
    
    subject = db.Column(db.String(200))
    body = db.Column(db.Text, nullable=False)
    
    # Статус
    is_read = db.Column(db.Boolean, default=False)
    is_deleted_by_sender = db.Column(db.Boolean, default=False)
    is_deleted_by_recipient = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    read_at = db.Column(db.DateTime)
    
    # Отношение к объявлению
    announcement = db.relationship('Announcement', backref='announcement_messages')
    
    def mark_as_read(self):
        """Отметить сообщение как прочитанное"""
        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Message from {self.sender.username} to {self.recipient.username}>'
