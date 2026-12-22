# Отчёт по лабораторной работе № 5. CourseTracker

## 1. Диаграмма классов

```text
CourseTrackerError
├── ValidationError      # нарушение инварианта модели
├── NotFoundError        # объект не найден
├── DuplicateError       # повторный идентификатор
└── StorageError         # ошибка чтения/записи хранилища

Student
- student_id: str
- full_name: str
- group: str
- registered_at: date
- active: bool
+ __post_init__()        # валидация инвариантов
+ __str__(), __repr__()

Laboratory
- lab_id: str
- title: str
- max_score: float
- deadline: date | None
- description: str
- tags: set[str]
+ __post_init__()        # валидация инвариантов, нормализация тегов

Submission
- student_id: str
- laboratory_id: str
- attempt: int
- score: float
- created_at: datetime
- comment: str
- status: str            # submitted | accepted | rejected
+ __post_init__()        # валидация

CourseTracker
- students: dict[str, Student]
- laboratories: dict[str, Laboratory]
- submissions: list[Submission]
- _snapshot: CourseTracker | None
+ add_student/get_student/list_students/search_students
+ deactivate_student/activate_student
+ add_laboratory/get_laboratory/search_laboratories
+ submit/find_submission/accept_submission/reject_submission/history
+ best_score/average_score/missing_labs/rating
+ report_student/report_group/report_lab/report_missing/top
+ snapshot/restore/undo
+ save/load
+ import_students/import_submissions/export_json/export_csv
+ memory_info/report_as_list/report_as_generator
+ __iter__/__len__       # итерируемый объект
+ student_submissions/all_submissions  # генераторы
```

## 2. Диаграмма зависимостей модулей

```text
cli.py      -> services.py -> models.py
              services.py -> storage.py
              services.py -> exceptions.py
              models.py   -> exceptions.py
              storage.py  -> exceptions.py
tests/      -> services.py, models.py, exceptions.py
__main__.py -> cli.py
```

Зависимости направлены сверху вниз: CLI знает только о сервисе, сервис — о
моделях и хранилище, модели и хранилище — об исключениях. Циклических
зависимостей нет.

## 3. Обоснование коллекций

| Сущность | Коллекция | Обоснование |
|----------|-----------|-------------|
| студенты | `dict[str, Student]` | быстрый поиск по id O(1), защита от дубликатов ключа |
| работы | `dict[str, Laboratory]` | поиск по id O(1), уникальность идентификатора работы |
| попытки | `list[Submission]` | порядок сохранения важен, допускаются несколько попыток одной пары |
| теги | `set[str]` | уникальность, нормализация, быстрая проверка вхождения |

## 4. Псевдокод и сложность алгоритмов

### Алгоритм 1. Регистрация попытки (submit)

```
submit(student_id, lab_id, score, comment):
    student = students[student_id]          # O(1), NotFoundError если нет
    если не student.active: raise ValidationError
    lab = laboratories[lab_id]              # O(1), NotFoundError если нет
    если score < 0 или score > lab.max_score: raise ValidationError
    attempt = 1 + количество записей submissions где student_id и lab_id совпадают  # O(n)
    создать Submission(...)
    submissions.append(...)                  # O(1)
```

Сложность: O(n) по числу попыток из-за подсчёта номера попытки, O(1) по
студентам и работам thanks к словарям.

### Алгоритм 2. Рейтинг студентов (rating)

```
rating():
    результат = []
    для каждого student_id в students:
        сумма = 0
        для каждого lab_id в laboratories:
            сумма += best_score(student_id, lab_id)   # O(m) где m = попыток студента
        результат.append((student_id, сумма))
    отсортировать результат по убыванию суммы          # O(s log s)
    вернуть результат
```

Сложность: O(s * l * m + s log s), где s — число студентов, l — число работ,
m — число попыток.

## 5. Схема ссылок текущего состояния и снимка

Текущее состояние:
```
CourseTracker
├── students  -> dict -> Student объекты
├── laboratories -> dict -> Laboratory объекты (внутри set тегов)
└── submissions -> list -> Submission объекты
```

Снимок (`snapshot` / `undo`) создаётся через `copy.deepcopy(self)`, поэтому
получается независимая копия: все словари, списки, множества и объекты
клонируются. Изменения текущего состояния после снимка не затрагивают снимок и
наоборот. `restore` тоже копирует данные из снимка глубоко, не разделяя
ссылок с текущим состоянием.

