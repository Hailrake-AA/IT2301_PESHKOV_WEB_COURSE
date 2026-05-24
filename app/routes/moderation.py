from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Announcement, ModerationFlag, ModerationReport
from app.models.announcement import Announcement as AnnouncementModel
from app.models.moderation import ModerationFlag as ModerationFlagModel, ModerationReport as ModerationReportModel
from app.models.user import User
from datetime import datetime, timedelta
from functools import wraps

bp = Blueprint('moderation', __name__)

def moderator_required(f):
    """Декоратор для проверки прав модератора"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_moderator:
            flash('Только модераторы могут получать доступ к этой странице', 'danger')
            return redirect(url_for('announcements.index'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/moderation/dashboard')
@login_required
@moderator_required
def dashboard():
    """Панель модератора и администратора"""
    # Статистика жалоб
    pending_flags = ModerationFlagModel.query.filter_by(status='pending').count()
    resolved_flags = ModerationFlagModel.query.filter_by(status='resolved').count()
    total_flags = ModerationFlagModel.query.count()
    
    # Статистика пользователей
    total_users = User.query.count()
    banned_users = User.query.filter_by(is_banned=True).count()
    moderators = User.query.filter_by(is_moderator=True).count()
    
    # Последние отчеты
    recent_reports = ModerationReportModel.query.order_by(
        ModerationReportModel.created_at.desc()
    ).limit(10).all()
    
    # Список пользователей для управления
    page = request.args.get('page', 1, type=int)
    from config import Config
    users_paginated = User.query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False
    )
    
    return render_template('moderation/admin_dashboard.html',
                         pending_flags=pending_flags,
                         resolved_flags=resolved_flags,
                         total_flags=total_flags,
                         total_users=total_users,
                         banned_users=banned_users,
                         moderators=moderators,
                         recent_reports=recent_reports,
                         users_paginated=users_paginated)

@bp.route('/moderation/flags')
@login_required
@moderator_required
def flags_list():
    """Список флагов нарушений"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'pending')
    
    query = ModerationFlagModel.query
    
    if status:
        query = query.filter_by(status=status)
    
    query = query.order_by(ModerationFlagModel.created_at.desc())
    
    from config import Config
    pagination = query.paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)
    
    return render_template('moderation/flags_list.html',
                         flags=pagination.items,
                         pagination=pagination,
                         current_status=status)

@bp.route('/moderation/flag/<int:id>', methods=['GET', 'POST'])
@login_required
@moderator_required
def review_flag(id):
    """Рассмотрение флага нарушения"""
    flag = ModerationFlagModel.query.get_or_404(id)
    
    if request.method == 'POST':
        action = request.form.get('action')
        resolution = request.form.get('resolution')
        
        if action == 'approve':
            # Одобрить флаг - удалить объявление
            flag.announcement.status = 'removed'
            flag.status = 'resolved'
        elif action == 'dismiss':
            # Отклонить флаг
            flag.status = 'dismissed'
        
        flag.reviewed_at = datetime.utcnow()
        flag.reviewed_by_id = current_user.id
        flag.resolution = resolution
        
        # Создать отчет модератора
        report = ModerationReportModel(
            moderator_id=current_user.id,
            object_type='announcement',
            object_id=flag.announcement_id,
            action=action,
            reason=resolution
        )
        db.session.add(report)
        db.session.commit()
        
        flash(f'Флаг {action}!', 'success')
        return redirect(url_for('moderation.flags_list'))
    
    return render_template('moderation/review_flag.html', flag=flag)

