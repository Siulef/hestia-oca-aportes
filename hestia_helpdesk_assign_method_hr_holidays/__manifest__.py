{
    "name": "hestia_helpdesk_assign_method_hr_holidays",
    "summary": "Prevents users on leave from being assigned to helpdesk tickets.",
    "author": "Tecnativa, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/helpdesk",
    "license": "AGPL-3",
    "category": "Helpdesk",
    "version": "18.0.1.0.0",
    "depends": ["hestia_helpdesk_assign_method", "hr_holidays"],
    "data": [
        "views/helpdesk_ticket_team_views.xml",
    ],
}
