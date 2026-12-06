# Business rules

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from accounts.models import Role, User

from .models import LessonAssignment


class Conflict(APIException):
    status_code = 409
    default_detail = "Conflict"
    default_code = "conflict"

def find_overlap(user, starts_at, ends_at, exclude_lesson = None):
    # lt - less than, gt - greater than (ending at 10:00 and starting at 10:00 is not an overlap)
    qs = LessonAssignment.objects.select_related("lesson").filter(
        user=user, lesson__starts_at__lt=ends_at, lesson__ends_at__gt=starts_at
    )
    if exclude_lesson is not None:
        qs = qs.exclude(lesson = exclude_lesson)
    assignment = qs.first()
    return assignment.lesson if assignment else None

def check_lesson_times(starts_at, ends_at, lesson = None):
    if ends_at <= starts_at:
        raise ValidationError({"ends_at": "End must be later than start"})
    if lesson is not None:
        for assignment in lesson.assignments.select_related("user"):
            other = find_overlap(assignment.user, starts_at, ends_at, exclude_lesson=lesson)
            if other:
                raise Conflict(f"{assignment.user.full_name} is already assigned to '{other.title}' at that time")

def ensure_can_take(lesson, lecturer):
    if lecturer.role != Role.LECTURER or not lecturer.is_active:
        raise ValidationError({"lecturer": "Only active lecturers can be assigned."})
    User.objects.select_for_update().get(pk=lecturer.pk)
    if LessonAssignment.objects.filter(lesson = lesson, user = lecturer).exists():
        raise Conflict(f"{lecturer.full_name} is already assigned to this lesson.")
    other = find_overlap(lecturer, lesson.starts_at, lesson.ends_at, exclude_lesson=lesson)
    if other:
        raise Conflict(f"{lecturer.full_name} is already assigned to '{other.title}' at that time.")

@transaction.atomic
def assign_lecturers(lesson, lecturers):
    created = []
    for lecturer in lecturers:
        ensure_can_take(lesson, lecturer)
        created.append(LessonAssignment.objects.create(lesson=lesson, user = lecturer))
    return created

@transaction.atomic
def replace_lecturer(assignment, new_lecturer, reason):
    if assignment.status != LessonAssignment.Status.ASSIGNED:
        raise Conflict("Only assignments in state ASSIGNED can be replaced.")
    if not reason or not reason.strip():
        raise ValidationError({"reason": "A reason is required."})
    ensure_can_take(assignment.lesson, new_lecturer)
    assignment.replaced_from = assignment.user
    assignment.replacement_reason = reason.strip()
    assignment.user = new_lecturer
    assignment.save()
    return assignment

@transaction.atomic
def report_attendance(assignment, attendance):
    if attendance not in LessonAssignment.Attendance.values:
        raise ValidationError({"attendance": "Must be Present or Absent"})
    if assignment.status not in (LessonAssignment.Status.ASSIGNED, LessonAssignment.Status.REJECTED):
        raise Conflict("This report can no longer be changed.")
    if timezone.localtime(assignment.lesson.starts_at).date() > timezone.localdate():
        raise ValidationError({"attendance": "Attendance can only be reported for today or past lessons."})
    assignment.attendance = attendance
    assignment.status = LessonAssignment.Status.REPORTED
    assignment.reported_at = timezone.now()
    assignment.reviewed_by = None
    assignment.reviewed_at = None
    assignment.save()
    return assignment


def lecturer_stats(user):
    Status = LessonAssignment.Status
    Attendance = LessonAssignment.Attendance
    return LessonAssignment.objects.filter(user=user).aggregate(
        assigned=Count("id"),
        confirmed=Count("id", filter=Q(status=Status.CONFIRMED, attendance=Attendance.PRESENT)),
        absent=Count("id", filter=Q(status=Status.CONFIRMED, attendance=Attendance.ABSENT)),
        pending=Count("id", filter=Q(status=Status.REPORTED)),
    )


@transaction.atomic
def confirm_report(assignment, reviewer):
    if assignment.status != LessonAssignment.Status.REPORTED:
        raise Conflict("Only reported attendance can be confirmed.")
    assignment.status = LessonAssignment.Status.CONFIRMED
    assignment.reviewed_by = reviewer
    assignment.reviewed_at = timezone.now()
    assignment.review_comment = ""
    assignment.save()
    return assignment

@transaction.atomic
def reject_report(assignment, reviewer, comment):
    if not comment or not comment.strip():
        raise ValidationError({"comment": "A reason for rejection is required."})
    if assignment.status != LessonAssignment.Status.REPORTED:
        raise Conflict("Only reported attendance can be rejected.")
    assignment.status = LessonAssignment.Status.REJECTED
    assignment.reviewed_by = reviewer
    assignment.reviewed_at = timezone.now()
    assignment.review_comment = comment.strip()
    assignment.save()
    return assignment

