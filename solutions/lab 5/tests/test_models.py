import pytest

from course_tracker.exceptions import ValidationError, DuplicateError, NotFoundError
from course_tracker.models import Student, Laboratory, Submission


def test_student_is_created():
    student = Student("s001", "Анна Смирнова", "P3120")

    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.group == "P3120"
    assert student.active is True


def test_student_rejects_empty_id():
    with pytest.raises(ValidationError):
        Student("", "Анна Смирнова", "P3120")


def test_student_rejects_id_with_space():
    with pytest.raises(ValidationError):
        Student("s 001", "Анна Смирнова", "P3120")


def test_student_rejects_empty_name():
    with pytest.raises(ValidationError):
        Student("s001", "", "P3120")


def test_student_rejects_whitespace_name():
    with pytest.raises(ValidationError):
        Student("s001", "   ", "P3120")


def test_laboratory_is_created():
    lab = Laboratory("lab_01", "Базовые типы", 100.0, tags=["python", "types"])

    assert lab.lab_id == "lab_01"
    assert lab.title == "Базовые типы"
    assert lab.max_score == 100.0
    assert lab.tags == {"python", "types"}


def test_laboratory_rejects_empty_title():
    with pytest.raises(ValidationError):
        Laboratory("lab_01", "", 100.0)


def test_laboratory_rejects_non_positive_max_score():
    with pytest.raises(ValidationError):
        Laboratory("lab_01", "Базовые типы", 0)


def test_laboratory_rejects_empty_tag():
    with pytest.raises(ValidationError):
        Laboratory("lab_01", "Базовые типы", 100.0, tags=["python", ""])


def test_laboratory_normalises_tags():
    lab = Laboratory("lab_01", "Базовые типы", 100.0, tags=["Python", "PYTHON", " types "])

    assert lab.tags == {"python", "types"}


def test_submission_is_created():
    sub = Submission("s001", "lab_01", 1, 87.5, comment="Первая попытка")

    assert sub.student_id == "s001"
    assert sub.score == 87.5
    assert sub.status == "submitted"


def test_submission_rejects_negative_score():
    with pytest.raises(ValidationError):
        Submission(student_id="s001", laboratory_id="lab_01", attempt=1, score=-5)


def test_submission_rejects_zero_attempt():
    with pytest.raises(ValidationError):
        Submission(student_id="s001", laboratory_id="lab_01", attempt=0, score=50)


def test_submission_rejects_bad_status():
    with pytest.raises(ValidationError):
        Submission(student_id="s001", laboratory_id="lab_01", attempt=1, score=50, status="unknown")


def test_str_and_repr():
    student = Student("s001", "Анна Смирнова", "P3120")
    assert "s001" in str(student)
    assert "Анна Смирнова" in str(student)
    assert "Student" in repr(student)

    lab = Laboratory("lab_01", "Базовые типы", 100.0, tags=["python"])
    assert "lab_01" in str(lab)

    sub = Submission("s001", "lab_01", 1, 87.5)
    assert "попытка #1" in str(sub)
