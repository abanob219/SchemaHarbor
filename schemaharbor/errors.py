class HarborError(Exception):
    status=400
class Missing(HarborError):
    status=404
class Conflict(HarborError):
    status=409
class Forbidden(HarborError):
    status=403
class Invalid(HarborError):
    status=422
