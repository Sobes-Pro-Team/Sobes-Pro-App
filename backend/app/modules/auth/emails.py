from html import escape


def verification_email(url: str) -> tuple[str, str, str]:
    text = (
        "Здравствуйте!\n\n"
        "Подтвердите email для Sobes Pro:\n"
        f"{url}\n\n"
        "Ссылка действует 24 часа. Если вы не регистрировались, просто проигнорируйте письмо."
    )
    html = (
        "<p>Здравствуйте!</p>"
        "<p>Подтвердите email для Sobes Pro:</p>"
        f'<p><a href="{escape(url)}">Подтвердить email</a></p>'
        "<p>Ссылка действует 24 часа. Если вы не регистрировались, просто проигнорируйте письмо.</p>"
    )
    return "Подтвердите email в Sobes Pro", text, html


def reset_password_email(url: str) -> tuple[str, str, str]:
    text = (
        "Здравствуйте!\n\n"
        "Сброс пароля Sobes Pro:\n"
        f"{url}\n\n"
        "Ссылка действует 30 минут. Если вы не запрашивали сброс, просто проигнорируйте письмо."
    )
    html = (
        "<p>Здравствуйте!</p>"
        "<p>Сброс пароля Sobes Pro:</p>"
        f'<p><a href="{escape(url)}">Задать новый пароль</a></p>'
        "<p>Ссылка действует 30 минут. Если вы не запрашивали сброс, просто проигнорируйте письмо.</p>"
    )
    return "Сброс пароля Sobes Pro", text, html
