"""Errors raised by the business rules. Each one maps to an HTTP status code."""


class AppError(Exception):
    status_code = 400
    message = "The request could not be completed."

    def __init__(self, message: str | None = None):
        super().__init__(message or self.message)
        if message:
            self.message = message


class NotLoggedIn(AppError):
    status_code = 401
    message = "Please log in first."


class InvalidCredentials(AppError):
    status_code = 401
    message = "Wrong email or password."


class PermissionDenied(AppError):
    status_code = 403
    message = "You are not allowed to do this."


class NotFound(AppError):
    status_code = 404
    message = "Not found."


class Conflict(AppError):
    status_code = 409
    message = "This conflicts with existing data."


class DuplicateApplication(Conflict):
    message = "You have already applied for this job."


class InvalidStatusChange(Conflict):
    message = "This status change is not allowed."


class InvalidInput(AppError):
    status_code = 422


class TooManyAttempts(AppError):
    status_code = 429
    message = "Too many failed logins. Try again in 15 minutes."
