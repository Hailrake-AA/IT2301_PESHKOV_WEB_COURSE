from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Announcement
from app.models.announcement import Announcement as AnnouncementModel
from app.models.user import User
from datetime import datetime

bp = Blueprint('api', __name__, url_prefix='/api')

# Публичные API endpoints

@bp.route('/announcements', methods=['GET'])
def get_announcements():
    """Получить список объявлений (API)"""
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category_id', type=int)
    search = request.args.get('search', '')
    
    query = AnnouncementModel.query.filter_by(status='active')
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if search:
        query = query.filter(
            (AnnouncementModel.title.ilike(f'%{search}%')) |
            (AnnouncementModel.description.ilike(f'%{search}%'))
        )
    
    from config import Config
    pagination = query.paginate(page=page, per_page=Config.ITEMS_PER_PAGE, error_out=False)
    
    return jsonify({
        'announcements': [ann.to_dict() for ann in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    })

@bp.route('/announcement/<int:id>', methods=['GET'])
def get_announcement(id):
    """Получить объявление (API)"""
    announcement = AnnouncementModel.query.get_or_404(id)
    
    if announcement.status != 'active':
        return jsonify({'error': 'Объявление недоступно'}), 404
    
    return jsonify(announcement.to_dict())

@bp.route('/user/<username>', methods=['GET'])
def get_user(username):
    """Получить информацию о пользователе (API)"""
    user = User.query.filter_by(username=username).first_or_404()
    
    return jsonify({
        'id': user.id,
        'username': user.username,
        'full_name': user.full_name,
        'city': user.city,
        'average_rating': user.average_rating,
        'total_reviews': user.total_reviews,
        'announcements_count': user.announcements.count()
    })

# Вспомогательные методы для моделей

def add_to_dict_methods():
    """Добавить методы to_dict() к моделям"""
    AnnouncementModel.to_dict = lambda self: {
        'id': self.id,
        'title': self.title,
        'description': self.description[:100] + '...' if len(self.description) > 100 else self.description,
        'price': self.price,
        'city': self.city,
        'category': self.category.name if self.category else None,
        'author': {
            'id': self.author.id,
            'username': self.author.username,
            'rating': self.author.average_rating
        },
        'views': self.views_count,
        'created_at': self.created_at.isoformat(),
        'latitude': self.latitude,
        'longitude': self.longitude
    }

add_to_dict_methods()
