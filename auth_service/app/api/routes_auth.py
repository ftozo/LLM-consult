from fastapi import APIRouter, Depends, status
from app.api.deps import get_auth_uc, get_current_user_id
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserPublic
from app.usecases.auth import AuthUsecase

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, uc: AuthUsecase = Depends(get_auth_uc)) -> UserPublic:
    user = await uc.register(email=body.email, password=body.password)
    return UserPublic.model_validate(user)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, uc: AuthUsecase = Depends(get_auth_uc)) -> TokenResponse:
    token = await uc.login(email=body.email, password=body.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserPublic)
async def me(
    user_id: int = Depends(get_current_user_id),
    uc: AuthUsecase = Depends(get_auth_uc),
) -> UserPublic:
    user = await uc.me(user_id)
    return UserPublic.model_validate(user)