## 6. Сравнение памяти списка и генератора

В команде `memory profile` отчёт студента формируется двумя способами:
`report_as_list` (строит полный список строк в памяти) и
`report_as_generator` (отдаёт строки по одной). Измерения через `tracemalloc`
показывают, что у генератора пиковая память не растёт пропорционально числу
попыток, в то время как у списка память выделяется под весь результат сразу.
Для больших объёмов данных генератор потребляет существенно меньше памяти.

## 7. Иерархия исключений

- `CourseTrackerError(Exception)` — базовое исключение приложения.
- `ValidationError(CourseTrackerError)` — нарушен инвариант (пустой id, неверный
  балл, пустой тег и т.п.).
- `NotFoundError(CourseTrackerError)` — студент/работа/попытка не найдены.
- `DuplicateError(CourseTrackerError)` — повторная регистрация идентификатора.
- `StorageError(CourseTrackerError)` — ошибка чтения/записи хранилища.

Все исключения перехватываются в цикле CLI и выводятся пользователю
без аварийного завершения.

## 8. Атомарное сохранение и транзакция

Сохранение (`save`) записывает JSON во временный файл в той же директории, а
затем заменяет целевой файл через `os.replace()` — операция атомарна на уровне
файловой системы, поэтому при ошибке записи целевой файл не оказывается
повреждённым (неполная транзакция).

Отмена изменений (`undo`) восстанавливает состояние из глубокой копии
снимка, сделанной перед изменяющей командой. Если снимка нет — ошибка
`ValidationError`.

## 9. Таблица тестовых сценариев

| № | Сценарий | Файл | Ожидаемый результат |
|---|----------|------|---------------------|
| 1 | Создание корректного студента | test_models.py | объект с полями, активен |
| 2 | Студент с пустым id | test_models.py | ValidationError |
| 3 | Студент с id с пробелом | test_models.py | ValidationError |
| 4 | Студент с пустым/пробельным именем | test_models.py | ValidationError |
| 5 | Повторная регистрация id | test_services.py | DuplicateError |
| 6 | Создание лабораторной работы | test_models.py | объект с тегами |
| 7 | Лаба с неположительным max_score | test_models.py | ValidationError |
| 8 | Лаба с пустым тегом | test_models.py | ValidationError |
| 9 | Балл вне диапазона (сервис) | test_services.py | ValidationError |
| 10 | Несколько попыток, номер попытки | test_services.py | 1, 2, ... |
| 11 | Лучший и средний балл студента | test_services.py | корректные значения |
| 12 | Средний балл без попыток | test_services.py | 0.0 |
| 13 | Список несданных работ | test_services.py | только не сданные |
| 14 | Рейтинг упорядочен | test_services.py | по убыванию |
| 15 | accept/reject попытки | test_services.py | статус меняется |
| 16 | История попыток студента | test_services.py | список попыток |
| 17 | Генератор независимого обхода | test_services.py | два генератора работают |
| 18 | undo восстанавливает снимок | test_services.py | состояние откатывается |
| 19 | undo без снимка | test_services.py | ValidationError |

## 10. Два найденных и исправленных дефекта

1. **Порядок полей `Laboratory`.** В dataclasse `description` шел перед
   `max_score`, поэтому позиционный вызов `Laboratory(id, title, 100, date)`
   попадал в `description` и падал с `AttributeError: 'float' object has no
   attribute 'strip'`. Исправлено: поля переставлены (`max_score` перед
   `deadline`/`description`), в сервисе используются именованные аргументы.

2. **Валидация пустых тегов.** Пустой тег фильтровался из множества
   неявно, поэтому `Laboratory(..., tags=["python", ""])` не вызывал
   `ValidationError`, хотя инвариант требует отмены. Исправлено: в
   `__post_init__` каждая метка проверяется на пустоту до добавления в
   очищенное множество.

## 11. Вывод

В приложении применены темы всех разделов курса: типы данных и ссылочная
модель (dataclasses, dict/list/set), алгоритмы и сложность (поиск, сортировка,
рейтинг), итераторы и генераторы (`__iter__`, `student_submissions`),
объектная модель (инкапсуляция инвариантов, `__str__`/`__repr__`),
исключения (иерархия, валидация), файлы (JSON, CSV, атомарная запись),
тестирование (pytest, 36 тестов) и организация проекта (многофайловая
структура, CLI отделен от сервисного слоя).
