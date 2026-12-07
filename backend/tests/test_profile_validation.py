async def test_profile_validation(client) -> None:
    bad_grade = await client.patch(
        "/api/v1/profile", json={"profile": {"grade": "Wizard"}}
    )
    assert bad_grade.status_code == 422
    bad_direction = await client.patch(
        "/api/v1/profile", json={"profile": {"direction": "x"}}
    )
    assert bad_direction.status_code == 422
    too_big = await client.patch(
        "/api/v1/profile", json={"profile": {"about": "x" * 11_000}}
    )
    assert too_big.status_code == 422
    assert too_big.json()["detail"]["code"] == "profile_too_large"

    ok = await client.patch(
        "/api/v1/profile", json={"profile": {"direction": "QA", "grade": "Middle"}}
    )
    assert ok.status_code == 200
    assert ok.json()["profile"]["direction"] == "QA"


def test_password_policy() -> None:
    from app.modules.auth.password import password_problem

    assert password_problem("short1") != ""
    assert password_problem("longenough") != ""
    assert password_problem("Secret123") is None
