from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from accounts.models import Role, User

from . import ics, services
from .models import Lesson, LessonAssignment, Program


def at(day_offset, hour):
    """Local time `day_offset` days from today at the given hour."""
    now = timezone.localtime().replace(hour=hour, minute=0, second=0, microsecond=0)
    return now + timedelta(days=day_offset)


class SchedulingTestCase(TestCase):
    def setUp(self):
        self.coordinator = User.objects.create_user(
            email="koordinator@test.si", password="x", full_name="Koordinator", role=Role.COORDINATOR
        )
        self.lecturer = User.objects.create_user(
            email="predavatelj@test.si", password="x", full_name="Predavatelj", role=Role.LECTURER
        )
        self.program = Program.objects.create(title="Program A", coordinator=self.coordinator)

    def lesson(self, title, starts_at, minutes=60):
        return Lesson.objects.create(
            program=self.program, title=title, starts_at=starts_at, ends_at=starts_at + timedelta(minutes=minutes)
        )

    def assignment(self, starts_at):
        return LessonAssignment.objects.create(lesson=self.lesson("Lekcija", starts_at), user=self.lecturer)


class AssignLecturerTests(SchedulingTestCase):
    def test_same_lecturer_cannot_be_assigned_twice(self):
        lesson = self.lesson("Uvod", at(1, 9))
        services.assign_lecturers(lesson, [self.lecturer])
        with self.assertRaises(services.Conflict):
            services.assign_lecturers(lesson, [self.lecturer])

    def test_overlapping_lesson_is_rejected(self):
        first = self.lesson("Prva", at(1, 9), minutes=90)
        second = self.lesson("Druga", at(1, 10))
        services.assign_lecturers(first, [self.lecturer])
        with self.assertRaises(services.Conflict):
            services.assign_lecturers(second, [self.lecturer])

    def test_lessons_that_only_touch_do_not_overlap(self):
        first = self.lesson("Prva", at(1, 9), minutes=60)  # 9:00 - 10:00
        second = self.lesson("Druga", at(1, 10))  # 10:00 - 11:00
        services.assign_lecturers(first, [self.lecturer])
        services.assign_lecturers(second, [self.lecturer])
        self.assertEqual(LessonAssignment.objects.filter(user=self.lecturer).count(), 2)


class AttendanceTests(SchedulingTestCase):
    def test_cannot_report_future_lesson(self):
        with self.assertRaises(ValidationError):
            services.report_attendance(self.assignment(at(2, 9)), "PRESENT")

    def test_reported_attendance_cannot_be_changed(self):
        assignment = services.report_attendance(self.assignment(at(-2, 9)), "PRESENT")
        with self.assertRaises(services.Conflict):
            services.report_attendance(assignment, "ABSENT")

    def test_reject_requires_reason(self):
        assignment = services.report_attendance(self.assignment(at(-2, 9)), "PRESENT")
        with self.assertRaises(ValidationError):
            services.reject_report(assignment, self.coordinator, "   ")


class ProgramApiTests(SchedulingTestCase):
    def test_coordinator_sees_only_own_programs(self):
        other = User.objects.create_user(email="k2@test.si", password="x", full_name="K2", role=Role.COORDINATOR)
        Program.objects.create(title="Tuj program", coordinator=other)
        client = APIClient()
        client.force_authenticate(self.coordinator)
        response = client.get("/api/programs/")
        self.assertEqual([p["title"] for p in response.data], ["Program A"])


LJUBLJANA = ZoneInfo("Europe/Ljubljana")


