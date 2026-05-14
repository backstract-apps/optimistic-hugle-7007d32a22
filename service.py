from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_attachments(
    request: Request,
    db: Session,
):

    query = db.query(models.Attachments)

    attachments_all = query.all()
    attachments_all = (
        [new_data.to_dict() for new_data in attachments_all]
        if attachments_all
        else attachments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attachments_all": attachments_all},
    }
    return res


async def get_attachments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Attachments)
    query = query.filter(and_(models.Attachments.id == id))

    attachments_one = query.first()

    attachments_one = (
        (
            attachments_one.to_dict()
            if hasattr(attachments_one, "to_dict")
            else vars(attachments_one)
        )
        if attachments_one
        else attachments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attachments_one": attachments_one},
    }
    return res


async def post_attachments(
    request: Request,
    db: Session,
    raw_data: schemas.PostAttachments,
):
    task_id: Union[int, float] = raw_data.task_id
    uploaded_by: Union[int, float] = raw_data.uploaded_by
    file_name: str = raw_data.file_name
    file_url: str = raw_data.file_url
    file_size_bytes: Union[int, float] = raw_data.file_size_bytes
    mime_type: str = raw_data.mime_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "task_id": task_id,
        "file_url": file_url,
        "file_name": file_name,
        "mime_type": mime_type,
        "uploaded_by": uploaded_by,
        "created_at_dt": created_at_dt,
        "file_size_bytes": file_size_bytes,
    }
    new_attachments = models.Attachments(**record_to_be_added)
    db.add(new_attachments)
    db.commit()
    db.refresh(new_attachments)
    attachments_inserted_record = new_attachments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attachments_inserted_record": attachments_inserted_record},
    }
    return res


async def put_attachments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAttachmentsId,
):
    id: str = raw_data.id
    task_id: Union[int, float] = raw_data.task_id
    uploaded_by: Union[int, float] = raw_data.uploaded_by
    file_name: str = raw_data.file_name
    file_url: str = raw_data.file_url
    file_size_bytes: Union[int, float] = raw_data.file_size_bytes
    mime_type: str = raw_data.mime_type
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Attachments)
    query = query.filter(and_(models.Attachments.id == id))
    attachments_edited_record = query.first()

    if attachments_edited_record:
        for key, value in {
            "id": id,
            "task_id": task_id,
            "file_url": file_url,
            "file_name": file_name,
            "mime_type": mime_type,
            "uploaded_by": uploaded_by,
            "created_at_dt": created_at_dt,
            "file_size_bytes": file_size_bytes,
        }.items():
            setattr(attachments_edited_record, key, value)

        db.commit()

        db.refresh(attachments_edited_record)

        attachments_edited_record = (
            attachments_edited_record.to_dict()
            if hasattr(attachments_edited_record, "to_dict")
            else vars(attachments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attachments_edited_record": attachments_edited_record},
    }
    return res


async def delete_attachments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Attachments)
    query = query.filter(and_(models.Attachments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        attachments_deleted = record_to_delete.to_dict()
    else:
        attachments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"attachments_deleted": attachments_deleted},
    }
    return res


async def get_tasks(
    request: Request,
    db: Session,
):

    query = db.query(models.Tasks)

    tasks_all = query.all()
    tasks_all = (
        [new_data.to_dict() for new_data in tasks_all] if tasks_all else tasks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_all": tasks_all},
    }
    return res


async def get_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))

    tasks_one = query.first()

    tasks_one = (
        (tasks_one.to_dict() if hasattr(tasks_one, "to_dict") else vars(tasks_one))
        if tasks_one
        else tasks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_one": tasks_one},
    }
    return res


async def post_tasks(
    request: Request,
    db: Session,
    raw_data: schemas.PostTasks,
):
    project_id: Union[int, float] = raw_data.project_id
    milestone_id: Union[int, float] = raw_data.milestone_id
    assignee_id: Union[int, float] = raw_data.assignee_id
    created_by: Union[int, float] = raw_data.created_by
    title: str = raw_data.title
    description: str = raw_data.description
    category: str = raw_data.category
    stage: str = raw_data.stage
    priority: str = raw_data.priority
    estimated_hours: float = raw_data.estimated_hours
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    completed_at_dt: str = convert_to_datetime(raw_data.completed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "stage": stage,
        "title": title,
        "category": category,
        "priority": priority,
        "created_by": created_by,
        "project_id": project_id,
        "assignee_id": assignee_id,
        "description": description,
        "due_date_dt": due_date_dt,
        "milestone_id": milestone_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "completed_at_dt": completed_at_dt,
        "estimated_hours": estimated_hours,
    }
    new_tasks = models.Tasks(**record_to_be_added)
    db.add(new_tasks)
    db.commit()
    db.refresh(new_tasks)
    tasks_inserted_record = new_tasks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_inserted_record": tasks_inserted_record},
    }
    return res


