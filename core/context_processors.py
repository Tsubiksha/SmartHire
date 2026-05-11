"""
SmartHire - Core Context Processors
Injects site settings into all templates globally
"""

from core.models import SiteSettings


def site_settings(request):
    """Make site settings available in all templates"""
    try:
        settings_obj = SiteSettings.get_settings()
    except Exception:
        settings_obj = None

    return {
        'site_settings': settings_obj,
        'PLATFORM_NAME': settings_obj.platform_name if settings_obj else 'SmartHire',
    }
