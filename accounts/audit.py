from .models import AuditLog


def log_event(request, action, user=None, detail=""):
    clean_detail = detail.replace("\r", " ").replace("\n", " ")[:255]
    AuditLog.objects.create(
        user=user,
        action=action,
        detail=clean_detail,
        ip_address=request.META.get("REMOTE_ADDR"),
    )