async def put_tasks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTasksId,
):
    id: str = raw_data.id
    project_id: Union[int, float] = raw_data.project_id
    milestone_id: Union[int, float] = raw_data.milestone_id
    assignee_id: Union[int, float] = raw_data.assignee_id
    created_by: Union[int, float] = raw_data.created_by
    title: str = raw_data.title
    description: str = raw_data.description
    category: str = raw_data.category
    stage: str = raw_data.stage
    priority: str = raw_data.priority
    estimated_hours: float = raw_data.estimated_hours
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    completed_at_dt: str = convert_to_datetime(raw_data.completed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))
    tasks_edited_record = query.first()

    if tasks_edited_record:
        for key, value in {
            "id": id,
            "stage": stage,
            "title": title,
            "category": category,
            "priority": priority,
            "created_by": created_by,
            "project_id": project_id,
            "assignee_id": assignee_id,
            "description": description,
            "due_date_dt": due_date_dt,
            "milestone_id": milestone_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "completed_at_dt": completed_at_dt,
            "estimated_hours": estimated_hours,
        }.items():
            setattr(tasks_edited_record, key, value)

        db.commit()

        db.refresh(tasks_edited_record)

        tasks_edited_record = (
            tasks_edited_record.to_dict()
            if hasattr(tasks_edited_record, "to_dict")
            else vars(tasks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_edited_record": tasks_edited_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def delete_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        tasks_deleted = record_to_delete.to_dict()
    else:
        tasks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_deleted": tasks_deleted},
    }
    return res


async def get_task_stage_history(
    request: Request,
    db: Session,
):

    query = db.query(models.TaskStageHistory)

    task_stage_history_all = query.all()
    task_stage_history_all = (
        [new_data.to_dict() for new_data in task_stage_history_all]
        if task_stage_history_all
        else task_stage_history_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_stage_history_all": task_stage_history_all},
    }
    return res


async def get_task_stage_history_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TaskStageHistory)
    query = query.filter(and_(models.TaskStageHistory.id == id))

    task_stage_history_one = query.first()

    task_stage_history_one = (
        (
            task_stage_history_one.to_dict()
            if hasattr(task_stage_history_one, "to_dict")
            else vars(task_stage_history_one)
        )
        if task_stage_history_one
        else task_stage_history_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_stage_history_one": task_stage_history_one},
    }
    return res


async def post_task_stage_history(
    request: Request,
    db: Session,
    raw_data: schemas.PostTaskStageHistory,
):
    task_id: Union[int, float] = raw_data.task_id
    changed_by: Union[int, float] = raw_data.changed_by
    from_stage: str = raw_data.from_stage
    to_stage: str = raw_data.to_stage
    changed_at_dt: str = convert_to_datetime(raw_data.changed_at_dt)

    record_to_be_added = {
        "task_id": task_id,
        "to_stage": to_stage,
        "changed_by": changed_by,
        "from_stage": from_stage,
        "changed_at_dt": changed_at_dt,
    }
    new_task_stage_history = models.TaskStageHistory(**record_to_be_added)
    db.add(new_task_stage_history)
    db.commit()
    db.refresh(new_task_stage_history)
    task_stage_history_inserted_record = new_task_stage_history.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "task_stage_history_inserted_record": task_stage_history_inserted_record
        },
    }
    return res


