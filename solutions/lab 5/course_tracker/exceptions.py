class CourseTrackerError(Exception):
    """Базовое исключение приложения."""

class ValidationError(CourseTrackerError):
    """Нарушен инвариант (пустой id, результат вне диапазона и т.п.)."""

class NotFoundError(CourseTrackerError):
    """Студент/лаба/попытка не найдены."""

class DuplicateError(CourseTrackerError):
    """Повторная регистрация id."""
