from fastapi import FastAPI,Request,HTTPException,Query
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from typing import Optional,Any
from datetime import datetime,UTC
import re

app = FastAPI()

tasks_db = [
    {
        "id": 1, 
        "title": "Thiet ke database Shop AI", 
        "description": "Xay dung bang va toi uu index", 
        "assignee": "QuyDev", 
        "priority": 1, 
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2, 
        "title": "Code bo API Authen", 
        "description": "Trien khai filter verify JWT token", 
        "assignee": "FixerQ", 
        "priority": 2, 
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

class APIResponse(BaseModel): 
    statusCode: int
    message: str
    data: Any | None = None
    error: Any | None = None
    timestamp: datetime
    path: str


class TaskPublicResponse(BaseModel):
    id: int
    title: str
    description: str
    assignee: str
    priority: int
    status: str
    created_at: str

class TaskCreateRequest(BaseModel):
    title: str
    description: str
    assignee: str
    priority: int
    status: str
    created_at: str

class TaskUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee: Optional[str] = None
    priority: Optional[int] = None
    status: Optional[str] = None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    assignee: str
    priority: int
    status: str
    created_at: str

class TaskCreateResponse(BaseModel):
    id: int
    title: str
    description: str
    assignee: str
    priority: int
    status: str
    created_at: str

def api_response(
    statusCode: int,
    message: str,
    data: Any = None,
    error: Any = None,
    path: str = ""
):
    return JSONResponse(
        statusCode = statusCode,
        content=APIResponse(
            statusCode = statusCode,
            message = message,
            data = data,
            error = error,
            timestamp = datetime.now(UTC),
            path = path
        ).model_dump(mode="json")
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError):
    return api_response(
        statusCode=422,
        message="Validation Error",
        error = exc.errors(),
        path = request.url.path
    )


@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    return api_response(
        statusCode=exc.status_code,
        message="Bad request",
        error= exc.detail,
        path= request.url.path
    )


@app.exception_handler(Exception)
def http_exception_handler(request: Request, exc: Exception):
    return api_response(
        statusCode=500,
        message="Internal Server error",
        error= str(exc),
        path= request.url.path
    )


@app.post("/tasks")
def create_task(request:Request, task:TaskCreateRequest):
    
    if any(task.title == t['title'] for t in tasks_db):
        raise HTTPException(409,"ERR-TASK-01: Tiêu đề công việc này đã tồn tại trong nhóm!")

    
    new_id = max((t['id'] for t in tasks_db),default=0)+1

    new_task = {
        "id": new_id,
        **task.model_dump()
    }

    tasks_db.append(new_task)

    return api_response(
        201,"Tạo mới công việc nhóm thành công!",new_task,path=request.url.path
    )

@app.get("/task/{task_id}")
def get_task_detail(request:Request,task_id: Optional[int] | None = None):
    task = [task for task in tasks_db if task['id'] == task_id]

    if not task:
        raise HTTPException(
            404,
            "ERR-TASK-04: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
        )
    

    return api_response(
        200,"Lấy chi tiết công việc thành công",task,path=request.url.path
    )

@app.put("/task/{task_id}")
def update_task_detail(task_update:TaskUpdateRequest,request:Request,task_id: Optional[int] | None = None):
    task = next((t for t in tasks_db if t["id"] == task_id), None)

    if not task:
        raise HTTPException(
            404,
            "ERR-TASK-04: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
        )
    
    if task_update.status.lower() not in ["todo", "in_progress", "done"]:
        raise HTTPException(400,"ERR-TASK-03: Trạng thái công việc cập nhật không đúng quy định!")
    

    task.update(task_update.model_dump(exclude_unset=True))

    return api_response(200,"Cập nhật công việc thành công", task, path=request.url.path)


@app.delete("/task/{task_id}")
def delete_task_detail(request:Request,task_id: Optional[int] | None = None):
    task = next((t for t in tasks_db if t["id"] == task_id), None)

    if not task:
        raise HTTPException(
            404,
            "ERR-TASK-04: Không tìm thấy ID công việc yêu cầu trong hệ thống!"
        )
    
    tasks_db.remove(task)

    return api_response(204,"Xoá công việc thành công",path=request.url.path)


@app.get("/tasks/search")
def search_task(request:Request,keyword: Optional[str] = Query(None),status: Optional[str] = Query(None)):
    result = tasks_db

    if status:
        result = [task for task in result if task['status'] == status.lower()]

    if keyword:
        pattern = re.compile(keyword,re.IGNORECASE)

        result = [
            task for task in result
            if pattern.search(task['title']) or pattern.search(task['assignee'])
        ]

    return api_response(
        200,
        "Tìm kiếm thành công", result , path=request.url.path
    )
