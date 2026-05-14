from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Attachments(BaseModel):
    task_id: int
    uploaded_by: int
    file_name: str
    file_url: str
    file_size_bytes: Optional[Union[int, float]]=None
    mime_type: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadAttachments(BaseModel):
    task_id: int
    uploaded_by: int
    file_name: str
    file_url: str
    file_size_bytes: Optional[Union[int, float]]=None
    mime_type: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Comments(BaseModel):
    task_id: int
    author_id: int
    body: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadComments(BaseModel):
    task_id: int
    author_id: int
    body: str
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class DeliveryAnalyticsSnapshots(BaseModel):
    project_id: Optional[Union[int, float]]=None
    snapshot_date: str
    total_tasks: int
    completed_tasks: int
    on_time_deliveries: int
    late_deliveries: int
    avg_cycle_time_hours: Optional[float]=None
    bottleneck_stage: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadDeliveryAnalyticsSnapshots(BaseModel):
    project_id: Optional[Union[int, float]]=None
    snapshot_date: str
    total_tasks: int
    completed_tasks: int
    on_time_deliveries: int
    late_deliveries: int
    avg_cycle_time_hours: Optional[float]=None
    bottleneck_stage: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Milestones(BaseModel):
    project_id: int
    title: str
    description: Optional[str]=None
    due_date_dt: Optional[Any]=None
    is_completed: int
    completed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadMilestones(BaseModel):
    project_id: int
    title: str
    description: Optional[str]=None
    due_date_dt: Optional[Any]=None
    is_completed: int
    completed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    recipient_id: int
    task_id: Optional[Union[int, float]]=None
    project_id: Optional[Union[int, float]]=None
    type: str
    message: str
    is_read: int
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    recipient_id: int
    task_id: Optional[Union[int, float]]=None
    project_id: Optional[Union[int, float]]=None
    type: str
    message: str
    is_read: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: int
    name: str
    avatar_url: Optional[str]=None
    role: str
    created_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: int
    name: str
    avatar_url: Optional[str]=None
    role: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ProjectMembers(BaseModel):
    project_id: int
    user_id: int
    joined_at_dt: Optional[Any]=None


class ReadProjectMembers(BaseModel):
    project_id: int
    user_id: int
    joined_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Projects(BaseModel):
    owner_id: int
    title: str
    description: Optional[str]=None
    status: str
    due_date_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadProjects(BaseModel):
    owner_id: int
    title: str
    description: Optional[str]=None
    status: str
    due_date_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class TaskStageHistory(BaseModel):
    task_id: int
    changed_by: int
    from_stage: Optional[str]=None
    to_stage: str
    changed_at_dt: Optional[Any]=None


class ReadTaskStageHistory(BaseModel):
    task_id: int
    changed_by: int
    from_stage: Optional[str]=None
    to_stage: str
    changed_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class TaskTemplates(BaseModel):
    created_by: int
    title: str
    description: Optional[str]=None
    category: str
    priority: str
    estimated_hours: Optional[float]=None
    created_at_dt: Optional[Any]=None


