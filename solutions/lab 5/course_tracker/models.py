from dataclasses import dataclass, field
from datetime import date, datetime
from .exceptions import ValidationError


@dataclass
class Student:
    student_id: str
    full_name: str
    group: str
    registered_at: date = field(default_factory=date.today)
    active: bool = True

    def __post_init__(self):
        if not self.student_id or " " in self.student_id:
            raise ValidationError("идентификатор не пустой и без пробелов")
        if not self.full_name or not self.full_name.strip():
            raise ValidationError("полное имя не пустое")
        self.student_id = self.student_id.strip()
        self.full_name = self.full_name.strip()
        self.group = self.group.strip() if self.group else ""

    def __str__(self):
        status = "активен" if self.active else "деактивирован"
        return f"{self.student_id} | {self.full_name} | {self.group} | {status}"

    def __repr__(self):
        return f"Student({self.student_id!r}, {self.full_name!r}, {self.group!r})"


@dataclass
class Laboratory:
    lab_id: str
    title: str
    max_score: float = 100.0
    deadline: date | None = None
    description: str = ""
    tags: set[str] = field(default_factory=set)

    def __post_init__(self):
        if not self.lab_id or " " in self.lab_id:
            raise ValidationError("идентификатор работы не пустой и без пробелов")
        if not self.title or not self.title.strip():
            raise ValidationError("название не пустое")
        if self.max_score <= 0:
            raise ValidationError("максимальный результат положительный")
        cleaned = set()
        for tag in self.tags:
            if not tag or not tag.strip():
                raise ValidationError("теги не пустые")
            cleaned.add(tag.strip().lower())
        self.lab_id = self.lab_id.strip()
        self.title = self.title.strip()
        self.description = self.description.strip()
        self.tags = cleaned

    def __str__(self):
        tags = ", ".join(sorted(self.tags)) if self.tags else "-"
        return f"{self.lab_id} | {self.title} | макс: {self.max_score} | теги: {tags}"

    def __repr__(self):
        return f"Laboratory({self.lab_id!r}, {self.title!r}, {self.max_score!r})"


@dataclass
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    created_at: datetime = field(default_factory=datetime.now)
    comment: str = ""
    status: str = "submitted"

    def __post_init__(self):
        if self.attempt <= 0:
            raise ValidationError("номер попытки положительный")
        if self.score < 0:
            raise ValidationError("результат не отрицательный")
        if self.status not in {"submitted", "accepted", "rejected"}:
            raise ValidationError("недопустимый статус")
        self.student_id = self.student_id.strip()
        self.laboratory_id = self.laboratory_id.strip()
        self.comment = self.comment.strip()

    def __str__(self):
        return (f"попытка #{self.attempt} | студент {self.student_id} | "
                f"работа {self.laboratory_id} | {self.score} | {self.status}")

    def __repr__(self):
        return (f"Submission({self.student_id!r}, {self.laboratory_id!r}, "
                f"{self.attempt}, {self.score!r})")
