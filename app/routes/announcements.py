from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Announcement, Category, Message
from app.models.announcement import Announcement as AnnouncementModel, Category as CategoryModel
from app.models.moderation import ModerationFlag
from app.utils.file_handler import save_upload_file
from datetime import datetime
import json

bp = Blueprint('announcements', __name__)

DEFAULT_CATEGORIES = [
    {'name': 'Электроника', 'slug': 'electronics'},
    {'name': 'Мебель', 'slug': 'furniture'},
    {'name': 'Одежда', 'slug': 'clothing'},
    {'name': 'Книги', 'slug': 'books'},
    {'name': 'Спорт', 'slug': 'sports'},
    {'name': 'Услуги', 'slug': 'services'},
    {'name': 'Другое', 'slug': 'other'},
]


def get_or_create_categories():
    categories = CategoryModel.query.all()
    if not categories:
        for cat_data in DEFAULT_CATEGORIES:
            if not CategoryModel.query.filter_by(slug=cat_data['slug']).first():
                db.session.add(CategoryModel(name=cat_data['name'], slug=cat_data['slug']))
        db.session.commit()
        categories = CategoryModel.query.all()
    return categories

@bp.route('/')
@bp.route('/index')
def index():
    """Главная страница со списком объявлений"""
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('q', '')
    category_id = request.args.get('category', None, type=int)
    city = request.args.get('city', '')
    price_min = request.args.get('price_min', None, type=float)
    price_max = request.args.get('price_max', None, type=float)
    is_exchange = request.args.get('exchange', None, type=bool)
    radius = request.args.get('radius', 100, type=int)  # км
    
    # Базовый запрос
    query = AnnouncementModel.query.filter_by(status='active')
    
    # Фильтр по поиску
    if search_query:
        query = query.filter(
            (AnnouncementModel.title.ilike(f'%{search_query}%')) |
            (AnnouncementModel.description.ilike(f'%{search_query}%'))
        )
    
    # Фильтр по категории
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    # Фильтр по городу
    if city:
        query = query.filter_by(city=city)
    
    # Фильтр по цене
    if price_min is not None:
        query = query.filter(AnnouncementModel.price >= price_min)
    if price_max is not None:
        query = query.filter(AnnouncementModel.price <= price_max)
    
    # Фильтр по типу (обмен/продажа)
    if is_exchange is not None:
        query = query.filter_by(is_exchange=is_exchange)
    
    # Геофильтрация
    if current_user.is_authenticated and current_user.latitude and current_user.longitude:
        from geopy.distance import geodesic
        
        user_coords = (current_user.latitude, current_user.longitude)
        announcements = query.all()
        
        # Фильтрация по расстоянию
        filtered_announcements = []
        for ann in announcements:
            if ann.latitude and ann.longitude:
                ann_coords = (ann.latitude, ann.longitude)
                distance = geodesic(user_coords, ann_coords).kilometers
                if distance <= radius:
                    filtered_announcements.append(ann)
        
        # Сортировка
        sort_by = request.args.get('sort', 'recent')
        if sort_by == 'recent':
            filtered_announcements.sort(key=lambda x: x.created_at, reverse=True)
        elif sort_by == 'popular':
            filtered_announcements.sort(key=lambda x: x.views_count, reverse=True)
        elif sort_by == 'price_low':
            filtered_announcements.sort(key=lambda x: x.price or float('inf'))
        elif sort_by == 'price_high':
            filtered_announcements.sort(key=lambda x: x.price or 0, reverse=True)
        
        # Пагинация вручную
        from config import Config
        items_per_page = Config.ITEMS_PER_PAGE
        total = len(filtered_announcements)
        start = (page - 1) * items_per_page
        announcements = filtered_announcements[start:start + items_per_page]
        
        from flask import Pagination
        pagination = type('obj', (object,), {
            'total': total,
            'pages': (total + items_per_page - 1) // items_per_page,
            'per_page': items_per_page,
            'page': page,
            'has_next': page * items_per_page < total,
            'has_prev': page > 1
        })()
    else:
        # Сортировка
        sort_by = request.args.get('sort', 'recent')
        if sort_by == 'popular':
            query = query.order_by(AnnouncementModel.views_count.desc())
        elif sort_by == 'price_low':
            query = query.order_by(AnnouncementModel.price)
        elif sort_by == 'price_high':
            query = query.order_by(AnnouncementModel.price.desc())
        else:
            query = query.order_by(AnnouncementModel.created_at.desc())
        
        from config import Config
        pagination = query.paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)
        announcements = pagination.items
    
    categories = get_or_create_categories()
    
    return render_template('announcements/index.html',
                         announcements=announcements,
                         pagination=pagination,
                         categories=categories,
                         search_query=search_query)

