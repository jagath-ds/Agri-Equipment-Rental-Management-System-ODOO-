from contextlib import contextmanager


class AppError(Exception):
    status_code = 400

    def __init__(self, message, **extra):
        super().__init__(message)
        self.message = message
        self.extra = extra


class BadRequest(AppError):
    status_code = 400


class Forbidden(AppError):
    status_code = 403


class NotFound(AppError):
    status_code = 404


class Conflict(AppError):
    status_code = 409


class InvalidInput(AppError):
    status_code = 422


@contextmanager
def rule_errors_as(error_class):
    try:
        yield
    except (ValueError, TypeError) as problem:
        raise error_class(str(problem)) from problem
