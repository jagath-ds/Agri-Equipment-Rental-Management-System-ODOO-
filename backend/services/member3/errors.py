"""Errors translated into the shared API's documented response envelope."""


class Member3Error(Exception):
    status_code = 400


class NotFound(Member3Error):
    status_code = 404


class Forbidden(Member3Error):
    status_code = 403


class Conflict(Member3Error):
    status_code = 409


class InvalidInput(Member3Error):
    status_code = 422
