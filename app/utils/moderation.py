"""
Утилиты для модерации
"""
from datetime import datetime, timedelta
from app import db
from app.models.moderation import ModerationFlag

def is_spam(user_id, time_window_minutes=60):
    """Проверить, является ли пользователь спамером"""
    threshold = 10  # максимум объявлений за время
    
    time_limit = datetime.utcnow() - timedelta(minutes=time_window_minutes)
    
    from app.models.announcement import Announcement
    recent_announcements = Announcement.query.filter(
        Announcement.author_id == user_id,
        Announcement.created_at > time_limit
    ).count()
    
    return recent_announcements > threshold

def check_announcement_for_flagging(announcement_id):
    """Проверить объявление на количество жалоб"""
    flags_count = ModerationFlag.query.filter_by(
        announcement_id=announcement_id,
        status='pending'
    ).count()
    
    from config import Config
    if flags_count >= Config.MAX_CONSECUTIVE_FLAGS:
        # Автоматически удалить объявление
        from app.models.announcement import Announcement
        ann = Announcement.query.get(announcement_id)
        if ann:
            ann.status = 'removed'
            db.session.commit()
        return True
    
    return False

def automatic_ban_check(user_id):
    """Проверить, должен ли пользователь быть автоматически заблокирован"""
    # Если более 5 объявлений удалено за модерацию
    from app.models.moderation import ModerationReport
    banned_reports = ModerationReport.query.filter_by(
        object_type='announcement',
        action='removed'
    ).all()
    
    ban_count = sum(1 for report in banned_reports if report.object_id in 
                   [ann.id for ann in Announcement.query.filter_by(author_id=user_id)])
    
    if ban_count >= 5:
        from app.models.user import User
        user = User.query.get(user_id)
        if user:
            user.is_banned = True
            user.ban_reason = 'Автоматическое бан за нарушения'
            db.session.commit()
        return True
    
    return False

def get_moderation_stats():
    """Получить статистику модерации"""
    pending = ModerationFlag.query.filter_by(status='pending').count()
    resolved = ModerationFlag.query.filter_by(status='resolved').count()
    dismissed = ModerationFlag.query.filter_by(status='dismissed').count()
    
    from app.models.moderation import ModerationReport
    recent_reports = ModerationReport.query.order_by(
        ModerationReport.created_at.desc()
    ).limit(30).all()
    
    return {
        'pending': pending,
        'resolved': resolved,
        'dismissed': dismissed,
        'total': pending + resolved + dismissed,
        'recent_actions': [
            {
                'action': r.action,
                'type': r.object_type,
                'date': r.created_at.strftime('%Y-%m-%d %H:%M')
            }
            for r in recent_reports
        ]
    }