async def put_task_stage_history_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTaskStageHistoryId,
):
    id: str = raw_data.id
    task_id: Union[int, float] = raw_data.task_id
    changed_by: Union[int, float] = raw_data.changed_by
    from_stage: str = raw_data.from_stage
    to_stage: str = raw_data.to_stage
    changed_at_dt: str = convert_to_datetime(raw_data.changed_at_dt)

    query = db.query(models.TaskStageHistory)
    query = query.filter(and_(models.TaskStageHistory.id == id))
    task_stage_history_edited_record = query.first()

    if task_stage_history_edited_record:
        for key, value in {
            "id": id,
            "task_id": task_id,
            "to_stage": to_stage,
            "changed_by": changed_by,
            "from_stage": from_stage,
            "changed_at_dt": changed_at_dt,
        }.items():
            setattr(task_stage_history_edited_record, key, value)

        db.commit()

        db.refresh(task_stage_history_edited_record)

        task_stage_history_edited_record = (
            task_stage_history_edited_record.to_dict()
            if hasattr(task_stage_history_edited_record, "to_dict")
            else vars(task_stage_history_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_stage_history_edited_record": task_stage_history_edited_record},
    }
    return res


async def delete_task_stage_history_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TaskStageHistory)
    query = query.filter(and_(models.TaskStageHistory.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        task_stage_history_deleted = record_to_delete.to_dict()
    else:
        task_stage_history_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_stage_history_deleted": task_stage_history_deleted},
    }
    return res


async def get_delivery_analytics_snapshots(
    request: Request,
    db: Session,
):

    query = db.query(models.DeliveryAnalyticsSnapshots)

    delivery_analytics_snapshots_all = query.all()
    delivery_analytics_snapshots_all = (
        [new_data.to_dict() for new_data in delivery_analytics_snapshots_all]
        if delivery_analytics_snapshots_all
        else delivery_analytics_snapshots_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"delivery_analytics_snapshots_all": delivery_analytics_snapshots_all},
    }
    return res


async def get_delivery_analytics_snapshots_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DeliveryAnalyticsSnapshots)
    query = query.filter(and_(models.DeliveryAnalyticsSnapshots.id == id))

    delivery_analytics_snapshots_one = query.first()

    delivery_analytics_snapshots_one = (
        (
            delivery_analytics_snapshots_one.to_dict()
            if hasattr(delivery_analytics_snapshots_one, "to_dict")
            else vars(delivery_analytics_snapshots_one)
        )
        if delivery_analytics_snapshots_one
        else delivery_analytics_snapshots_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"delivery_analytics_snapshots_one": delivery_analytics_snapshots_one},
    }
    return res


async def post_delivery_analytics_snapshots(
    request: Request,
    db: Session,
    raw_data: schemas.PostDeliveryAnalyticsSnapshots,
):
    project_id: Union[int, float] = raw_data.project_id
    snapshot_date: str = convert_to_datetime(raw_data.snapshot_date)
    total_tasks: Union[int, float] = raw_data.total_tasks
    completed_tasks: Union[int, float] = raw_data.completed_tasks
    on_time_deliveries: Union[int, float] = raw_data.on_time_deliveries
    late_deliveries: Union[int, float] = raw_data.late_deliveries
    avg_cycle_time_hours: float = raw_data.avg_cycle_time_hours
    bottleneck_stage: str = raw_data.bottleneck_stage
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "project_id": project_id,
        "total_tasks": total_tasks,
        "created_at_dt": created_at_dt,
        "snapshot_date": snapshot_date,
        "completed_tasks": completed_tasks,
        "late_deliveries": late_deliveries,
        "bottleneck_stage": bottleneck_stage,
        "on_time_deliveries": on_time_deliveries,
        "avg_cycle_time_hours": avg_cycle_time_hours,
    }
    new_delivery_analytics_snapshots = models.DeliveryAnalyticsSnapshots(
        **record_to_be_added
    )
    db.add(new_delivery_analytics_snapshots)
    db.commit()
    db.refresh(new_delivery_analytics_snapshots)
    delivery_analytics_snapshots_inserted_record = (
        new_delivery_analytics_snapshots.to_dict()
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "delivery_analytics_snapshots_inserted_record": delivery_analytics_snapshots_inserted_record
        },
    }
    return res