@bp.route('/announcement/<int:id>', methods=['GET'])
def view(id):
    """Просмотр объявления"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    if announcement.status != 'active' and (not current_user.is_authenticated or 
                                           announcement.author_id != current_user.id):
        flash('Это объявление недоступно', 'warning')
        return redirect(url_for('announcements.index'))
    
    # Увеличить счетчик просмотров
    announcement.increment_views()
    db.session.commit()
    
    # Получить сообщения об этом объявлении
    messages = Message.query.filter_by(announcement_id=id).all() if current_user.is_authenticated else []
    
    # Получить флаги модерации
    flags = ModerationFlag.query.filter_by(announcement_id=id).all()
    
    return render_template('announcements/view.html',
                         announcement=announcement,
                         messages=messages,
                         flags=flags)

@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    """Создание нового объявления"""
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category_id = request.form.get('category_id', type=int)
        price = request.form.get('price', type=float)
        ad_type = request.form.get('type', 'sale')
        is_exchange = ad_type == 'exchange'
        exchange_description = request.form.get('exchange_description') if is_exchange else None
        
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        city = request.form.get('city')
        address = request.form.get('address')
        
        # Загрузка основного изображения
        main_image = None
        if 'image' in request.files and request.files['image'].filename:
            main_image = save_upload_file(request.files['image'], folder='announcements')
        
        # Загрузка дополнительных изображений
        images = request.files.getlist('images') if 'images' in request.files else []
        saved_images = []
        if main_image:
            saved_images.append(main_image)
        for image in images:
            saved_path = save_upload_file(image, folder='announcements')
            if saved_path:
                saved_images.append(saved_path)
        
        # Валидация
        if not title or not description or not category_id:
            flash('Заполните обязательные поля', 'danger')
            return redirect(url_for('announcements.create'))
        
        if not is_exchange and not price:
            flash('Укажите цену или отметьте как предложение обмена', 'danger')
            return redirect(url_for('announcements.create'))
        
        if not latitude or not longitude or not city:
            flash('Укажите местоположение', 'danger')
            return redirect(url_for('announcements.create'))
        
        # Создание объявления
        announcement = AnnouncementModel(
            title=title,
            description=description,
            category_id=category_id,
            price=price if not is_exchange else None,
            is_exchange=is_exchange,
            exchange_description=exchange_description,
            author_id=current_user.id,
            latitude=latitude,
            longitude=longitude,
            city=city,
            address=address,
            main_image=main_image
        )

        if saved_images:
            announcement.set_images_list(saved_images)
        
        db.session.add(announcement)
        db.session.commit()
        
        flash('Объявление успешно создано!', 'success')
        return redirect(url_for('announcements.view', id=announcement.id))
    
    categories = get_or_create_categories()
    return render_template('announcements/create.html', categories=categories)

@bp.route('/announcement/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    """Редактирование объявления"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    if announcement.author_id != current_user.id:
        flash('У вас нет прав на редактирование этого объявления', 'danger')
        return redirect(url_for('announcements.view', id=id))
    
    if request.method == 'POST':
        announcement.title = request.form.get('title')
        announcement.description = request.form.get('description')
        announcement.category_id = request.form.get('category_id', type=int)
        announcement.price = request.form.get('price', type=float)
        announcement.is_exchange = request.form.get('is_exchange', type=bool)
        announcement.exchange_description = request.form.get('exchange_description')
        
        announcement.latitude = request.form.get('latitude', type=float)
        announcement.longitude = request.form.get('longitude', type=float)
        announcement.city = request.form.get('city')
        announcement.address = request.form.get('address')
        
        db.session.commit()
        flash('Объявление обновлено', 'success')
        return redirect(url_for('announcements.view', id=id))
    
    categories = get_or_create_categories()
    return render_template('announcements/edit.html', announcement=announcement, categories=categories)

@bp.route('/announcement/<int:id>/close', methods=['POST'])
@login_required
def close_announcement(id):
    """Закрыть объявление (пометить как проданное)"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    if announcement.author_id != current_user.id:
        flash('У вас нет прав на закрытие этого объявления', 'danger')
        return redirect(url_for('announcements.view', id=id))
    
    announcement.mark_as_sold()
    
    db.session.commit()
    
    flash('Объявление закрыто (товар продан)!', 'success')
    return redirect(url_for('announcements.view', id=id))

@bp.route('/announcement/<int:id>/reopen', methods=['POST'])
@login_required
def reopen_announcement(id):
    """Переоткрыть объявление"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    if announcement.author_id != current_user.id:
        flash('У вас нет прав на переоткрытие этого объявления', 'danger')
        return redirect(url_for('announcements.view', id=id))
    
    announcement.status = 'active'
    db.session.commit()
    
    flash('Объявление переоткрыто', 'success')
    return redirect(url_for('announcements.view', id=id))

@bp.route('/announcement/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    """Удаление объявления"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    if announcement.author_id != current_user.id:
        flash('У вас нет прав на удаление этого объявления', 'danger')
        return redirect(url_for('announcements.view', id=id))
    
    db.session.delete(announcement)
    db.session.commit()
    
    flash('Объявление удалено', 'success')
    return redirect(url_for('announcements.index'))
