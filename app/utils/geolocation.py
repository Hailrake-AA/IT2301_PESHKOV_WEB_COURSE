"""
Утилиты для геолокации
"""
from geopy.geocoders import Nominatim
from geopy.distance import geodesic

def get_coordinates_from_address(address, city):
    """Получить координаты по адресу"""
    try:
        geolocator = Nominatim(user_agent="marketplace_app")
        full_address = f"{address}, {city}"
        location = geolocator.geocode(full_address)
        
        if location:
            return location.latitude, location.longitude
        return None, None
    except Exception as e:
        print(f"Ошибка геокодирования: {e}")
        return None, None

def get_address_from_coordinates(latitude, longitude):
    """Получить адрес по координатам"""
    try:
        geolocator = Nominatim(user_agent="marketplace_app")
        location = geolocator.reverse(f"{latitude}, {longitude}")
        return str(location.address)
    except Exception as e:
        print(f"Ошибка обратного геокодирования: {e}")
        return None

def calculate_distance(lat1, lon1, lat2, lon2):
    """Рассчитать расстояние между двумя точками (в км)"""
    try:
        return geodesic((lat1, lon1), (lat2, lon2)).kilometers
    except Exception as e:
        print(f"Ошибка расчета расстояния: {e}")
        return None