async def put_delivery_analytics_snapshots_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDeliveryAnalyticsSnapshotsId,
):
    id: str = raw_data.id
    project_id: Union[int, float] = raw_data.project_id
    snapshot_date: str = convert_to_datetime(raw_data.snapshot_date)
    total_tasks: Union[int, float] = raw_data.total_tasks
    completed_tasks: Union[int, float] = raw_data.completed_tasks
    on_time_deliveries: Union[int, float] = raw_data.on_time_deliveries
    late_deliveries: Union[int, float] = raw_data.late_deliveries
    avg_cycle_time_hours: float = raw_data.avg_cycle_time_hours
    bottleneck_stage: str = raw_data.bottleneck_stage
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.DeliveryAnalyticsSnapshots)
    query = query.filter(and_(models.DeliveryAnalyticsSnapshots.id == id))
    delivery_analytics_snapshots_edited_record = query.first()

    if delivery_analytics_snapshots_edited_record:
        for key, value in {
            "id": id,
            "project_id": project_id,
            "total_tasks": total_tasks,
            "created_at_dt": created_at_dt,
            "snapshot_date": snapshot_date,
            "completed_tasks": completed_tasks,
            "late_deliveries": late_deliveries,
            "bottleneck_stage": bottleneck_stage,
            "on_time_deliveries": on_time_deliveries,
            "avg_cycle_time_hours": avg_cycle_time_hours,
        }.items():
            setattr(delivery_analytics_snapshots_edited_record, key, value)

        db.commit()

        db.refresh(delivery_analytics_snapshots_edited_record)

        delivery_analytics_snapshots_edited_record = (
            delivery_analytics_snapshots_edited_record.to_dict()
            if hasattr(delivery_analytics_snapshots_edited_record, "to_dict")
            else vars(delivery_analytics_snapshots_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "delivery_analytics_snapshots_edited_record": delivery_analytics_snapshots_edited_record
        },
    }
    return res


async def delete_delivery_analytics_snapshots_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.DeliveryAnalyticsSnapshots)
    query = query.filter(and_(models.DeliveryAnalyticsSnapshots.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        delivery_analytics_snapshots_deleted = record_to_delete.to_dict()
    else:
        delivery_analytics_snapshots_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "delivery_analytics_snapshots_deleted": delivery_analytics_snapshots_deleted
        },
    }
    return res


async def get_milestones(
    request: Request,
    db: Session,
):

    query = db.query(models.Milestones)

    milestones_all = query.all()
    milestones_all = (
        [new_data.to_dict() for new_data in milestones_all]
        if milestones_all
        else milestones_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"milestones_all": milestones_all},
    }
    return res


async def get_milestones_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Milestones)
    query = query.filter(and_(models.Milestones.id == id))

    milestones_one = query.first()

    milestones_one = (
        (
            milestones_one.to_dict()
            if hasattr(milestones_one, "to_dict")
            else vars(milestones_one)
        )
        if milestones_one
        else milestones_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"milestones_one": milestones_one},
    }
    return res


async def post_milestones(
    request: Request,
    db: Session,
    raw_data: schemas.PostMilestones,
):
    project_id: Union[int, float] = raw_data.project_id
    title: str = raw_data.title
    description: str = raw_data.description
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_completed: Union[int, float] = raw_data.is_completed
    completed_at_dt: str = convert_to_datetime(raw_data.completed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "project_id": project_id,
        "description": description,
        "due_date_dt": due_date_dt,
        "is_completed": is_completed,
        "created_at_dt": created_at_dt,
        "completed_at_dt": completed_at_dt,
    }
    new_milestones = models.Milestones(**record_to_be_added)
    db.add(new_milestones)
    db.commit()
    db.refresh(new_milestones)
    milestones_inserted_record = new_milestones.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"milestones_inserted_record": milestones_inserted_record},
    }
    return res


async def put_milestones_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutMilestonesId,
):
    id: str = raw_data.id
    project_id: Union[int, float] = raw_data.project_id
    title: str = raw_data.title
    description: str = raw_data.description
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_completed: Union[int, float] = raw_data.is_completed
    completed_at_dt: str = convert_to_datetime(raw_data.completed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Milestones)
    query = query.filter(and_(models.Milestones.id == id))
    milestones_edited_record = query.first()

    if milestones_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "project_id": project_id,
            "description": description,
            "due_date_dt": due_date_dt,
            "is_completed": is_completed,
            "created_at_dt": created_at_dt,
            "completed_at_dt": completed_at_dt,
        }.items():
            setattr(milestones_edited_record, key, value)

        db.commit()

        db.refresh(milestones_edited_record)

        milestones_edited_record = (
            milestones_edited_record.to_dict()
            if hasattr(milestones_edited_record, "to_dict")
            else vars(milestones_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"milestones_edited_record": milestones_edited_record},
    }
    return res