class IcsFormatTests(SchedulingTestCase):
    def setUp(self):
        super().setUp()
        self.now = datetime(2026, 12, 2, 12, 0, tzinfo=LJUBLJANA)

    def export(self, lesson):
        return ics.lesson_to_ics(lesson, f"lesson-{lesson.id}@rollcall", self.now)

    def unfold(self, text):
        return text.replace("\r\n ", "")

    def test_event_contains_title_times_description_and_program(self):
        lesson = self.lesson("Uvod v Python", datetime(2026, 11, 10, 9, 0, tzinfo=LJUBLJANA), minutes=90)
        lesson.description = "Spremenljivke in zanke"
        text = self.export(lesson)

        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(text.endswith("END:VCALENDAR\r\n"))
        self.assertNotIn("\n", text.replace("\r\n", ""))
        self.assertEqual(text.count("BEGIN:VEVENT"), 1)
        lines = text.split("\r\n")
        self.assertIn("SUMMARY:Uvod v Python", lines)
        self.assertIn("DTSTART:20261110T080000Z", lines)
        self.assertIn("DTEND:20261110T093000Z", lines)
        self.assertIn("DESCRIPTION:Spremenljivke in zanke\\nProgram: Program A", lines)
        self.assertIn(f"UID:lesson-{lesson.id}@rollcall", lines)
        self.assertIn("DTSTAMP:20261202T110000Z", lines)

    def test_description_without_lesson_description_contains_only_program(self):
        lesson = self.lesson("Lekcija", datetime(2026, 11, 10, 9, 0, tzinfo=LJUBLJANA))
        self.assertIn("DESCRIPTION:Program: Program A", self.export(lesson).split("\r\n"))

    def test_special_characters_are_escaped_and_long_lines_folded(self):
        lesson = self.lesson("Uvod; vaje, ponovitev\\", datetime(2026, 11, 10, 9, 0, tzinfo=LJUBLJANA))
        lesson.description = "Prva vrstica\r\nDruga vrstica " + "čžš" * 40
        text = self.export(lesson)

        for line in text.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)
        lines = self.unfold(text).split("\r\n")
        self.assertIn(r"SUMMARY:Uvod\; vaje\, ponovitev\\", lines)
        self.assertIn(
            "DESCRIPTION:Prva vrstica\\nDruga vrstica " + "čžš" * 40 + "\\nProgram: Program A", lines
        )

    def test_times_are_utc_across_dst_change(self):
        cases = [
            (datetime(2026, 3, 28, 10, 0), "20260328T090000Z"),  # CET, UTC+1
            (datetime(2026, 3, 30, 10, 0), "20260330T080000Z"),  # CEST, UTC+2
            (datetime(2026, 10, 24, 10, 0), "20261024T080000Z"),  # CEST, UTC+2
            (datetime(2026, 10, 26, 10, 0), "20261026T090000Z"),  # CET, UTC+1
        ]
        for local, expected in cases:
            with self.subTest(local=local):
                lesson = self.lesson("Lekcija", local.replace(tzinfo=LJUBLJANA))
                self.assertIn(f"DTSTART:{expected}", self.export(lesson).split("\r\n"))

    def test_filename_is_slug_of_lesson_title(self):
        self.assertEqual(ics.ics_filename(Lesson(id=1, title="Uvod v Python")), "uvod-v-python.ics")
        self.assertEqual(ics.ics_filename(Lesson(id=1, title="Čarovnija in šah")), "carovnija-in-sah.ics")

    def test_filename_falls_back_to_lesson_id(self):
        self.assertEqual(ics.ics_filename(Lesson(id=7, title="!!!")), "lesson-7.ics")


class IcsExportApiTests(SchedulingTestCase):
    FRONTEND_ACCEPT = "text/calendar, application/json"

    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.own = LessonAssignment.objects.create(lesson=self.lesson("Uvod v Python", at(1, 9)), user=self.lecturer)
        self.url = f"/api/assignments/{self.own.id}/ics/"

    def test_lecturer_downloads_ics_for_own_assignment(self):
        self.client.force_authenticate(self.lecturer)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/calendar; charset=utf-8")
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="uvod-v-python.ics"')
        body = response.content.decode("utf-8")
        self.assertEqual(body.count("BEGIN:VEVENT"), 1)
        self.assertIn("SUMMARY:Uvod v Python", body)

    def test_frontend_accept_header_returns_ics(self):
        self.client.force_authenticate(self.lecturer)
        response = self.client.get(self.url, HTTP_ACCEPT=self.FRONTEND_ACCEPT)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/calendar; charset=utf-8")

    def test_unauthenticated_user_gets_401(self):
        response = self.client.get(self.url, HTTP_ACCEPT=self.FRONTEND_ACCEPT)
        self.assertEqual(response.status_code, 401)

    def test_coordinator_cannot_export(self):
        self.client.force_authenticate(self.coordinator)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_admin_cannot_export(self):
        admin = User.objects.create_user(email="admin@test.si", password="x", full_name="Admin", role=Role.ADMIN)
        self.client.force_authenticate(admin)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_other_lecturer_cannot_export(self):
        other = User.objects.create_user(email="p2@test.si", password="x", full_name="P2", role=Role.LECTURER)
        self.client.force_authenticate(other)
        response = self.client.get(self.url, HTTP_ACCEPT=self.FRONTEND_ACCEPT)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response["Content-Type"], "application/json")

    def test_missing_assignment_returns_404(self):
        self.client.force_authenticate(self.lecturer)
        self.assertEqual(self.client.get("/api/assignments/999999/ics/").status_code, 404)

    def test_export_works_in_every_status(self):
        self.client.force_authenticate(self.lecturer)
        for status in LessonAssignment.Status:
            with self.subTest(status=status):
                LessonAssignment.objects.filter(pk=self.own.pk).update(status=status)
                self.assertEqual(self.client.get(self.url).status_code, 200)


