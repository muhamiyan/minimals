from conftest import csrf_client, register


def find_user(client, username):
    items = client.get("/api/v1/account/users").get_json()["items"]
    return next(item for item in items if item["username"] == username)


def test_list_users_requires_authentication(client):
    response = client.get("/api/v1/account/users")
    assert response.status_code == 401
    assert response.get_json() == {"message": "unauthorized"}


def test_list_users_requires_admin(member):
    response = member.get("/api/v1/account/users")
    assert response.status_code == 403
    assert response.get_json() == {"message": "forbidden"}


def test_update_user_requires_admin(member):
    response = member.patch(
        "/api/v1/account/users/some-id", json={"fullName": "Nope"}
    )
    assert response.status_code == 403
    assert response.get_json() == {"message": "forbidden"}


def test_update_user_rejects_unknown_role(admin, member):
    member_id = find_user(admin, "member")["id"]

    response = admin.patch(
        f"/api/v1/account/users/{member_id}", json={"roleNames": ["Ghost"]}
    )
    assert response.status_code == 422
    assert response.get_json() == {"message": "role_not_found"}


def test_update_user_rejects_invalid_app_role(admin, member):
    member_id = find_user(admin, "member")["id"]

    response = admin.patch(
        f"/api/v1/account/users/{member_id}", json={"app_role": "superuser"}
    )
    assert response.status_code == 400
    assert set(response.get_json()) == {"message"}


def test_missing_user_is_404(admin):
    response = admin.get("/api/v1/account/users/no-such-user")
    assert response.status_code == 404
    assert response.get_json() == {"message": "user_not_found"}


def test_create_role_requires_admin(member):
    response = member.post("/api/v1/account/roles", json={"name": "Reviewer"})
    assert response.status_code == 403
    assert response.get_json() == {"message": "forbidden"}


def test_create_duplicate_role_is_409(admin):
    admin.post("/api/v1/account/roles", json={"name": "Reviewer"})

    response = admin.post("/api/v1/account/roles", json={"name": "Reviewer"})
    assert response.status_code == 409
    assert response.get_json() == {"message": "role_already_exists"}


def test_delete_builtin_role_is_rejected(admin):
    roles = admin.get("/api/v1/account/roles").get_json()["items"]
    member_role = next(role for role in roles if role["name"] == "Member")

    response = admin.delete(f"/api/v1/account/roles/{member_role['id']}")
    assert response.status_code == 422
    assert response.get_json() == {"message": "cannot_delete_builtin_role"}


def test_delete_role_is_204(admin):
    role_id = admin.post("/api/v1/account/roles", json={"name": "Temp"}).get_json()[
        "id"
    ]

    response = admin.delete(f"/api/v1/account/roles/{role_id}")
    assert response.status_code == 204
    assert response.get_data() == b""


def test_promoted_user_gains_admin_access(admin, app):
    newcomer = csrf_client(app)
    response = register(newcomer, email="new@example.com", username="newbie")
    assert response.status_code == 201
    newcomer_id = response.get_json()["id"]
    assert newcomer.get("/api/v1/account/users").status_code == 403

    promoted = admin.patch(
        f"/api/v1/account/users/{newcomer_id}", json={"app_role": "admin"}
    )
    assert promoted.status_code == 200
    assert promoted.get_json()["appRole"] == "admin"
    assert newcomer.get("/api/v1/account/users").status_code == 200


def create_user_payload(**overrides):
    payload = {
        "email": "fresh@example.com",
        "username": "freshuser",
        "password": "Str0ng!pass",
        "fullName": "Fresh User",
    }
    payload.update(overrides)
    return payload


def test_create_user_requires_admin(member):
    response = member.post("/api/v1/account/users", json=create_user_payload())
    assert response.status_code == 403
    assert response.get_json() == {"message": "forbidden"}


def test_create_user_can_be_admin(admin):
    response = admin.post(
        "/api/v1/account/users",
        json=create_user_payload(email="boss@example.com", username="boss", appRole="admin"),
    )
    assert response.status_code == 201
    assert response.get_json()["appRole"] == "admin"


def test_create_user_rejects_duplicate_email(admin):
    admin.post("/api/v1/account/users", json=create_user_payload())

    response = admin.post(
        "/api/v1/account/users", json=create_user_payload(username="someoneelse")
    )
    assert response.status_code == 409
    assert response.get_json() == {"message": "email_already_registered"}


def test_create_user_rejects_duplicate_username(admin):
    admin.post("/api/v1/account/users", json=create_user_payload())

    response = admin.post(
        "/api/v1/account/users", json=create_user_payload(email="other@example.com")
    )
    assert response.status_code == 409
    assert response.get_json() == {"message": "username_taken"}


