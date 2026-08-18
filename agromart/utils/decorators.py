from functools import wraps
from flask import redirect, url_for, flash, abort
from flask_login import current_user, login_required


def roles_required(*roles):
    """Allow access only for users whose role is in 'roles'.

    This function treats 'trader' and legacy 'retailer' as equivalent for
    backward compatibility when checking roles.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped_view(**kwargs):
            # Normalize equivalence for trader/retailer
            normalized_roles = set()
            for r in roles:
                if r == 'trader':
                    normalized_roles.update({'trader', 'retailer'})
                elif r == 'retailer':
                    normalized_roles.update({'retailer', 'trader'})
                else:
                    normalized_roles.add(r)

            if current_user.role not in normalized_roles:
                abort(403)
            return view_func(**kwargs)
        return wrapped_view
    return decorator