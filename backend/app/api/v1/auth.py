from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from jose import JWTError
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.db.mongodb import get_database
from app.models.user import UserCreate, UserResponse, Token
from app.security.auth import get_password_hash, verify_password, create_access_token
from app.security.rate_limit import login_rate_limiter, registration_rate_limiter
from app.security.roles import get_current_user, oauth2_scheme
from app.security.token_revocation import revoke_token

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_in: UserCreate,
    db: AsyncIOMotorDatabase = Depends(get_database),
    _: None = Depends(registration_rate_limiter),
):
    normalized_email = str(user_in.email).lower().strip()
    existing_user = await db["users"].find_one({"email": normalized_email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    if user_in.role == "asha_worker":
        expected_passcode = (settings.ASHA_REGISTRATION_PASSCODE or "").strip()
        if not expected_passcode:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="ASHA Worker registration is currently disabled. Contact your administrator.",
            )
        provided = (user_in.asha_passcode or "").strip()
        if not provided or provided != expected_passcode:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid ASHA Worker authorization passcode.",
            )

    hashed_pwd = get_password_hash(user_in.password)
    now = datetime.now(timezone.utc)
    user_doc = {
        "email": normalized_email,
        "full_name": (user_in.full_name or "").strip() or None,
        "role": user_in.role,
        "asha_worker_id": user_in.asha_worker_id if user_in.role == "asha_worker" else None,
        "hashed_password": hashed_pwd,
        "created_at": now,
        "updated_at": now,
    }

    result = await db["users"].insert_one(user_doc)
    user_doc["id"] = str(result.inserted_id)
    user_doc.pop("_id", None)
    return user_doc


@router.post("/login", response_model=Token)
async def login(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database),
    _: None = Depends(login_rate_limiter),
):
    content_type = request.headers.get("content-type", "").lower()
    username = ""
    password = ""

    if "application/json" in content_type:
        try:
            body = await request.json()
            username = str(body.get("username") or body.get("email") or "").strip()
            password = str(body.get("password") or "")
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid JSON payload in login request",
            ) from exc
    else:
        try:
            form_data = await request.form()
            username = str(form_data.get("username") or form_data.get("email") or "").strip()
            password = str(form_data.get("password") or "")
        except Exception:
            username = ""
            password = ""

    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email and password are required",
        )

    user = await db["users"].find_one({"email": username.lower()})
    if not user or not verify_password(password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user["email"],
        expires_delta=access_token_expires,
        extra_claims={"role": user.get("role", "patient"), "user_id": str(user["_id"])},
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/refresh", response_model=Token)
async def refresh_token(
    token: str = Depends(oauth2_scheme),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Issue a fresh JWT and revoke the previous one."""
    try:
        await revoke_token(db, token)
    except Exception:
        pass
    new_token = create_access_token(
        subject=current_user["email"],
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        extra_claims={
            "role": current_user.get("role", "patient"),
            "user_id": str(current_user["_id"]),
        },
    )
    return {"access_token": new_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    user_out = dict(current_user)
    user_out["id"] = str(user_out.pop("_id"))
    return user_out


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    token: str = Depends(oauth2_scheme),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    try:
        await revoke_token(db, token)
    except (JWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