class LecturerStatsServiceTests(SchedulingTestCase):
    def add(self, starts_at, status, attendance=None, user=None):
        return LessonAssignment.objects.create(
            lesson=self.lesson("Lekcija", starts_at),
            user=user or self.lecturer,
            status=status,
            attendance=attendance,
        )

    def test_counts_follow_status_and_attendance_rules(self):
        Status, Attendance = LessonAssignment.Status, LessonAssignment.Attendance
        other = User.objects.create_user(email="p2@test.si", password="x", full_name="P2", role=Role.LECTURER)
        self.add(at(30, 9), Status.ASSIGNED)
        self.add(at(-1, 9), Status.REPORTED, Attendance.PRESENT)
        self.add(at(-2, 9), Status.CONFIRMED, Attendance.PRESENT)
        self.add(at(-3, 9), Status.CONFIRMED, Attendance.ABSENT)
        self.add(at(-4, 9), Status.REJECTED, Attendance.PRESENT)
        self.add(at(-5, 9), Status.CONFIRMED, Attendance.PRESENT, user=other)

        stats = services.lecturer_stats(self.lecturer)

        self.assertEqual(stats, {"assigned": 5, "confirmed": 1, "absent": 1, "pending": 1})

    def test_lecturer_without_assignments_gets_zeros(self):
        stats = services.lecturer_stats(self.lecturer)
        self.assertEqual(stats, {"assigned": 0, "confirmed": 0, "absent": 0, "pending": 0})


class LecturerStatsApiTests(SchedulingTestCase):
    URL = "/api/assignments/stats/"

    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.other = User.objects.create_user(email="p2@test.si", password="x", full_name="P2", role=Role.LECTURER)

    def add(self, starts_at, status=LessonAssignment.Status.ASSIGNED, attendance=None, user=None):
        return LessonAssignment.objects.create(
            lesson=self.lesson("Lekcija", starts_at), user=user or self.lecturer, status=status, attendance=attendance
        )

    def stats_as(self, user, params=None):
        self.client.force_authenticate(user)
        return self.client.get(self.URL, params)

    def test_lecturer_gets_own_stats(self):
        self.add(at(1, 9))
        response = self.stats_as(self.lecturer)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"assigned": 1, "confirmed": 0, "absent": 0, "pending": 0})

    def test_stats_match_calendar_assignments(self):
        Status, Attendance = LessonAssignment.Status, LessonAssignment.Attendance
        self.add(at(-70, 9), Status.CONFIRMED, Attendance.PRESENT)
        self.add(at(-40, 9), Status.CONFIRMED, Attendance.ABSENT)
        self.add(at(-35, 9), Status.REJECTED, Attendance.ABSENT)
        self.add(at(-1, 9), Status.REPORTED, Attendance.PRESENT)
        self.add(at(0, 9), Status.ASSIGNED)
        self.add(at(45, 9), Status.ASSIGNED)
        self.add(at(-2, 9), Status.CONFIRMED, Attendance.PRESENT, user=self.other)
        self.client.force_authenticate(self.lecturer)

        calendar = self.client.get("/api/assignments/").data
        expected = {
            "assigned": len(calendar),
            "confirmed": sum(a["status"] == "CONFIRMED" and a["attendance"] == "PRESENT" for a in calendar),
            "absent": sum(a["status"] == "CONFIRMED" and a["attendance"] == "ABSENT" for a in calendar),
            "pending": sum(a["status"] == "REPORTED" for a in calendar),
        }
        response = self.client.get(self.URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, expected)
        self.assertEqual(expected, {"assigned": 6, "confirmed": 1, "absent": 1, "pending": 1})

    def test_replaced_assignment_moves_to_new_lecturer(self):
        assignment = self.add(at(3, 9))
        services.replace_lecturer(assignment, self.other, "Bolezen")
        self.assertEqual(self.stats_as(self.lecturer).data["assigned"], 0)
        self.assertEqual(self.stats_as(self.other).data["assigned"], 1)

    def test_lecturer_sees_only_own_stats(self):
        self.add(at(-2, 9), LessonAssignment.Status.REPORTED, LessonAssignment.Attendance.PRESENT, user=self.other)
        response = self.stats_as(self.lecturer)
        self.assertEqual(response.data, {"assigned": 0, "confirmed": 0, "absent": 0, "pending": 0})

    def test_user_query_parameter_is_ignored(self):
        self.add(at(1, 9))
        self.add(at(2, 9), user=self.other)
        self.add(at(3, 9), user=self.other)
        response = self.stats_as(self.lecturer, {"user": self.other.id})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["assigned"], 1)

    def test_unauthenticated_user_gets_401(self):
        self.assertEqual(self.client.get(self.URL).status_code, 401)

    def test_coordinator_gets_403(self):
        self.assertEqual(self.stats_as(self.coordinator).status_code, 403)

    def test_admin_gets_403(self):
        admin = User.objects.create_user(email="admin@test.si", password="x", full_name="Admin", role=Role.ADMIN)
        self.assertEqual(self.stats_as(admin).status_code, 403)

    def test_lecturer_without_assignments_gets_zeros(self):
        response = self.stats_as(self.lecturer)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"assigned": 0, "confirmed": 0, "absent": 0, "pending": 0})
