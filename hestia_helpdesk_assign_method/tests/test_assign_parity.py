# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""The two methods Odoo documents for its Helpdesk (18.0, "Visibility & Assignment"):

- "Each user is assigned an equal number of tickets": by total ticket count,
  open and closed (method "randomly");
- "Each user has an equal number of open tickets" (method "balanced").
"""

from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestAssignParity(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.users = cls.env["res.users"]
        for n in range(3):
            cls.users |= cls.env["res.users"].create(
                {"name": "Agent %s" % n, "login": "agent%s@example.com" % n}
            )
        cls.team = cls.env["helpdesk.ticket.team"].create(
            {"name": "Team", "user_ids": [Command.set(cls.users.ids)]}
        )
        cls.closed_stage = cls.env["helpdesk.ticket.stage"].create(
            {"name": "Done", "closed": True, "fold": True}
        )

    def _ticket(self, **extra):
        return self.env["helpdesk.ticket"].create(
            {"name": "T", "description": "D", "team_id": self.team.id, **extra}
        )

    def _count(self, user):
        return self.env["helpdesk.ticket"].search_count([("user_id", "=", user.id)])

    def test_total_spreads_evenly(self):
        self.team.assign_method = "randomly"
        for _i in range(3 * 4):
            self._ticket()
        self.assertEqual([self._count(u) for u in self.users], [4, 4, 4])

    def test_total_counts_closed_tickets(self):
        a, b, c = self.users
        self._ticket(user_id=a.id)
        for _i in range(3):
            self._ticket(user_id=b.id, stage_id=self.closed_stage.id)
        self._ticket(user_id=c.id)
        self._ticket(user_id=c.id)
        self.team.assign_method = "randomly"
        self.assertEqual(self._ticket().user_id, a)

    def test_total_catches_up_after_manual_assignment(self):
        a, b, c = self.users
        for _i in range(4):
            self._ticket(user_id=a.id)
        self.team.assign_method = "randomly"
        got = self.env["res.users"]
        for _i in range(8):
            got |= self._ticket().user_id
        self.assertNotIn(a, got)
        self.assertEqual([self._count(u) for u in self.users], [4, 4, 4])

    def test_open_ignores_closed_tickets(self):
        a, b, c = self.users
        self._ticket(user_id=a.id)
        self._ticket(user_id=c.id)
        for _i in range(3):
            self._ticket(user_id=b.id, stage_id=self.closed_stage.id)
        self.team.assign_method = "balanced"
        self.assertEqual(self._ticket().user_id, b)

    def test_auto_assignment_switch(self):
        self.assertFalse(self.team.auto_assignment)
        self.team.auto_assignment = True
        self.assertEqual(self.team.assign_method, "randomly")
        self.team.write({"auto_assignment": True, "assign_method": "balanced"})
        self.assertEqual(self.team.assign_method, "balanced")
        self.assertTrue(self.team.auto_assignment)
        self.team.auto_assignment = False
        self.assertEqual(self.team.assign_method, "manual")
        self.assertNotIn(self._ticket().user_id, self.users)

    def test_counts_tickets_the_caller_cannot_see(self):
        a, b, c = self.users
        self._ticket(user_id=a.id)
        self._ticket(user_id=b.id)
        self.team.assign_method = "randomly"
        own = self.env["res.users"].create(
            {
                "name": "Own tickets only",
                "login": "own@example.com",
                "groups_id": [
                    Command.set(
                        [
                            self.env.ref("base.group_user").id,
                            self.env.ref("helpdesk_mgmt.group_helpdesk_user_own").id,
                        ]
                    )
                ],
            }
        )
        self.assertEqual(self.team.with_user(own).get_new_user(), c)
