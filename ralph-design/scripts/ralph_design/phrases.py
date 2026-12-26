"""Security phrases the Ralph loop matches."""

LOOP_PHRASES = (
    "authentication",
    "authorization",
    "session",
    "user input",
    "upload",
    "payment",
    "outbound",
    "login",
    "password",
    "csrf",
    "xss",
    "credential",
)

# Near-misses the loop does not match unless a LOOP_PHRASES substring is also present.
UNMATCHED_SECURITY_PHRASES = (
    "authn",
    "authz",
    "oauth",
    "jwt",
    "sso",
    "mfa",
    "2fa",
    "rbac",
    "acl",
    "cors",
    "sql injection",
    "cookie",
    "bearer",
    "permission",
    "secret",
    "sanitize",
    "signed in",
    "signed-in",
    "sign-in",
    "signin",
)
