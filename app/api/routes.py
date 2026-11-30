"""FastAPI 接口：注册、登录、对话、健康检查。"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from langchain_core.messages import HumanMessage
from sqlalchemy import select

from app.config import get_settings
from app.db import get_db
from app.models import User
from app.schemas import ChatRequest, ChatResponse, HealthResponse, Token, UserCreate
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def _get_user_by_username(db, username: str) -> User | None:
    return db.execute(select(User).where(User.username == username)).scalar_one_or_none()


def get_current_user(
    token: str = Depends(oauth2_scheme), db=Depends(get_db)
) -> dict:
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="无效或过期的凭证"
        )
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在"
        )
    return {"id": user.id, "username": user.username}


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: UserCreate, db=Depends(get_db)):
    if _get_user_by_username(db, body.username):
        raise HTTPException(status_code=409, detail="用户名已存在")
    user = User(
        username=body.username,
        phone=body.phone,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username}


@router.post("/auth/token", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(), db=Depends(get_db)
):
    user = _get_user_by_username(db, form.username)
    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误"
        )
    return Token(access_token=create_access_token(user.id, user.username))


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
    user: dict = Depends(get_current_user),
):
    graph = request.app.state.graph
    config = {
        "configurable": {
            "thread_id": body.session_id,
            "user_id": user["id"],
        }
    }
    result = await graph.ainvoke(
        {"messages": [HumanMessage(content=body.message)]}, config
    )
    messages = result.get("messages") or []
    reply = messages[-1].content if messages else ""
    if isinstance(reply, list):
        reply = "".join(str(part) for part in reply)
    route = result.get("route") or "smalltalk"
    return ChatResponse(reply=reply, route=route, session_id=body.session_id)


@router.get("/health", response_model=HealthResponse)
def health():
    settings = get_settings()
    return HealthResponse(
        status="ok",
        model=settings.llm_model,
        embedding_model=settings.embedding_model,
        time=datetime.now(),
    )

