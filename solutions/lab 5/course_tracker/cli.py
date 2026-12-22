import shlex
import tracemalloc

from .services import CourseTracker


HELP_TEXT = """CourseTracker 1.0
Команды:
  help                          - эта справка
  exit                          - сохранить и выйти
  save                          - сохранить состояние

  student add <id> "<имя>" <группа>
  student list [name|group|id]
  student show <id>
  student deactivate <id>
  student activate <id>
  student search <запрос>

  lab add <id> "<название>" <макс> <дата> [описание] [теги]
  lab list
  lab show <id>
  lab search <запрос>

  submit <id> <лаба> <балл> "<комментарий>"
  submission accept <id> <лаба> <попытка>
  submission reject <id> <лаба> <попытка> "<причина>"
  history <id>

  report student <id>
  report group
  report lab <лаба>
  report missing
  top <n>

  import students <файл.csv>
  import submissions <файл.csv>
  export json <файл.json>
  export csv <файл.csv>

  snapshot create
  snapshot restore
  undo

  memory
  memory profile
"""


def main():
    tracker = CourseTracker()
    try:
        tracker.load()
    except FileNotFoundError:
        pass
    except Exception as exc:
        print(f"Ошибка загрузки состояния: {exc}")

    print("CourseTracker 1.0")
    print("Введите help для просмотра команд.\n")

    tracemalloc.start()

    while True:
        try:
            line = input("course-tracker> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nРабота завершена.")
            break

        if not line:
            continue

        try:
            args = shlex.split(line)
            handle_command(tracker, args)
        except SystemExit:
            raise
        except Exception as exc:
            print(f"Ошибка: {exc}")


def handle_command(tracker, args):
    if not args:
        return
    command = args[0].lower()
    rest = args[1:]

    match command:
        case "help":
            print(HELP_TEXT)
        case "exit":
            tracker.save()
            print("Работа завершена.")
            raise SystemExit
        case "save":
            tracker.save()
            print("Данные сохранены.")
        case "student":
            handle_student(tracker, rest)
        case "lab":
            handle_lab(tracker, rest)
        case "submit":
            handle_submit(tracker, rest)
        case "submission":
            handle_submission(tracker, rest)
        case "history":
            handle_history(tracker, rest)
        case "report":
            handle_report(tracker, rest)
        case "top":
            handle_top(tracker, rest)
        case "import":
            handle_import(tracker, rest)
        case "export":
            handle_export(tracker, rest)
        case "snapshot":
            handle_snapshot(tracker, rest)
        case "undo":
            tracker.undo()
            print("Последнее изменение отменено.")
        case "memory":
            handle_memory(tracker, rest)
        case _:
            print(f"Неизвестная команда: {command}. Введите help.")


# ---------- студенты ----------

def handle_student(tracker, args):
    if not args:
        raise ValueError("Укажите подкоманду: add, list, show, deactivate, activate, search")
    sub = args[0].lower()
    match sub:
        case "add":
            tracker.snapshot()
            student_id, full_name, group = args[1], args[2], args[3]
            tracker.add_student(student_id, full_name, group)
            print(f"Студент {student_id} добавлен.")
        case "list":
            sort_by = args[1] if len(args) > 1 else "name"
            for s in tracker.list_students(sort_by):
                print(s)
        case "show":
            print(tracker.get_student(args[1]))
        case "deactivate":
            tracker.snapshot()
            tracker.deactivate_student(args[1])
            print(f"Студент {args[1]} деактивирован.")
        case "activate":
            tracker.snapshot()
            tracker.activate_student(args[1])
            print(f"Студент {args[1]} активирован.")
        case "search":
            for s in tracker.search_students(args[1]):
                print(s)
        case _:
            raise ValueError(f"Неизвестная подкоманда student: {sub}")


# ---------- лабораторные ----------

def handle_lab(tracker, args):
    if not args:
        raise ValueError("Укажите подкоманду: add, list, show, search")
    sub = args[0].lower()
    match sub:
        case "add":
            tracker.snapshot()
            # lab add <id> "<название>" <макс> <дата> [описание] [теги]
            lab_id, title = args[1], args[2]
            max_score = float(args[3])
            deadline = args[4]
            description = args[5] if len(args) > 5 else ""
            tags = args[6].split(",") if len(args) > 6 else []
            tracker.add_laboratory(lab_id, title, max_score, deadline,
                                   description=description, tags=tags)
            print(f"Лабораторная работа {lab_id} добавлена.")
        case "list":
            for l in tracker.laboratories.values():
                print(l)
        case "show":
            print(tracker.get_laboratory(args[1]))
        case "search":
            for l in tracker.search_laboratories(args[1]):
                print(l)
        case _:
            raise ValueError(f"Неизвестная подкоманда lab: {sub}")


# ---------- попытки ----------

def handle_submit(tracker, rest):
    tracker.snapshot()
    if len(rest) < 4:
        raise ValueError("submit <id> <лаба> <балл> \"<комментарий>\"")
    student_id, lab_id = rest[0], rest[1]
    score = float(rest[2])
    comment = rest[3] if len(rest) > 3 else ""
    sub = tracker.submit(student_id, lab_id, score, comment)
    print(f"Сохранена попытка № {sub.attempt}.")


