import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.core.security import hash_password
from app.db import Base, get_db
from app.main import app
from app.models.user import ROLE_ADMIN, User


@pytest.fixture()
def db_session():
    """每个测试一条独立的内存数据库，用完销毁，绝不碰 app.db"""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def admin_user(db_session):
    """测试用的 admin 用户，让老测试天然带一个合法身份"""
    user = User(
        username="admin_test",
        password_hash=hash_password("admin123"),
        role=ROLE_ADMIN,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _override_get_db(db_session):
    def _get_db():
        yield db_session
    return _get_db


@pytest.fixture()
def client(db_session, admin_user):
    """老测试专用：默认以 admin 身份登录，接口代码一行不用改。"""
    app.dependency_overrides[get_db] = _override_get_db(db_session)
    app.dependency_overrides[get_current_user] = lambda: admin_user
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def anon_client(db_session):
    """认证测试专用：只换数据库，不注入身份，走真实的 JWT / 401 / 403 链路。"""
    app.dependency_overrides[get_db] = _override_get_db(db_session)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