@bp.route('/announcement/<int:id>/flags')
@login_required
def view_announcement_flags(id):
    """Просмотр жалоб на объявление (для автора)"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    # Проверить, что пользователь - автор объявления
    if announcement.author_id != current_user.id:
        flash('У вас нет доступа к этому разделу', 'danger')
        return redirect(url_for('announcements.view', id=id))
    
    # Получить все жалобы на объявление
    flags = ModerationFlagModel.query.filter_by(announcement_id=id).order_by(
        ModerationFlagModel.created_at.desc()
    ).all()
    
    return render_template('moderation/announcement_flags.html', 
                         announcement=announcement, 
                         flags=flags)

@bp.route('/announcement/<int:id>/report', methods=['POST'])
@login_required
def report_announcement(id):
    """Пожаловаться на объявление"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    reason = request.form.get('reason')
    details = request.form.get('details')
    
    if not reason:
        flash('Выберите причину жалобы', 'danger')
        return redirect(url_for('announcements.view', id=id))
    
    # Проверить, не жаловался ли уже этот пользователь
    existing_flag = ModerationFlagModel.query.filter_by(
        announcement_id=id,
        reporter_id=current_user.id,
        reason=reason
    ).first()
    
    if existing_flag:
        flash('Вы уже пожаловались на это объявление по этой причине', 'warning')
        return redirect(url_for('announcements.view', id=id))
    
    flag = ModerationFlagModel(
        announcement_id=id,
        reporter_id=current_user.id,
        reason=reason,
        details=details
    )
    
    db.session.add(flag)
    db.session.commit()
    
    flash('Спасибо за вашу жалобу. Модераторы рассмотрят её в ближайшее время.', 'success')
    return redirect(url_for('announcements.view', id=id))

@bp.route('/user/<int:id>/ban', methods=['POST'])
@login_required
@moderator_required
def ban_user(id):
    """Заблокировать пользователя"""
    user = User.query.get_or_404(id)
    reason = request.form.get('reason', 'Нарушение правил сайта')
    
    user.is_banned = True
    user.ban_reason = reason
    
    # Деактивировать все активные объявления
    from app.models.announcement import Announcement
    Announcement.query.filter_by(author_id=id, status='active').update({'status': 'removed'})
    
    # Создать отчет
    report = ModerationReportModel(
        moderator_id=current_user.id,
        object_type='user',
        object_id=id,
        action='banned',
        reason=reason
    )
    db.session.add(report)
    db.session.commit()
    
    flash(f'Пользователь {user.username} заблокирован', 'success')
    return redirect(request.referrer or url_for('moderation.dashboard'))

@bp.route('/user/<int:id>/toggle_moderator', methods=['POST'])
@login_required
@moderator_required
def toggle_moderator(id):
    """Назначить/снять модератора"""
    user = User.query.get_or_404(id)
    
    if user.id == current_user.id:
        flash('Вы не можете изменить свой статус модератора', 'danger')
        return redirect(request.referrer or url_for('moderation.dashboard'))
    
    user.is_moderator = not user.is_moderator
    
    action = 'назначен' if user.is_moderator else 'снят'
    flash(f'Пользователь {user.username} {action} модератором', 'success')
    
    # Создать отчет
    report = ModerationReportModel(
        moderator_id=current_user.id,
        object_type='user',
        object_id=id,
        action=f'moderator_{"granted" if user.is_moderator else "revoked"}',
        reason=f'Статус модератора {action}'
    )
    db.session.add(report)
    db.session.commit()
    
    return redirect(request.referrer or url_for('moderation.dashboard'))

@bp.route('/user/<int:id>/unban', methods=['POST'])
@login_required
@moderator_required
def unban_user(id):
    """Разблокировать пользователя"""
    user = User.query.get_or_404(id)
    
    user.is_banned = False
    user.ban_reason = None
    
    # Создать отчет
    report = ModerationReportModel(
        moderator_id=current_user.id,
        object_type='user',
        object_id=id,
        action='unbanned',
        reason='Апелляция одобрена'
    )
    db.session.add(report)
    db.session.commit()
    
    flash(f'Пользователь {user.username} разблокирован', 'success')
    return redirect(request.referrer or url_for('moderation.dashboard'))
