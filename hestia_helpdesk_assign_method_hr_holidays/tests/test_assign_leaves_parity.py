# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Odoo documents (18.0, Helpdesk): users with time off are not assigned tickets
during that time; if no one is available, it looks ahead until there is a match."""

from datetime import date, timedelta

from odoo import Command

from odoo.addons.hr_holidays.tests.common import TestHrHolidaysCommon


class TestAssignLeavesParity(TestHrHolidaysCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.users = cls.env["res.users"]
        for n in range(3):
            user = cls.env["res.users"].create(
                {"name": "Agent %s" % n, "login": "agent%s@example.com" % n}
            )
            cls.env["hr.employee"].create(
                {"name": "Agent %s" % n, "user_id": user.id}
            )
            cls.users |= user
        cls.team = cls.env["helpdesk.ticket.team"].create(
            {
                "name": "Team",
                "user_ids": [Command.set(cls.users.ids)],
                "assign_method": "randomly",
            }
        )
        cls.leave_type = cls.env["hr.leave.type"].create(
            {
                "name": "Time off",
                "requires_allocation": "no",
                "leave_validation_type": "no_validation",
            }
        )

    def _leave(self, user, start, stop):
        leave = self.env["hr.leave"].create(
            {
                "name": "Leave",
                "employee_id": user.employee_id.id,
                "holiday_status_id": self.leave_type.id,
                "request_date_from": start,
                "request_date_to": stop,
            }
        )
        if leave.state != "validate":
            leave.action_validate()
        return leave

    def _ticket(self):
        return self.env["helpdesk.ticket"].create(
            {"name": "T", "description": "D", "team_id": self.team.id}
        )

    def _weekday(self, days):
        day = date.today() + timedelta(days=days)
        while day.weekday() >= 5:
            day += timedelta(days=1)
        return day

    def test_absent_user_gets_nothing_while_away(self):
        a, b, c = self.users
        today = self._weekday(0)
        if today != date.today():
            self.skipTest("today is not a working day: a leave cannot cover it")
        self._leave(a, today, today)
        got = self.env["res.users"]
        for _i in range(6):
            got |= self._ticket().user_id
        self.assertEqual(got, b | c)

    def test_option_lets_absent_users_receive(self):
        a, b, c = self.users
        today = self._weekday(0)
        if today != date.today():
            self.skipTest("today is not a working day: a leave cannot cover it")
        self._leave(a, today, today)
        self.team.assign_tickets_to_users_on_leave = True
        got = self.env["res.users"]
        for _i in range(3):
            got |= self._ticket().user_id
        self.assertIn(a, got)

    def test_all_away_looks_ahead(self):
        a, b, c = self.users
        today = self._weekday(0)
        if today != date.today():
            self.skipTest("today is not a working day: a leave cannot cover it")
        self._leave(a, today, self._weekday(5))
        self._leave(b, today, self._weekday(1))
        self._leave(c, today, self._weekday(8))
        self.assertEqual(self._ticket().user_id, b)

    def test_leave_in_the_future_does_not_block_today(self):
        a, b, c = self.users
        self._leave(a, self._weekday(10), self._weekday(11))
        got = self.env["res.users"]
        for _i in range(3):
            got |= self._ticket().user_id
        self.assertEqual(got, self.users)
