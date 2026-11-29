from fastapi import APIRouter

from backend.apps.auth.router import router as auth_router
from backend.apps.posts.router import router as posts_router

router = APIRouter()

router.include_router(auth_router, tags=["auth"])
router.include_router(posts_router, tags=["posts"])