class ReadTaskTemplates(BaseModel):
    created_by: int
    title: str
    description: Optional[str]=None
    category: str
    priority: str
    estimated_hours: Optional[float]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Tasks(BaseModel):
    project_id: int
    milestone_id: Optional[Union[int, float]]=None
    assignee_id: Optional[Union[int, float]]=None
    created_by: int
    title: str
    description: Optional[str]=None
    category: str
    stage: str
    priority: str
    estimated_hours: Optional[float]=None
    due_date_dt: Optional[Any]=None
    completed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadTasks(BaseModel):
    project_id: int
    milestone_id: Optional[Union[int, float]]=None
    assignee_id: Optional[Union[int, float]]=None
    created_by: int
    title: str
    description: Optional[str]=None
    category: str
    stage: str
    priority: str
    estimated_hours: Optional[float]=None
    due_date_dt: Optional[Any]=None
    completed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostAttachments(BaseModel):
    task_id: Union[int, float] = Field(...)
    uploaded_by: Union[int, float] = Field(...)
    file_name: str = Field(..., max_length=255)
    file_url: str = Field(..., max_length=1000)
    file_size_bytes: Optional[Union[int, float]]=None
    mime_type: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAttachmentsId(BaseModel):
    id: str = Field(..., max_length=100)
    task_id: Union[int, float] = Field(...)
    uploaded_by: Union[int, float] = Field(...)
    file_name: str = Field(..., max_length=255)
    file_url: str = Field(..., max_length=1000)
    file_size_bytes: Optional[Union[int, float]]=None
    mime_type: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTasks(BaseModel):
    project_id: Union[int, float] = Field(...)
    milestone_id: Optional[Union[int, float]]=None
    assignee_id: Optional[Union[int, float]]=None
    created_by: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    category: str = Field(..., max_length=20)
    stage: str = Field(..., max_length=20)
    priority: str = Field(..., max_length=20)
    estimated_hours: Optional[Any]=None
    due_date_dt: Optional[str]=None
    completed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTasksId(BaseModel):
    id: str = Field(..., max_length=100)
    project_id: Union[int, float] = Field(...)
    milestone_id: Optional[Union[int, float]]=None
    assignee_id: Optional[Union[int, float]]=None
    created_by: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    category: str = Field(..., max_length=20)
    stage: str = Field(..., max_length=20)
    priority: str = Field(..., max_length=20)
    estimated_hours: Optional[Any]=None
    due_date_dt: Optional[str]=None
    completed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTaskStageHistory(BaseModel):
    task_id: Union[int, float] = Field(...)
    changed_by: Union[int, float] = Field(...)
    from_stage: Optional[str]=None
    to_stage: str = Field(..., max_length=20)
    changed_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTaskStageHistoryId(BaseModel):
    id: str = Field(..., max_length=100)
    task_id: Union[int, float] = Field(...)
    changed_by: Union[int, float] = Field(...)
    from_stage: Optional[str]=None
    to_stage: str = Field(..., max_length=20)
    changed_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDeliveryAnalyticsSnapshots(BaseModel):
    project_id: Optional[Union[int, float]]=None
    snapshot_date: str = Field(..., max_length=100)
    total_tasks: Union[int, float] = Field(...)
    completed_tasks: Union[int, float] = Field(...)
    on_time_deliveries: Union[int, float] = Field(...)
    late_deliveries: Union[int, float] = Field(...)
    avg_cycle_time_hours: Optional[Any]=None
    bottleneck_stage: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDeliveryAnalyticsSnapshotsId(BaseModel):
    id: str = Field(..., max_length=100)
    project_id: Optional[Union[int, float]]=None
    snapshot_date: str = Field(..., max_length=100)
    total_tasks: Union[int, float] = Field(...)
    completed_tasks: Union[int, float] = Field(...)
    on_time_deliveries: Union[int, float] = Field(...)
    late_deliveries: Union[int, float] = Field(...)
    avg_cycle_time_hours: Optional[Any]=None
    bottleneck_stage: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostMilestones(BaseModel):
    project_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    due_date_dt: Optional[str]=None
    is_completed: Union[int, float] = Field(...)
    completed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutMilestonesId(BaseModel):
    id: str = Field(..., max_length=100)
    project_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    due_date_dt: Optional[str]=None
    is_completed: Union[int, float] = Field(...)
    completed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProjectMembers(BaseModel):
    project_id: Union[int, float] = Field(...)
    user_id: Union[int, float] = Field(...)
    joined_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProjectMembersId(BaseModel):
    id: str = Field(..., max_length=100)
    project_id: Union[int, float] = Field(...)
    user_id: Union[int, float] = Field(...)
    joined_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostNotifications(BaseModel):
    recipient_id: Union[int, float] = Field(...)
    task_id: Optional[Union[int, float]]=None
    project_id: Optional[Union[int, float]]=None
    type: str = Field(..., max_length=50)
    message: str = Field(..., max_length=100)
    is_read: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    recipient_id: Union[int, float] = Field(...)
    task_id: Optional[Union[int, float]]=None
    project_id: Optional[Union[int, float]]=None
    type: str = Field(..., max_length=50)
    message: str = Field(..., max_length=100)
    is_read: Union[int, float] = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    avatar_url: Optional[str]=None
    role: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    name: str = Field(..., max_length=100)
    avatar_url: Optional[str]=None
    role: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostComments(BaseModel):
    task_id: Union[int, float] = Field(...)
    author_id: Union[int, float] = Field(...)
    body: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCommentsId(BaseModel):
    id: str = Field(..., max_length=100)
    task_id: Union[int, float] = Field(...)
    author_id: Union[int, float] = Field(...)
    body: str = Field(..., max_length=100)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProjects(BaseModel):
    owner_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    status: str = Field(..., max_length=20)
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProjectsId(BaseModel):
    id: str = Field(..., max_length=100)
    owner_id: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    status: str = Field(..., max_length=20)
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTaskTemplates(BaseModel):
    created_by: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    category: str = Field(..., max_length=20)
    priority: str = Field(..., max_length=20)
    estimated_hours: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTaskTemplatesId(BaseModel):
    id: str = Field(..., max_length=100)
    created_by: Union[int, float] = Field(...)
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    category: str = Field(..., max_length=20)
    priority: str = Field(..., max_length=20)
    estimated_hours: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetAttachmentsIdQueryParams(BaseModel):
    """Query parameter validation for get_attachments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAttachmentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_attachments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTasksIdQueryParams(BaseModel):
    """Query parameter validation for get_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTasksIdQueryParams(BaseModel):
    """Query parameter validation for delete_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTaskStageHistoryIdQueryParams(BaseModel):
    """Query parameter validation for get_task_stage_history_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTaskStageHistoryIdQueryParams(BaseModel):
    """Query parameter validation for delete_task_stage_history_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetDeliveryAnalyticsSnapshotsIdQueryParams(BaseModel):
    """Query parameter validation for get_delivery_analytics_snapshots_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDeliveryAnalyticsSnapshotsIdQueryParams(BaseModel):
    """Query parameter validation for delete_delivery_analytics_snapshots_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetMilestonesIdQueryParams(BaseModel):
    """Query parameter validation for get_milestones_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteMilestonesIdQueryParams(BaseModel):
    """Query parameter validation for delete_milestones_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProjectMembersIdQueryParams(BaseModel):
    """Query parameter validation for get_project_members_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProjectMembersIdQueryParams(BaseModel):
    """Query parameter validation for delete_project_members_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCommentsIdQueryParams(BaseModel):
    """Query parameter validation for get_comments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCommentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_comments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProjectsIdQueryParams(BaseModel):
    """Query parameter validation for get_projects_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProjectsIdQueryParams(BaseModel):
    """Query parameter validation for delete_projects_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTaskTemplatesIdQueryParams(BaseModel):
    """Query parameter validation for get_task_templates_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTaskTemplatesIdQueryParams(BaseModel):
    """Query parameter validation for delete_task_templates_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
