from datetime import datetime

def format_percentage(val):
    """Format a float (0-1 or 0-100) as percentage string."""
    if val is None:
        return "N/A"
    if val <= 1.0:
        return f"{val * 100:.1f}%"
    return f"{val:.1f}%"

def get_risk_badge_class(risk_level):
    """Return Bootstrap badge CSS classes based on risk level."""
    level = str(risk_level).lower()
    if level == 'low':
        return 'bg-success text-white'
    elif level == 'medium':
        return 'bg-warning text-dark'
    elif level == 'high':
        return 'bg-danger text-white'
    return 'bg-secondary text-white'

def format_datetime(value, format='%b %d, %Y %I:%M %p'):
    """Format datetime object or string for display in UI."""
    if value is None:
        return ""
    if isinstance(value, str):
        try:
            value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S.%f')
        except ValueError:
            try:
                value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                return value
    return value.strftime(format)