async def delete_milestones_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Milestones)
    query = query.filter(and_(models.Milestones.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        milestones_deleted = record_to_delete.to_dict()
    else:
        milestones_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"milestones_deleted": milestones_deleted},
    }
    return res


async def get_project_members(
    request: Request,
    db: Session,
):

    query = db.query(models.ProjectMembers)

    project_members_all = query.all()
    project_members_all = (
        [new_data.to_dict() for new_data in project_members_all]
        if project_members_all
        else project_members_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"project_members_all": project_members_all},
    }
    return res


async def get_project_members_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ProjectMembers)
    query = query.filter(and_(models.ProjectMembers.id == id))

    project_members_one = query.first()

    project_members_one = (
        (
            project_members_one.to_dict()
            if hasattr(project_members_one, "to_dict")
            else vars(project_members_one)
        )
        if project_members_one
        else project_members_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"project_members_one": project_members_one},
    }
    return res


async def post_project_members(
    request: Request,
    db: Session,
    raw_data: schemas.PostProjectMembers,
):
    project_id: Union[int, float] = raw_data.project_id
    user_id: Union[int, float] = raw_data.user_id
    joined_at_dt: str = convert_to_datetime(raw_data.joined_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "project_id": project_id,
        "joined_at_dt": joined_at_dt,
    }
    new_project_members = models.ProjectMembers(**record_to_be_added)
    db.add(new_project_members)
    db.commit()
    db.refresh(new_project_members)
    project_members_inserted_record = new_project_members.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"project_members_inserted_record": project_members_inserted_record},
    }
    return res


async def put_project_members_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProjectMembersId,
):
    id: str = raw_data.id
    project_id: Union[int, float] = raw_data.project_id
    user_id: Union[int, float] = raw_data.user_id
    joined_at_dt: str = convert_to_datetime(raw_data.joined_at_dt)

    query = db.query(models.ProjectMembers)
    query = query.filter(and_(models.ProjectMembers.id == id))
    project_members_edited_record = query.first()

    if project_members_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "project_id": project_id,
            "joined_at_dt": joined_at_dt,
        }.items():
            setattr(project_members_edited_record, key, value)

        db.commit()

        db.refresh(project_members_edited_record)

        project_members_edited_record = (
            project_members_edited_record.to_dict()
            if hasattr(project_members_edited_record, "to_dict")
            else vars(project_members_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"project_members_edited_record": project_members_edited_record},
    }
    return res


async def delete_project_members_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ProjectMembers)
    query = query.filter(and_(models.ProjectMembers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        project_members_deleted = record_to_delete.to_dict()
    else:
        project_members_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"project_members_deleted": project_members_deleted},
    }
    return res


async def get_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.Notifications)

    notifications_all = query.all()
    notifications_all = (
        [new_data.to_dict() for new_data in notifications_all]
        if notifications_all
        else notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_all": notifications_all},
    }
    return res


async def get_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    notifications_one = query.first()

    notifications_one = (
        (
            notifications_one.to_dict()
            if hasattr(notifications_one, "to_dict")
            else vars(notifications_one)
        )
        if notifications_one
        else notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_one": notifications_one},
    }
    return res


async def post_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotifications,
):
    recipient_id: Union[int, float] = raw_data.recipient_id
    task_id: Union[int, float] = raw_data.task_id
    project_id: Union[int, float] = raw_data.project_id
    type: str = raw_data.type
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "type": type,
        "is_read": is_read,
        "message": message,
        "task_id": task_id,
        "project_id": project_id,
        "recipient_id": recipient_id,
        "created_at_dt": created_at_dt,
    }
    new_notifications = models.Notifications(**record_to_be_added)
    db.add(new_notifications)
    db.commit()
    db.refresh(new_notifications)
    notifications_inserted_record = new_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_inserted_record": notifications_inserted_record},
    }
    return res


