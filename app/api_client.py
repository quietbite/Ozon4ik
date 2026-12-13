"""Единственное место, где интерфейс говорит с FastAPI. Моделей и файлов тут нет."""
import requests

BASE_URL = "http://127.0.0.1:8000"


class ApiError(Exception):
    """Ошибка с текстом, который можно показать пользователю как есть."""


def get(path, params=None, timeout=30):
    """GET-запрос к API. Возвращает JSON или бросает ApiError с понятным сообщением."""
    try:
        r = requests.get(BASE_URL + path, params=params, timeout=timeout)
    except requests.exceptions.ConnectionError:
        raise ApiError("Сервис недоступен. Запустите API: "
                       "python -m uvicorn service.main:app --reload")
    except requests.exceptions.Timeout:
        raise ApiError("Сервис не ответил за 30 секунд. Повторите запрос.")
    if r.status_code == 404:
        raise ApiError("Товар не найден.")
    if r.status_code != 200:
        raise ApiError(f"Ошибка сервиса (код {r.status_code}).")
    return r.json()