import copy
import sys
import tracemalloc
from datetime import datetime

from .models import Student, Laboratory, Submission
from .exceptions import ValidationError, NotFoundError, DuplicateError
from . import storage


class CourseTracker:
    def __init__(self):
        self.students: dict[str, Student] = {}
        self.laboratories: dict[str, Laboratory] = {}
        self.submissions: list[Submission] = []
        self._snapshot: "CourseTracker | None" = None

    # ---------- Итерация ----------
    def __iter__(self):
        return iter(self.students.values())

    def __len__(self):
        return len(self.students)

    def student_submissions(self, student_id):
        """Генератор попыток студента (независимый обход)."""
        self.get_student(student_id)
        for sub in self.submissions:
            if sub.student_id == student_id:
                yield sub

    def all_submissions(self):
        """Генератор всех попыток."""
        for sub in self.submissions:
            yield sub

    # ---------- Студенты ----------
    def add_student(self, student_id: str, full_name: str, group: str) -> Student:
        if student_id in self.students:
            raise DuplicateError(f"Студент {student_id} уже зарегистрирован")
        student = Student(student_id, full_name, group)
        self.students[student_id] = student
        return student

    def get_student(self, student_id: str) -> Student:
        if student_id not in self.students:
            raise NotFoundError(f"Студент {student_id} не найден")
        return self.students[student_id]

    def list_students(self, sort_by: str = "name") -> list[Student]:
        students = list(self.students.values())
        key = {
            "name": lambda s: s.full_name.lower(),
            "group": lambda s: s.group.lower(),
            "id": lambda s: s.student_id,
        }.get(sort_by, lambda s: s.full_name.lower())
        return sorted(students, key=key)

    def search_students(self, query: str) -> list[Student]:
        q = query.lower()
        return [s for s in self.students.values()
                if q in s.full_name.lower() or q in s.group.lower()
                or q in s.student_id.lower()]

    def deactivate_student(self, student_id: str) -> None:
        self.get_student(student_id).active = False

    def activate_student(self, student_id: str) -> None:
        self.get_student(student_id).active = True

    # ---------- Лабораторные ----------
    def add_laboratory(self, lab_id, title, max_score, deadline,
                       description="", tags=None) -> Laboratory:
        if lab_id in self.laboratories:
            raise DuplicateError(f"Работа {lab_id} уже существует")
        lab = Laboratory(lab_id, title, max_score, deadline,
                         description=description, tags=set(tags or []))
        self.laboratories[lab_id] = lab
        return lab

    def get_laboratory(self, lab_id: str) -> Laboratory:
        if lab_id not in self.laboratories:
            raise NotFoundError(f"Работа {lab_id} не найдена")
        return self.laboratories[lab_id]

    def search_laboratories(self, query: str) -> list[Laboratory]:
        q = query.lower()
        return [lab for lab in self.laboratories.values()
                if q in lab.title.lower() or q in lab.description.lower()
                or any(q in tag for tag in lab.tags)]

    # ---------- Попытки ----------
    def submit(self, student_id: str, lab_id: str, score: float,
               comment: str = "") -> Submission:
        student = self.get_student(student_id)
        if not student.active:
            raise ValidationError("Студент деактивирован")
        lab = self.get_laboratory(lab_id)
        if not (0 <= score <= lab.max_score):
            raise ValidationError(
                f"Результат должен быть в диапазоне 0..{lab.max_score}")
        attempt = sum(
            1 for s in self.submissions
            if s.student_id == student_id and s.laboratory_id == lab_id
        ) + 1
        sub = Submission(student_id, lab_id, attempt, score, comment=comment)
        self.submissions.append(sub)
        return sub

    def find_submission(self, student_id, lab_id, attempt) -> Submission:
        for s in self.submissions:
            if (s.student_id == student_id and s.laboratory_id == lab_id
                    and s.attempt == attempt):
                return s
        raise NotFoundError("Попытка не найдена")

    def accept_submission(self, student_id, lab_id, attempt) -> None:
        self.find_submission(student_id, lab_id, attempt).status = "accepted"

    def reject_submission(self, student_id, lab_id, attempt, reason="") -> None:
        sub = self.find_submission(student_id, lab_id, attempt)
        sub.status = "rejected"
        sub.comment = reason or sub.comment

    def history(self, student_id: str) -> list[Submission]:
        self.get_student(student_id)
        return [s for s in self.submissions if s.student_id == student_id]

    # ---------- Статистика ----------
    def best_score(self, student_id: str, lab_id: str | None = None) -> float:
        subs = [s for s in self.submissions if s.student_id == student_id
                and (lab_id is None or s.laboratory_id == lab_id)]
        return max((s.score for s in subs), default=0.0)

    def average_score(self, student_id: str, lab_id: str | None = None) -> float:
        subs = [s for s in self.submissions if s.student_id == student_id
                and (lab_id is None or s.laboratory_id == lab_id)]
        return sum(s.score for s in subs) / len(subs) if subs else 0.0

    def missing_labs(self, student_id: str) -> list[Laboratory]:
        self.get_student(student_id)
        done = {s.laboratory_id for s in self.submissions
                if s.student_id == student_id}
        return [lab for lab in self.laboratories.values()
                if lab.lab_id not in done]

    def rating(self) -> list[tuple[str, float]]:
        result = []
        for sid in self.students:
            total = sum(
                self.best_score(sid, lab_id)
                for lab_id in self.laboratories
            )
            result.append((sid, total))
        return sorted(result, key=lambda x: x[1], reverse=True)

    # ---------- Отчёты ----------
    def report_student(self, student_id: str) -> dict:
        student = self.get_student(student_id)
        subs = self.history(student_id)
        labs = self.laboratories
        accepted = [s for s in subs if s.status == "accepted"]
        done_labs = {s.laboratory_id for s in accepted}
        best = self.best_score(student_id)
        avg = self.average_score(student_id)
        return {
            "student": student,
            "attempts": len(subs),
            "accepted": len(accepted),
            "best_score": best,
            "average_score": avg,
            "done_labs": len(done_labs),
            "total_labs": len(labs),
            "missing": self.missing_labs(student_id),
        }

    def report_group(self) -> dict:
        students = sorted(self.students.values(), key=lambda s: s.full_name)
        lines = []
        for s in students:
            subs = [x for x in self.submissions if x.student_id == s.student_id]
            accepted = [x for x in subs if x.status == "accepted"]
            best = self.best_score(s.student_id)
            avg = self.average_score(s.student_id)
            lines.append({
                "student": s,
                "attempts": len(subs),
                "accepted": len(accepted),
                "best_score": best,
                "average_score": avg,
            })
        return {"students": lines}

    def report_lab(self, lab_id: str) -> dict:
        lab = self.get_laboratory(lab_id)
        subs = [s for s in self.submissions if s.laboratory_id == lab_id]
        scores = [s.score for s in subs]
        accepted = [s for s in subs if s.status == "accepted"]
        students_done = {s.student_id for s in accepted}
        return {
            "lab": lab,
            "attempts": len(subs),
            "unique_students": len(students_done),
            "accepted": len(accepted),
            "best_score": max(scores) if scores else 0.0,
            "average_score": (sum(scores) / len(scores)) if scores else 0.0,
        }

    def report_missing(self) -> dict:
        result = {}
        for sid, student in self.students.items():
            missing = self.missing_labs(sid)
            if missing:
                result[sid] = (student, missing)
        return result

    def top(self, n: int) -> list[tuple[str, float]]:
        rated = self.rating()
        if not rated:
            return []
        best = rated[0][1]
        leaders = [(sid, score) for sid, score in rated if score == best]
        return leaders[:n]

    # ---------- Снимки и undo ----------
    def snapshot(self) -> None:
        self._snapshot = copy.deepcopy(self)

    def restore(self) -> None:
        if self._snapshot is None:
            raise ValidationError("Нет сохранённого снимка")
        snap = self._snapshot
        self.students = copy.deepcopy(snap.students)
        self.laboratories = copy.deepcopy(snap.laboratories)
        self.submissions = copy.deepcopy(snap.submissions)

    def undo(self) -> None:
        if self._snapshot is None:
            raise ValidationError("Нет сохранённого снимка")
        snap = self._snapshot
        self.students = snap.students
        self.laboratories = snap.laboratories
        self.submissions = snap.submissions
        self._snapshot = None

    # ---------- Сохранение / загрузка ----------
    def save(self, path="data/state.json") -> None:
        storage.save_state_json(self, path)

    def load(self, path="data/state.json") -> None:
        storage.load_state_json(self, path)

    # ---------- Импорт / экспорт ----------
    def import_students(self, path: str):
        return storage.import_students_csv(self, path)

    def import_submissions(self, path: str):
        return storage.import_submissions_csv(self, path)

    def export_students_csv(self, path: str):
        storage.export_students_csv(self, path)

    def export_submissions_csv(self, path: str):
        storage.export_submissions_csv(self, path)

    def export_json(self, path: str):
        storage.save_state_json(self, path)

    # ---------- Память ----------
    def memory_info(self) -> dict:
        current, peak = tracemalloc.get_traced_memory()
        return {
            "students": len(self.students),
            "laboratories": len(self.laboratories),
            "submissions": len(self.submissions),
            "students_size": sys.getsizeof(self.students),
            "laboratories_size": sys.getsizeof(self.laboratories),
            "submissions_size": sys.getsizeof(self.submissions),
            "current": current,
            "peak": peak,
        }

    def report_as_list(self, student_id: str) -> list[str]:
        student = self.get_student(student_id)
        subs = self.history(student_id)
        lines = [f"{student.full_name}"]
        for s in subs:
            lines.append(f"  попытка #{s.attempt}: {s.score} ({s.status})")
        return lines

    def report_as_generator(self, student_id: str):
        student = self.get_student(student_id)
        yield f"{student.full_name}"
        for s in self.history(student_id):
            yield f"  попытка #{s.attempt}: {s.score} ({s.status})"
