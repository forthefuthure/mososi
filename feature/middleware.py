"""
Feature Phone Detection Middleware
Routes feature phones to simplified views automatically
"""


class FeaturePhoneMiddleware:
    """Detect feature phones and mark requests accordingly."""
    
    # Known feature phone indicators
    FEATURE_INDICATORS = [
        # Browsers
        'opera mini', 'opera mobi', 'opera mobi', 'ucbrowser', 'uc browser',
        'bolt', 'netfront', 'openwave', 'polaris',
        
        # Operating Systems
        'kaios', 'series40', 's40', 'j2me', 'midp', 'cldc', 'symbian',
        
        # Popular feature phone brands (Africa/Asia)
        'itel', 'tecno', 'infinix', 'gionee', 'karbonn', 'lava', 'spice',
        'micromax', 'intex', 'videocon', 'zen', 'celkon', 'fly', 'maxx',
        
        # Legacy brands
        'nokia', 'samsung-sgh', 'samsung gt-', 'motorola', 'mot-', 
        'sonyericsson', 'ericsson', 'lg-', 'lg/', 'philips', 'sagem',
        'sendo', 'siemens', 'alcatel', 'panasonic', 'sharp', 'toshiba',
        
        # Screen resolutions (common feature phones)
        '240x320', '320x240', '176x220', '128x160', '128x128',
        
        # WAP browsers
        'wap', 'wapbrowser', 'wap browser',
        
        # Old Android versions (very low-end)
        'android 2.3', 'android 2.2', 'android 2.1', 'android 2.0',
        'android 4.0', 'android 4.1', 'android 4.2', 'android 4.3',
        
        # Other indicators
        'midp-2', 'cldc-1', 'brew', 'brew mp',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if feature phone
        user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        
        # Check against indicators
        is_feature = any(indicator in user_agent for indicator in self.FEATURE_INDICATORS)
        
        # Check for explicit basic mode toggle (only if session is available)
        if hasattr(request, 'session'):
            if request.GET.get('basic') == '1':
                is_feature = True
                request.session['force_basic_mode'] = True
            elif request.GET.get('basic') == '0':
                is_feature = False
                request.session['force_basic_mode'] = False
            
            # Session override
            if request.session.get('force_basic_mode'):
                is_feature = True
        
        request.is_feature_phone = is_feature
        
        response = self.get_response(request)
        return response