async def put_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationsId,
):
    id: str = raw_data.id
    recipient_id: Union[int, float] = raw_data.recipient_id
    task_id: Union[int, float] = raw_data.task_id
    project_id: Union[int, float] = raw_data.project_id
    type: str = raw_data.type
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "type": type,
            "is_read": is_read,
            "message": message,
            "task_id": task_id,
            "project_id": project_id,
            "recipient_id": recipient_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(notifications_edited_record, key, value)

        db.commit()

        db.refresh(notifications_edited_record)

        notifications_edited_record = (
            notifications_edited_record.to_dict()
            if hasattr(notifications_edited_record, "to_dict")
            else vars(notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_edited_record": notifications_edited_record},
    }
    return res


async def delete_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notifications_deleted = record_to_delete.to_dict()
    else:
        notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_deleted": notifications_deleted},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    avatar_url: str = raw_data.avatar_url
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "role": role,
        "user_id": user_id,
        "avatar_url": avatar_url,
        "created_at_dt": created_at_dt,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    avatar_url: str = raw_data.avatar_url
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "role": role,
            "user_id": user_id,
            "avatar_url": avatar_url,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def get_comments(
    request: Request,
    db: Session,
):

    query = db.query(models.Comments)

    comments_all = query.all()
    comments_all = (
        [new_data.to_dict() for new_data in comments_all]
        if comments_all
        else comments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_all": comments_all},
    }
    return res


async def get_comments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Comments)
    query = query.filter(and_(models.Comments.id == id))

    comments_one = query.first()

    comments_one = (
        (
            comments_one.to_dict()
            if hasattr(comments_one, "to_dict")
            else vars(comments_one)
        )
        if comments_one
        else comments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_one": comments_one},
    }
    return res


async def post_comments(
    request: Request,
    db: Session,
    raw_data: schemas.PostComments,
):
    task_id: Union[int, float] = raw_data.task_id
    author_id: Union[int, float] = raw_data.author_id
    body: str = raw_data.body
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "body": body,
        "task_id": task_id,
        "author_id": author_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_comments = models.Comments(**record_to_be_added)
    db.add(new_comments)
    db.commit()
    db.refresh(new_comments)
    comments_inserted_record = new_comments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_inserted_record": comments_inserted_record},
    }
    return res


async def put_comments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCommentsId,
):
    id: str = raw_data.id
    task_id: Union[int, float] = raw_data.task_id
    author_id: Union[int, float] = raw_data.author_id
    body: str = raw_data.body
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Comments)
    query = query.filter(and_(models.Comments.id == id))
    comments_edited_record = query.first()

    if comments_edited_record:
        for key, value in {
            "id": id,
            "body": body,
            "task_id": task_id,
            "author_id": author_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(comments_edited_record, key, value)

        db.commit()

        db.refresh(comments_edited_record)

        comments_edited_record = (
            comments_edited_record.to_dict()
            if hasattr(comments_edited_record, "to_dict")
            else vars(comments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_edited_record": comments_edited_record},
    }
    return res


async def delete_comments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Comments)
    query = query.filter(and_(models.Comments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        comments_deleted = record_to_delete.to_dict()
    else:
        comments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_deleted": comments_deleted},
    }
    return res


async def get_projects(
    request: Request,
    db: Session,
):

    query = db.query(models.Projects)

    projects_all = query.all()
    projects_all = (
        [new_data.to_dict() for new_data in projects_all]
        if projects_all
        else projects_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"projects_all": projects_all},
    }
    return res


async def get_projects_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Projects)
    query = query.filter(and_(models.Projects.id == id))

    projects_one = query.first()

    projects_one = (
        (
            projects_one.to_dict()
            if hasattr(projects_one, "to_dict")
            else vars(projects_one)
        )
        if projects_one
        else projects_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"projects_one": projects_one},
    }
    return res


async def post_projects(
    request: Request,
    db: Session,
    raw_data: schemas.PostProjects,
):
    owner_id: Union[int, float] = raw_data.owner_id
    title: str = raw_data.title
    description: str = raw_data.description
    status: str = raw_data.status
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "status": status,
        "owner_id": owner_id,
        "description": description,
        "due_date_dt": due_date_dt,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_projects = models.Projects(**record_to_be_added)
    db.add(new_projects)
    db.commit()
    db.refresh(new_projects)
    projects_inserted_record = new_projects.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"projects_inserted_record": projects_inserted_record},
    }
    return res


async def put_projects_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProjectsId,
):
    id: str = raw_data.id
    owner_id: Union[int, float] = raw_data.owner_id
    title: str = raw_data.title
    description: str = raw_data.description
    status: str = raw_data.status
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Projects)
    query = query.filter(and_(models.Projects.id == id))
    projects_edited_record = query.first()

    if projects_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "status": status,
            "owner_id": owner_id,
            "description": description,
            "due_date_dt": due_date_dt,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(projects_edited_record, key, value)

        db.commit()

        db.refresh(projects_edited_record)

        projects_edited_record = (
            projects_edited_record.to_dict()
            if hasattr(projects_edited_record, "to_dict")
            else vars(projects_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"projects_edited_record": projects_edited_record},
    }
    return res


