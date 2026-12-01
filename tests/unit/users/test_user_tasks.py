import logging

from app.users.tasks import send_welcome_email_task


def test_send_welcome_email_task_waits_and_logs(monkeypatch, caplog):
    delays = []
    monkeypatch.setattr(
        "app.users.tasks.time.sleep",
        lambda delay: delays.append(delay),
    )
    caplog.set_level(logging.INFO, logger="app.users.tasks")

    send_welcome_email_task.run("alice@example.com")

    assert delays == [3]
    assert "Welcome email sent to alice@example.com" in caplog.text