def test_create_user_rejects_weak_password(admin):
    response = admin.post(
        "/api/v1/account/users", json=create_user_payload(password="password")
    )
    assert response.status_code == 400
    assert response.get_json() == {"message": "password_password_must_contain_uppercase"}


def test_admin_reset_password(admin, member):
    member_id = find_user(admin, "member")["id"]

    response = admin.patch(
        f"/api/v1/account/users/{member_id}/password",
        json={"newPassword": "N3w!Str0ngPass"},
    )
    assert response.status_code == 200
    assert response.get_json() == {"message": "password_reset"}

    member.post("/api/v1/auth/logout")
    login = member.post(
        "/api/v1/auth/login",
        json={"identifier": "member", "password": "N3w!Str0ngPass"},
    )
    assert login.status_code == 200


def test_reset_password_requires_admin(member):
    response = member.patch(
        "/api/v1/account/users/some-id/password",
        json={"newPassword": "N3w!Str0ngPass"},
    )

    assert response.status_code == 403
    assert response.get_json() == {"message": "forbidden"}


def test_reset_password_rejects_weak(admin, member):
    member_id = find_user(admin, "member")["id"]

    response = admin.patch(
        f"/api/v1/account/users/{member_id}/password", json={"newPassword": "weak"}
    )

    assert response.status_code == 400
    assert set(response.get_json()) == {"message"}


def test_last_admin_cannot_demote_self(admin):
    me = admin.get("/api/v1/auth/me").get_json()

    response = admin.patch(
        f"/api/v1/account/users/{me['id']}", json={"appRole": "user"}
    )

    assert response.status_code == 422
    assert response.get_json() == {"message": "last_admin"}


def test_last_admin_cannot_deactivate_self(admin):
    me = admin.get("/api/v1/auth/me").get_json()

    response = admin.patch(
        f"/api/v1/account/users/{me['id']}", json={"isActive": False}
    )

    assert response.status_code == 422
    assert response.get_json() == {"message": "last_admin"}


def test_list_users_filters_by_app_role(admin, member):
    data = admin.get("/api/v1/account/users?appRole=admin").get_json()
    assert data["items"]
    assert {item["appRole"] for item in data["items"]} == {"admin"}


def test_list_users_filters_by_active(admin, member):
    member_id = find_user(admin, "member")["id"]
    admin.patch(f"/api/v1/account/users/{member_id}", json={"isActive": False})

    data = admin.get("/api/v1/account/users?isActive=false").get_json()
    assert [item["username"] for item in data["items"]] == ["member"]


def test_list_users_filters_by_role(admin, member):
    admin.post("/api/v1/account/roles", json={"name": "Auditor"})
    member_id = find_user(admin, "member")["id"]
    admin.patch(f"/api/v1/account/users/{member_id}", json={"roleNames": ["Auditor"]})

    data = admin.get("/api/v1/account/users?role=Auditor").get_json()
    assert [item["username"] for item in data["items"]] == ["member"]


def test_list_users_combines_search_and_filter(admin, member):
    data = admin.get("/api/v1/account/users?search=member&appRole=user").get_json()
    assert [item["username"] for item in data["items"]] == ["member"]


def test_list_users_ignores_blank_filters(admin, member):
    data = admin.get("/api/v1/account/users?appRole=&isActive=&role=").get_json()
    assert data["total"] >= 2


def test_list_users_rejects_invalid_app_role(admin):
    response = admin.get("/api/v1/account/users?appRole=superuser")
    assert response.status_code == 400
    assert set(response.get_json()) == {"message"}


def test_list_users_sorts_by_full_name(admin, member):
    names = [
        item["fullName"]
        for item in admin.get(
            "/api/v1/account/users?sort=fullName&order=asc"
        ).get_json()["items"]
    ]
    assert names == sorted(names)

    names_desc = [
        item["fullName"]
        for item in admin.get(
            "/api/v1/account/users?sort=fullName&order=desc"
        ).get_json()["items"]
    ]
    assert names_desc == sorted(names, reverse=True)


def test_list_users_rejects_invalid_sort(admin):
    response = admin.get("/api/v1/account/users?sort=password")
    assert response.status_code == 400
    assert response.get_json() == {"message": "sort_invalid_sort"}


def test_list_users_rejects_invalid_order(admin):
    response = admin.get("/api/v1/account/users?sort=fullName&order=sideways")
    assert response.status_code == 400
    assert response.get_json() == {"message": "order_invalid_order"}


def test_list_users_sorts_by_role(admin, member):
    admin.post("/api/v1/account/roles", json={"name": "Zeta"})
    member_id = find_user(admin, "member")["id"]
    admin.patch(f"/api/v1/account/users/{member_id}", json={"roleNames": ["Zeta"]})

    data = admin.get("/api/v1/account/users?sort=role&order=desc").get_json()
    assert data["items"][0]["username"] == "member"
