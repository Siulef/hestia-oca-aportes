from datetime import timedelta

from odoo import fields, models


class HelpdeskTicketTeam(models.Model):
    _inherit = "helpdesk.ticket.team"

    assign_tickets_to_users_on_leave = fields.Boolean(
        string="Assign tickets to users on leave",
        help="If checked, users with a validated leave covering the current day "
        "can still be auto-assigned to tickets.",
    )

    def _get_available_users(self):
        res = super()._get_available_users()
        if not res or self.assign_tickets_to_users_on_leave:
            return res
        today = fields.Date.context_today(self)
        back = self._get_users_back_date(res, today)
        available = res.filtered(lambda user: back[user.id] <= today)
        if available:
            return available
        # Everybody is on leave: look ahead and keep whoever is back first.
        first_back = min(back.values())
        return res.filtered(lambda user: back[user.id] == first_back)

    def _get_users_back_date(self, users, today):
        """First day, from today on, not covered by a validated leave of each user."""
        leaves = (
            self.env["hr.leave"]
            .sudo()
            .search(
                [
                    ("user_id", "in", users.ids),
                    ("state", "=", "validate"),
                    ("request_date_to", ">=", today),
                ],
                order="request_date_from, id",
            )
        )
        back = {user.id: today for user in users}
        for leave in leaves:
            uid = leave.user_id.id
            if leave.request_date_from <= back[uid] <= leave.request_date_to:
                back[uid] = leave.request_date_to + timedelta(days=1)
        return back
