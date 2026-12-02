"""Auth service — business logic for the Auth domain."""
from __future__ import annotations

from werkzeug.security import check_password_hash, generate_password_hash

from app.auth.dto import ChangePasswordIn, RegisterIn
from app.auth.models import MEMBER_ROLE, User
from app.auth.repositories import RoleRepository, UserRepository
from app.infra.audit import log as audit_log
from app.infra.registration import get_registration_mode, save_registration_mode
from framework.base import ServiceBase
from framework.exceptions import Conflict, DomainException, Forbidden, NotFound


class AuthService(ServiceBase[UserRepository]):
    """Business logic layer for authentication."""

    repository_class = UserRepository

    def __init__(
        self,
        repo: UserRepository | None = None,
        roles: RoleRepository | None = None,
    ):
        super().__init__(repo)
        self._roles = roles or RoleRepository()

    def register(self, dto: RegisterIn) -> User:
        if get_registration_mode() == "closed":
            audit_log(
                "register_failure",
                resource="auth/register",
                details={"email": dto.email, "reason": "registration_disabled"},
            )
            self._commit()
            raise Forbidden("registration_disabled")

        try:
            if self._repo.find_by_email(dto.email):
                raise Conflict("email_already_registered")
            if self._repo.find_by_username(dto.username):
                raise Conflict("username_taken")
        except DomainException as exc:
            audit_log(
                "register_failure",
                resource="auth/register",
                details={"email": dto.email, "reason": exc.message},
            )
            self._commit()
            raise

        user = self.build_user(
            username=dto.username,
            email=dto.email,
            full_name=dto.full_name,
            password=dto.password,
        )
        member_role = self._roles.find_by_name(MEMBER_ROLE)
        if member_role is not None:
            user.roles.append(member_role)

        self._repo.add(user)
        self._flush()
        audit_log(
            "register_success",
            user_id=user.id,
            resource="auth/register",
            details={"email": user.email},
        )
        self._commit()
        return user

    def set_registration_mode(self, mode: str, *, changed_by: str) -> str:
        """Flip the registration gate; audits who changed it and to what."""
        if get_registration_mode() == mode:
            return mode
        save_registration_mode(mode)
        audit_log(
            "registration_mode_changed",
            user_id=changed_by,
            resource="auth/registration",
            details={"mode": mode},
        )
        self._commit()
        return mode

    @staticmethod
    def build_user(
        *,
        username: str,
        email: str,
        full_name: str,
        password: str,
        app_role: str = "user",
    ) -> User:
        parts = full_name.split(maxsplit=1)
        return User(
            username=username,
            email=email,
            first_name=parts[0] if parts else "",
            last_name=parts[1] if len(parts) > 1 else "",
            full_name=full_name,
            password=generate_password_hash(password),
            active=True,
            app_role=app_role,
        )

    def record_logout(self, user_id: str) -> None:
        audit_log("logout", resource="auth/logout", details={}, user_id=user_id)
        self._commit()

    def change_password(self, user_id: str, dto: ChangePasswordIn) -> None:
        user = self._repo.get(user_id)
        if user is None:
            raise NotFound("user_not_found")
        if not check_password_hash(user.password, dto.current_password):
            audit_log(
                "password_change_failure",
                user_id=user_id,
                resource="auth/password",
                details={"reason": "invalid_current_password"},
            )
            self._commit()
            raise Forbidden("invalid_current_password")

        user.password = generate_password_hash(dto.password)
        audit_log(
            "password_changed",
            user_id=user_id,
            resource="auth/password",
            details={},
        )
        self._commit()

    def authenticate(self, identifier: str, password: str) -> User | None:
        user = self._repo.find_by_identifier(identifier)
        if user is None or not user.active or not check_password_hash(
            user.password, password
        ):
            audit_log(
                "login_failure",
                resource="auth/login",
                details={"identifier": identifier, "reason": "invalid_credentials"},
            )
            self._commit()
            return None
        audit_log(
            "login_success",
            user_id=user.id,
            resource="auth/login",
            details={"email": user.email},
        )
        self._commit()
        return user


__all__ = ["AuthService"]
