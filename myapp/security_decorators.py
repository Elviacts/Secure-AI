"""
Decorators for security-related view protection.
"""
from functools import wraps
from django.shortcuts import redirect
from django.http import HttpResponse


def require_login_and_no_cache(view_func):
    """
    Decorator that ensures:
    1. User is authenticated (login_required)
    2. Response is never cached (prevents browser back-button cache leakage)
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('/myapp/login/')
        
        response = view_func(request, *args, **kwargs)
        
        # Add cache control headers
        if isinstance(response, HttpResponse):
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        
        return response
    
    return wrapper


def require_admin_and_no_cache(view_func):
    """
    Decorator that ensures:
    1. User is authenticated
    2. User has Admin group permission
    3. Response is never cached (prevents browser back-button cache leakage)
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('/myapp/login/')
        
        if not request.user.groups.filter(name='Admin').exists():
            return redirect('/myapp/login/')
        
        response = view_func(request, *args, **kwargs)
        
        # Add cache control headers
        if isinstance(response, HttpResponse):
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        
        return response
    
    return wrapper


def no_cache(view_func):
    """
    Simple decorator that just adds no-cache headers to a response.
    Useful for views that are already protected by @login_required.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        
        if isinstance(response, HttpResponse):
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
        
        return response
    
    return wrapper
