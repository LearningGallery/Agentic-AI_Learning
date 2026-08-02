"""
Centralized Flask extension instances.

Defining extensions in a separate module avoids circular imports
between the application factory and blueprints.
"""

from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect

# CSRF protection for forms
csrf = CSRFProtect()

# JWT authentication (for API usage)
jwt = JWTManager()

# Cross-origin resource sharing (API clients)
cors = CORS()

# Rate limiting
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://",
    default_limits=["200 per day", "50 per hour"],
)