async def delete_projects_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Projects)
    query = query.filter(and_(models.Projects.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        projects_deleted = record_to_delete.to_dict()
    else:
        projects_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"projects_deleted": projects_deleted},
    }
    return res


async def get_task_templates(
    request: Request,
    db: Session,
):

    query = db.query(models.TaskTemplates)

    task_templates_all = query.all()
    task_templates_all = (
        [new_data.to_dict() for new_data in task_templates_all]
        if task_templates_all
        else task_templates_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_templates_all": task_templates_all},
    }
    return res


async def get_task_templates_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TaskTemplates)
    query = query.filter(and_(models.TaskTemplates.id == id))

    task_templates_one = query.first()

    task_templates_one = (
        (
            task_templates_one.to_dict()
            if hasattr(task_templates_one, "to_dict")
            else vars(task_templates_one)
        )
        if task_templates_one
        else task_templates_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_templates_one": task_templates_one},
    }
    return res


async def post_task_templates(
    request: Request,
    db: Session,
    raw_data: schemas.PostTaskTemplates,
):
    created_by: Union[int, float] = raw_data.created_by
    title: str = raw_data.title
    description: str = raw_data.description
    category: str = raw_data.category
    priority: str = raw_data.priority
    estimated_hours: float = raw_data.estimated_hours
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "category": category,
        "priority": priority,
        "created_by": created_by,
        "description": description,
        "created_at_dt": created_at_dt,
        "estimated_hours": estimated_hours,
    }
    new_task_templates = models.TaskTemplates(**record_to_be_added)
    db.add(new_task_templates)
    db.commit()
    db.refresh(new_task_templates)
    task_templates_inserted_record = new_task_templates.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_templates_inserted_record": task_templates_inserted_record},
    }
    return res


async def put_task_templates_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTaskTemplatesId,
):
    id: str = raw_data.id
    created_by: Union[int, float] = raw_data.created_by
    title: str = raw_data.title
    description: str = raw_data.description
    category: str = raw_data.category
    priority: str = raw_data.priority
    estimated_hours: float = raw_data.estimated_hours
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.TaskTemplates)
    query = query.filter(and_(models.TaskTemplates.id == id))
    task_templates_edited_record = query.first()

    if task_templates_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "category": category,
            "priority": priority,
            "created_by": created_by,
            "description": description,
            "created_at_dt": created_at_dt,
            "estimated_hours": estimated_hours,
        }.items():
            setattr(task_templates_edited_record, key, value)

        db.commit()

        db.refresh(task_templates_edited_record)

        task_templates_edited_record = (
            task_templates_edited_record.to_dict()
            if hasattr(task_templates_edited_record, "to_dict")
            else vars(task_templates_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_templates_edited_record": task_templates_edited_record},
    }
    return res


async def delete_task_templates_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.TaskTemplates)
    query = query.filter(and_(models.TaskTemplates.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        task_templates_deleted = record_to_delete.to_dict()
    else:
        task_templates_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"task_templates_deleted": task_templates_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJob24uMTFtbjI0QGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogImVmNmQ3MWZlMDBkMjQwZDFiYjRlNjFjZTRkMDlmZWEyIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogImVmNmQ3MWZlMDBkMjQwZDFiYjRlNjFjZTRkMDlmZWEyIiwgInNpZ251cF9xdWVzdGlvbiI6IDAsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzc5MzU0MzI3LCAiZXhwaXJ5X3RpbWUiOiAxNzc5MzU0MzI3fXI7AWj1wt61gVMMUl9N8Vormm4P_3Tz4QXWHcjTCik_bG76j0fGe2DPJQAlCVcVREnGt3Ia2S7P0XZPnKe77go",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_3b0d646ba9ee4f91a0fe00780d5bf3bb",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """D6tGwfzlB3nuM8TWb-KA4lxJngN2MgyEXGLjo68UxME="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """D6tGwfzlB3nuM8TWb-KA4lxJngN2MgyEXGLjo68UxME="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """D6tGwfzlB3nuM8TWb-KA4lxJngN2MgyEXGLjo68UxME=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
