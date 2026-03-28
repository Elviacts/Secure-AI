"""
Security middleware to prevent browser cache leakage of sensitive pages.
This ensures that session-based pages cannot be cached and served from browser history.
"""
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponse


class NoCacheMiddleware(MiddlewareMixin):
    """
    Middleware that sets cache-control headers to prevent caching of sensitive pages.
    Particularly important for authentication-required pages like admin and user dashboards.
    """
    
    def process_response(self, request, response):
        """
        Add cache-control headers to prevent browser caching of sensitive content.
        This prevents the browser back button from showing cached authenticated pages.
        """
        
        # Paths that require strict no-cache headers (HTML pages only)
        protected_paths = [
            '/myapp/userhome/',
            '/myapp/admin_page/',
            '/myapp/complaint_view/',
            '/myapp/feedback_view/',
            '/myapp/admin/',
            '/myapp/admin/changepass_admin/',
            '/myapp/changepass_user/',
            '/myapp/complaint_send/',
            '/myapp/feedback/',
            '/myapp/phishing_link/',
            '/myapp/verify_user/',
        ]
        
        # API paths that should NOT have no-cache headers (for performance)
        api_paths = [
            '/myapp/api/',
            '/myapp/get-response/',
            '/myapp/load_chat/',
            '/myapp/api/chat/',
        ]
        
        # Check if this is an API request
        is_api_request = any(request.path.startswith(api_path) for api_path in api_paths)
        
        # If any app page (or open page after login) is requested, enforce no-store
        app_path_protected = (request.path.startswith('/myapp/') or request.path.startswith('/admin/')) and not is_api_request
        
        # Check if the current request path is protected
        is_protected = any(request.path.startswith(path) for path in protected_paths)
        
        if (is_protected or request.user.is_authenticated) and not is_api_request:
            # For authenticated users on protected pages, prevent all caching
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
            
            # Additional security headers
            response['X-Frame-Options'] = 'DENY'
            response['X-Content-Type-Options'] = 'nosniff'
            response['X-XSS-Protection'] = '1; mode=block'
        
        return response


class SessionSecurityMiddleware(MiddlewareMixin):
    """
    Middleware for additional session security measures.
    """
    
    def process_response(self, request, response):
        """
        Set secure cookie flags and session-related headers.
        """
        # Ensure session cookies are set with secure flags
        if hasattr(request, 'session') and request.session.session_key:
            if not response.has_header('Set-Cookie'):
                response['Set-Cookie'] = (
                    f"sessionid={request.session.session_key}; "
                    f"Path=/; HttpOnly; Max-Age={request.session.get_expiry_age()}; SameSite=Strict"
                )
        
        return response
