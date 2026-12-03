from app.tasks.domain import Task
from app.tasks.service import TaskService


async def test_get_tasks_reads_repository_and_populates_cache(
    mock_task_repository,
    mock_task_cache,
    task_factory,
):
    mock_task_cache.get_tasks.return_value = None
    mock_task_repository.get_tasks.return_value = [task_factory(id=42, name="write tests")]
    service = TaskService(mock_task_repository, mock_task_cache)

    tasks = await service.get_tasks(7)

    assert tasks == [Task(id=42, name="write tests", category_id=None, assignee="user")]
    mock_task_repository.get_tasks.assert_awaited_once_with(7)
    mock_task_cache.get_tasks.assert_awaited_once_with(7)
    mock_task_cache.set_tasks.assert_awaited_once_with(7, tasks)


async def test_get_tasks_returns_cached_tasks_without_repository_call(
    mock_task_repository,
    mock_task_cache,
):
    cached_tasks = [Task(id=42, name="cached task", category_id=None, assignee="user")]
    mock_task_cache.get_tasks.return_value = cached_tasks
    service = TaskService(mock_task_repository, mock_task_cache)

    assert await service.get_tasks(7) == cached_tasks
    mock_task_cache.get_tasks.assert_awaited_once_with(7)
    mock_task_repository.get_tasks.assert_not_awaited()


async def test_task_mutations_clear_cached_tasks(
    mock_task_repository,
    mock_task_cache,
    task_factory,
):
    task = task_factory(id=42, name="write tests")
    mock_task_repository.create_task.return_value = task
    mock_task_repository.update_task.return_value = task
    mock_task_repository.delete_task.return_value = True
    service = TaskService(mock_task_repository, mock_task_cache)

    await service.create_task(7, task.name, task.category_id, task.assignee)
    await service.update_task(7, task.id, {"name": "updated"})
    await service.delete_task(7, task.id)

    mock_task_repository.create_task.assert_awaited_once_with(
        7,
        task.name,
        task.category_id,
        task.assignee,
    )
    mock_task_repository.update_task.assert_awaited_once_with(
        7,
        task.id,
        {"name": "updated"},
    )
    mock_task_repository.delete_task.assert_awaited_once_with(7, task.id)
    assert mock_task_cache.clear_tasks.await_count == 3
    assert all(call.args == (7,) for call in mock_task_cache.clear_tasks.await_args_list)