def handle_submission(tracker, rest):
    if not rest:
        raise ValueError("submission accept|reject <id> <лаба> <попытка> [причина]")
    action = rest[0].lower()
    student_id, lab_id = rest[1], rest[2]
    attempt = int(rest[3])
    if action == "accept":
        tracker.snapshot()
        tracker.accept_submission(student_id, lab_id, attempt)
        print("Попытка принята.")
    elif action == "reject":
        tracker.snapshot()
        reason = rest[4] if len(rest) > 4 else ""
        tracker.reject_submission(student_id, lab_id, attempt, reason)
        print("Попытка отклонена.")
    else:
        raise ValueError("Используйте: submission accept|reject ...")


def handle_history(tracker, rest):
    for s in tracker.history(rest[0]):
        print(s)


# ---------- отчёты ----------

def handle_report(tracker, rest):
    if not rest:
        raise ValueError("report student|group|lab|missing")
    kind = rest[0].lower()
    if kind == "student":
        data = tracker.report_student(rest[1])
        student = data["student"]
        print(student.full_name)
        print(f"Выполнено работ: {data['done_labs']}/{data['total_labs']}")
        print(f"Попыток: {data['attempts']}")
        print(f"Лучший результат: {data['best_score']:.2f}")
        print(f"Средний результат: {data['average_score']:.2f}")
        if data["missing"]:
            ids = ", ".join(l.lab_id for l in data["missing"])
            print(f"Несдано: {ids}")
    elif kind == "group":
        data = tracker.report_group()
        for item in data["students"]:
            s = item["student"]
            print(f"{s.student_id} {s.full_name} ({s.group}): "
                  f"попыток {item['attempts']}, принято {item['accepted']}, "
                  f"лучший {item['best_score']:.2f}, средний {item['average_score']:.2f}")
    elif kind == "lab":
        data = tracker.report_lab(rest[1])
        lab = data["lab"]
        print(f"{lab.lab_id} | {lab.title}")
        print(f"Попыток: {data['attempts']}, студентов с accepted: {data['unique_students']}")
        print(f"Лучший: {data['best_score']:.2f}, средний: {data['average_score']:.2f}")
    elif kind == "missing":
        data = tracker.report_missing()
        for sid, (student, labs) in data.items():
            ids = ", ".join(l.lab_id for l in labs)
            print(f"{sid} {student.full_name}: не сдано {ids}")
    else:
        raise ValueError(f"Неизвестный отчёт: {kind}")


def handle_top(tracker, rest):
    n = int(rest[0]) if rest else 5
    leaders = tracker.top(n)
    if not leaders:
        print("Нет данных.")
        return
    best = leaders[0][1]
    print(f"Лидеры (результат {best:.2f}):")
    for sid, score in leaders:
        student = tracker.get_student(sid)
        print(f"  {sid} {student.full_name} - {score:.2f}")


# ---------- импорт / экспорт ----------

def handle_import(tracker, rest):
    if not rest:
        raise ValueError("import students|submissions <файл>")
    kind = rest[0].lower()
    path = rest[1]
    if kind == "students":
        accepted, rejected = tracker.import_students(path)
    elif kind == "submissions":
        accepted, rejected = tracker.import_submissions(path)
    else:
        raise ValueError("Используйте: import students|submissions <файл>")
    print(f"Принято: {accepted}, отклонено: {len(rejected)}")
    for row_num, reason in rejected:
        print(f"  строка {row_num}: {reason}")


def handle_export(tracker, rest):
    if not rest:
        raise ValueError("export json|csv <файл>")
    kind = rest[0].lower()
    path = rest[1]
    if kind == "json":
        tracker.export_json(path)
    elif kind == "csv":
        tracker.export_students_csv(path)
        tracker.export_submissions_csv(path)
    else:
        raise ValueError("Используйте: export json|csv <файл>")
    print(f"Экспорт в {path} выполнен.")


# ---------- снимки ----------

def handle_snapshot(tracker, rest):
    if not rest:
        raise ValueError("snapshot create|restore")
    action = rest[0].lower()
    if action == "create":
        tracker.snapshot()
        print("Снимок создан.")
    elif action == "restore":
        tracker.restore()
        print("Состояние восстановлено из снимка.")
    else:
        raise ValueError("Используйте: snapshot create|restore")


# ---------- память ----------

def handle_memory(tracker, rest):
    info = tracker.memory_info()
    print(f"Студенты: {info['students']}")
    print(f"Работы: {info['laboratories']}")
    print(f"Попытки: {info['submissions']}")
    print(f"Размер коллекции студентов: {info['students_size']} байт")
    print(f"Размер коллекции работ: {info['laboratories_size']} байт")
    print(f"Размер коллекции попыток: {info['submissions_size']} байт")
    print(f"Текущая память (tracemalloc): {info['current']} байт")
    print(f"Пиковая память (tracemalloc): {info['peak']} байт")
    if rest and rest[0] == "profile":
        handle_memory_profile(tracker)


def handle_memory_profile(tracker):
    tracemalloc.start()
    student_id = next(iter(tracker.students)) if tracker.students else None
    if student_id:
        _ = list(tracker.report_as_list(student_id))
    current_list, peak_list = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tracemalloc.start()
    if student_id:
        _ = list(tracker.report_as_generator(student_id))
    current_gen, peak_gen = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print("Сравнение памяти отчёта:")
    print(f"  список:   текущая {current_list}, пиковая {peak_list}")
    print(f"  генератор: текущая {current_gen}, пиковая {peak_gen}")
