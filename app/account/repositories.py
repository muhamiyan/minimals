"""Account repositories — database access for users, API keys, and preferences."""
from __future__ import annotations

from sqlalchemy import func, or_, select

from app.account.models import ApiKey, UserPreference
from app.auth.models import Role, User, user_roles
from framework.base import RepositoryBase
from framework.extensions import db

# A user's first role name stands in for the whole many-to-many set when sorting.
_role_name = (
    select(func.min(Role.name))
    .select_from(Role)
    .join(user_roles, user_roles.c.role_id == Role.id)
    .where(user_roles.c.user_id == User.id)
    .correlate(User)
    .scalar_subquery()
)

USER_SORT_COLUMNS = {
    "fullName": User.full_name,
    "username": User.username,
    "email": User.email,
    "appRole": User.app_role,
    "isActive": User.active,
    "role": _role_name,
    "createdOn": User.created_on,
}


class AccountRepository(RepositoryBase[User]):
    """Database access layer for admin user management."""

    model = User

    def get_user(self, user_id: str) -> User | None:
        return self.get(user_id)

    def find_user_by_username(self, username: str) -> User | None:
        return self.find_one(username=username)

    def find_user_by_email(self, email: str) -> User | None:
        return self.find_one(email=email)

    def count_active_admins(self) -> int:
        return (
            db.session.scalar(
                select(func.count(User.id)).where(
                    User.app_role == "admin", User.active.is_(True)
                )
            )
            or 0
        )

    def list_users(
        self,
        *,
        search: str | None = None,
        app_role: str | None = None,
        active: bool | None = None,
        role: str | None = None,
        sort: str | None = None,
        order: str = "asc",
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[User], int]:
        conditions = []
        if search:
            like = f"%{search}%"
            conditions.append(
                or_(
                    User.email.ilike(like),
                    User.username.ilike(like),
                    User.full_name.ilike(like),
                )
            )
        if app_role:
            conditions.append(User.app_role == app_role)
        if active is not None:
            conditions.append(User.active.is_(active))
        if role:
            conditions.append(User.roles.any(Role.name == role))
        column = USER_SORT_COLUMNS.get(sort or "")
        if column is None:
            order_by = (User.id,)
        else:
            direction = column.desc() if order == "desc" else column.asc()
            # The id keeps equal values in a stable order across pages.
            order_by = (direction, User.id)
        # Page over bare ids first: limit on the entity select would
        # paginate the joinedload fan-out instead of distinct users.
        count_stmt = select(func.count(func.distinct(User.id)))
        page_stmt = (
            select(User.id)
            .order_by(*order_by)
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        if conditions:
            count_stmt = count_stmt.where(*conditions)
            page_stmt = page_stmt.where(*conditions)
        total = db.session.execute(count_stmt).scalar() or 0
        items = list(
            db.session.execute(
                select(User).where(User.id.in_(page_stmt)).order_by(*order_by)
            ).scalars().unique().all()
        )
        return items, total


class ApiKeyRepository(RepositoryBase[ApiKey]):
    """Database access layer for API keys."""

    model = ApiKey

    def list_for_user(self, user_id: str) -> list[ApiKey]:
        return list(
            db.session.scalars(
                select(ApiKey)
                .where(ApiKey.user_id == user_id)
                .order_by(ApiKey.created_on.desc())
            )
        )

    def find_by_prefix(self, prefix: str) -> ApiKey | None:
        return db.session.scalars(
            select(ApiKey).where(ApiKey.prefix == prefix, ApiKey.is_active.is_(True))
        ).first()


class UserPreferenceRepository(RepositoryBase[UserPreference]):
    """Database access layer for per-user preferences."""

    model = UserPreference

    def find_for_user(self, user_id: str, key: str) -> UserPreference | None:
        return self.find_one(user_id=user_id, key=key)


__all__ = ["AccountRepository", "ApiKeyRepository", "UserPreferenceRepository"]
