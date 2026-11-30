try:
    from .tasks import router as task_router
    from .ping import router as ping_router
    from .auth import router as auth_router
except ImportError:
    from tasks import router as task_router
    from ping import router as ping_router
    from auth import router as auth_router

routers = [task_router, ping_router, auth_router]