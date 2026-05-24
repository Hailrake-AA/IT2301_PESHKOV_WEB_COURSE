from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Message, Announcement
from app.models.message import Message as MessageModel
from app.models.user import User
from datetime import datetime

bp = Blueprint('messages', __name__)

@bp.route('/messages')
@login_required
def inbox():
    """Входящие сообщения"""
    page = request.args.get('page', 1, type=int)
    
    # Получить все диалоги с неудаленными сообщениями
    messages = MessageModel.query.filter(
        (MessageModel.recipient_id == current_user.id) & 
        (MessageModel.is_deleted_by_recipient == False)
    ).order_by(MessageModel.created_at.desc())
    
    from config import Config
    pagination = messages.paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)
    
    # Группировка по отправителям
    conversations = {}
    for msg in pagination.items:
        sender_id = msg.sender_id
        if sender_id not in conversations:
            conversations[sender_id] = msg
    
    return render_template('messages/inbox.html',
                         conversations=conversations,
                         pagination=pagination)

@bp.route('/messages/conversation/<int:user_id>')
@login_required
def conversation(user_id):
    """Диалог с пользователем"""
    other_user = User.query.get_or_404(user_id)
    
    page = request.args.get('page', 1, type=int)
    
    # Получить сообщения в обе стороны
    messages = MessageModel.query.filter(
        ((MessageModel.sender_id == current_user.id) & (MessageModel.recipient_id == user_id)) |
        ((MessageModel.sender_id == user_id) & (MessageModel.recipient_id == current_user.id))
    ).order_by(MessageModel.created_at.asc())
    
    from config import Config
    pagination = messages.paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)
    
    # Отметить входящие сообщения как прочитанные
    for msg in pagination.items:
        if msg.recipient_id == current_user.id and not msg.is_read:
            msg.mark_as_read()
    db.session.commit()
    
    # Получить объявление, если оно есть в сообщениях
    announcement = None
    for msg in pagination.items:
        if msg.announcement_id:
            announcement = Announcement.query.get(msg.announcement_id)
            break
    
    return render_template('messages/conversation.html',
                         other_user=other_user,
                         messages=pagination.items,
                         pagination=pagination,
                         announcement=announcement)

@bp.route('/messages/send', methods=['GET', 'POST'])
@login_required
def send_message():
    """Отправка сообщения"""
    if request.method == 'POST':
        recipient_id = request.form.get('recipient_id', type=int)
        subject = request.form.get('subject', '')
        body = request.form.get('body')
        announcement_id = request.form.get('announcement_id', type=int)
        
        if not body:
            flash('Сообщение не может быть пустым', 'danger')
            return redirect(url_for('messages.send_message'))
        
        recipient = User.query.get_or_404(recipient_id)
        
        if recipient_id == current_user.id:
            flash('Вы не можете отправлять сообщения самому себе', 'danger')
            return redirect(url_for('messages.send_message'))
        
        message = MessageModel(
            sender_id=current_user.id,
            recipient_id=recipient_id,
            subject=subject,
            body=body,
            announcement_id=announcement_id
        )
        
        db.session.add(message)
        db.session.commit()
        
        flash('Сообщение отправлено', 'success')
        
        if announcement_id:
            return redirect(url_for('announcements.view', id=announcement_id))
        
        return redirect(url_for('messages.conversation', user_id=recipient_id))
    
    recipient_id = request.args.get('recipient_id', type=int)
    announcement_id = request.args.get('announcement_id', type=int)
    
    recipient = User.query.get(recipient_id) if recipient_id else None
    announcement = Announcement.query.get(announcement_id) if announcement_id else None
    
    return render_template('messages/send.html',
                         recipient=recipient,
                         announcement=announcement)

@bp.route('/messages/<int:id>/mark-read', methods=['POST'])
@login_required
def mark_read(id):
    """Отметить сообщение как прочитанное"""
    message = MessageModel.query.get_or_404(id)
    
    if message.recipient_id != current_user.id:
        return jsonify({'error': 'Доступ запрещен'}), 403
    
    message.mark_as_read()
    db.session.commit()
    
    return jsonify({'status': 'ok'})

@bp.route('/messages/<int:id>/delete', methods=['POST'])
@login_required
def delete_message(id):
    """Удалить сообщение"""
    message = MessageModel.query.get_or_404(id)
    
    if message.sender_id == current_user.id:
        message.is_deleted_by_sender = True
    elif message.recipient_id == current_user.id:
        message.is_deleted_by_recipient = True
    else:
        return jsonify({'error': 'Доступ запрещен'}), 403
    
    # Если удалено с обеих сторон, удалить из БД
    if message.is_deleted_by_sender and message.is_deleted_by_recipient:
        db.session.delete(message)
    
    db.session.commit()
    return jsonify({'status': 'ok'})
