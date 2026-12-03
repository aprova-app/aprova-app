from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class ExclusaoContaThrottle(UserRateThrottle):
    scope = "exclusao_conta"
    rate = "5/hour"


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class RegistroRateThrottle(AnonRateThrottle):
    scope = "registro"
