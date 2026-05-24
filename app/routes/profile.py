from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Rating, User
from app.models.rating import Rating as RatingModel
from app.models.user import User as UserModel
from app.utils.file_handler import save_upload_file, delete_file
import os

bp = Blueprint('profile', __name__)

@bp.route('/profile/<username>')
def view_profile(username):
    """Просмотр профиля пользователя"""
    user = UserModel.query.filter_by(username=username).first_or_404()
    
    page = request.args.get('page', 1, type=int)
    
    # Получить все объявления пользователя (активные и проданные)
    from app.models.announcement import Announcement
    announcements = Announcement.query.filter(
        Announcement.author_id == user.id,
        Announcement.status.in_(['active', 'sold'])
    ).order_by(Announcement.created_at.desc())
    
    from config import Config
    pagination = announcements.paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)
    
    # Получить рейтинги
    ratings = RatingModel.query.filter_by(rated_user_id=user.id).all()
    
    return render_template('profile/view.html',
                         user=user,
                         announcements=pagination.items,
                         pagination=pagination,
                         ratings=ratings)

@bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Редактирование профиля"""
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name')
        current_user.bio = request.form.get('bio')
        current_user.phone = request.form.get('phone')
        
        # Загрузка аватара
        if 'avatar' in request.files:
            avatar_file = request.files['avatar']
            if avatar_file and avatar_file.filename:
                # Удаляем старый аватар
                if current_user.avatar:
                    delete_file(current_user.avatar)
                
                # Сохраняем новый аватар
                new_avatar = save_upload_file(avatar_file, folder='avatars')
                if new_avatar:
                    current_user.avatar = new_avatar
        
        # Геолокация
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        city = request.form.get('city')
        address = request.form.get('address')
        
        if latitude and longitude:
            current_user.latitude = latitude
            current_user.longitude = longitude
        
        current_user.city = city
        current_user.address = address
        
        db.session.commit()
        flash('Профиль обновлен', 'success')
        return redirect(url_for('profile.view_profile', username=current_user.username))
    
    return render_template('profile/edit.html', user=current_user)

@bp.route('/profile/<int:user_id>/rate', methods=['GET', 'POST'])
@login_required
def rate_user(user_id):
    """Оставить рейтинг/отзыв пользователю"""
    user = UserModel.query.get_or_404(user_id)
    
    if user_id == current_user.id:
        flash('Вы не можете оценивать себя', 'danger')
        return redirect(url_for('profile.view_profile', username=user.username))
    
    # Проверить, есть ли уже рейтинг
    existing_rating = RatingModel.query.filter_by(
        rater_id=current_user.id,
        rated_user_id=user_id
    ).first()
    
    if request.method == 'POST':
        rating = request.form.get('rating', type=int)
        comment = request.form.get('comment')
        transaction_type = request.form.get('transaction_type', 'buyer')
        
        if rating < 1 or rating > 5:
            flash('Рейтинг должен быть от 1 до 5', 'danger')
            return redirect(url_for('profile.rate_user', user_id=user_id))
        
        if existing_rating:
            existing_rating.rating = rating
            existing_rating.comment = comment
            existing_rating.transaction_type = transaction_type
        else:
            new_rating = RatingModel(
                rater_id=current_user.id,
                rated_user_id=user_id,
                rating=rating,
                comment=comment,
                transaction_type=transaction_type
            )
            db.session.add(new_rating)
        
        db.session.commit()
        
        # Пересчитать средний рейтинг
        user.get_average_rating()
        db.session.commit()
        
        flash('Рейтинг отправлен', 'success')
        return redirect(url_for('profile.view_profile', username=user.username))
    
    return render_template('profile/rate.html', user=user, existing_rating=existing_rating)

@bp.route('/profile/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Настройки профиля"""
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'change_password':
            old_password = request.form.get('old_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            if not current_user.check_password(old_password):
                flash('Старый пароль неверен', 'danger')
            elif new_password != confirm_password:
                flash('Новые пароли не совпадают', 'danger')
            elif len(new_password) < 6:
                flash('Пароль должен быть не менее 6 символов', 'danger')
            else:
                current_user.set_password(new_password)
                db.session.commit()
                flash('Пароль изменен', 'success')
        
        return redirect(url_for('profile.settings'))
    
    return render_template('profile/settings.html', user=current_user)
