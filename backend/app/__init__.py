"""beav backend.

How the code is organised (read top to bottom, each layer only talks to the one below it):

    api/           HTTP only: routes, who is calling, turning results into JSON
    services/      business rules ("a full form puts you on the waitlist")
    repositories/  database queries only (no rules, no HTTP)
    models/        the database tables

Side folders that services use:

    ai/            talking to the AI model (NVIDIA Nemotron via OpenRouter) + checks + backup rules
    monitoring/    metrics, thresholds and alerts
    integrations/  outside services (Telegram)
    exports/       the PDF report
    core/          settings, database connection, error format, password hashing
    seed/          demo data
"""
