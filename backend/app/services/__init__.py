"""Services: the business rules of beav, one file per area.

A service receives plain values (a user, an id, a validated body), uses
repositories to read/write the database, applies the rules, and either returns
the result or raises ApiError. Services never import FastAPI, so the same
functions are used by the website's API and by the Telegram bot.
"""
