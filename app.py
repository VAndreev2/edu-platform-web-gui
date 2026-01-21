import os
import uuid
from fastapi import FastAPI, HTTPException, Query, Request, Body
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, field_validator
from ml.models.baseline import baseline_edu_model
from ml.models.schemas import EducationPlan
from langfuse import propagate_attributes
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from threading import Lock
from datetime import datetime


app = FastAPI(title="Education Path LLM API")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

generated_plans = {}
plans_lock = Lock()
# ---------------------------------
# Модель данных пользователя
# ---------------------------------
class UserData(BaseModel):
    goal: str
    interests: str
    budget: str
    employment: str
    skills: str
    learning_preference: str
    grade: str

@app.get("/", response_class=HTMLResponse)
def read_index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/form", response_class=HTMLResponse)
def form_page(request: Request):
    return templates.TemplateResponse(
        "form.html",
        {"request": request}
    )

@app.get("/progress", response_class=HTMLResponse)
def progress_page(request: Request):
    plan_id = request.cookies.get("plan_id")

    if not plan_id:
        return templates.TemplateResponse("no-plan.html", {"request": request})

    data = generated_plans.get(plan_id)
    if not data:
        return templates.TemplateResponse("no-plan.html", {"request": request})

    # -------------------------------
    # ЛЕНИВАЯ генерация progress
    # -------------------------------
    if "progress" not in data:
        progress = baseline_edu_model.generate_progress(
            plan=data["plan"],
            user_request=data["user_request"],
            grade=data["user_request"]["grade"],
        )
        data["progress"] = progress

    return templates.TemplateResponse(
        "progress.html",
        {
            "request": request,
            "plan": data["plan"],
            "progress": data["progress"],
            "user_request": data["user_request"],
            "generated_at": datetime.now(),
        }
    )

# ------------------ JSON вывод progress ------------------
@app.get("/progress/json/current", response_class=JSONResponse)
def get_current_progress_json(request: Request):
    plan_id = request.cookies.get("plan_id")
    if not plan_id:
        raise HTTPException(status_code=404, detail="Прогресс не найден")

    data = generated_plans.get(plan_id)
    if not data:
        raise HTTPException(status_code=404, detail="Прогресс не найден")

    if "progress" not in data:
        raise HTTPException(
            status_code=404,
            detail="Прогресс еще не сгенерирован"
        )

    return JSONResponse(content=data["progress"])

# @app.get("/trajectory/", response_class=HTMLResponse)
# def show_trajectory(request: Request, plan_id: str):
#     # допустим, у тебя есть словарь или база с plan_id -> план
#     plan = generated_plans.get(plan_id)  # generated_plans = глобальный словарь для примера
#     if not plan:
#         return HTMLResponse("План не найден", status_code=404)
#     return templates.TemplateResponse("trajectory.html", {"request": request, **plan})
# ---------------------------------
# Эндпоинт генерации образовательного плана
# ---------------------------------
@app.post(
    "/education-path/generate/",
    response_model=dict,
    summary="Генерация образовательной траектории",
    description="Принимает параметры пользователя и возвращает JSON с образовательным планом на 6 месяцев",
    response_description="JSON с образовательной траекторией"
)
def generate_education_plan(user_data: UserData, request: Request):
    cleaned_data = user_data.model_dump()
    result = baseline_edu_model.generate(cleaned_data)

    if "error" in result:
        raise HTTPException(status_code=500, detail=result)

    # если у пользователя уже есть plan_id — перезаписываем
    plan_id = request.cookies.get("plan_id") or str(uuid.uuid4())
    with plans_lock:
        generated_plans[plan_id] = {
            "user_request": cleaned_data,
            "plan": result
        }

    response = JSONResponse({"status": "ok"})
    response.set_cookie(
        key="plan_id",
        value=plan_id,
        httponly=True,
        samesite="lax",
    )
    return response
# @app.post("/education-path/edit/")
# def edit_education_plan(plan_id: str, edit_request: str = Body(...)):
#     if plan_id not in generated_plans:
#         raise HTTPException(status_code=404, detail="План не найден")
#
#     base_plan = generated_plans[plan_id]
#     new_plan = baseline_edu_model.generate(
#         user_data=base_plan,
#         user_id="editor",
#         edit_request=edit_request  # передаём изменение
#     )
#
#     generated_plans[plan_id] = new_plan
#     return {"plan": new_plan}



@app.get("/trajectory/", response_class=HTMLResponse)
def show_trajectory(request: Request):
    plan_id = request.cookies.get("plan_id")
    if not plan_id:
        return templates.TemplateResponse("no-plan.html", {"request": request})

    data = generated_plans.get(plan_id)
    if not data:
        return templates.TemplateResponse("no-plan.html", {"request": request})

    plan = data["plan"]  # ← ВАЖНО

    return templates.TemplateResponse(
        "trajectory.html",
        {
            "request": request,
            "plan": plan
        }
    )

# ------------------ JSON вывод ------------------
@app.get("/trajectory/json/current", response_class=JSONResponse)
def get_current_trajectory_json(request: Request):
    plan_id = request.cookies.get("plan_id")
    if not plan_id:
        raise HTTPException(status_code=404, detail="План не найден")

    plan = generated_plans.get(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="План не найден")

    return JSONResponse(content=plan)

@app.get("/trajectory/json/request/current", response_class=JSONResponse)
def get_current_user_request(request: Request):
    plan_id = request.cookies.get("plan_id")
    if not plan_id:
        raise HTTPException(status_code=404, detail="Запрос не найден")

    data = generated_plans.get(plan_id)
    if not data or "user_request" not in data:
        raise HTTPException(status_code=404, detail="Запрос не найден")

    return JSONResponse(content=data["user_request"])

@app.post("/education-path/edit/")
def edit_education_plan(payload: dict):
    """
    payload = {
        "user_prompt": str,
        "current_plan": dict,
        "few_shot": list
    }
    """
    try:
        user_prompt = payload.get("user_prompt", "")
        current_plan = payload.get("current_plan", {})
        few_shot = payload.get("few_shot", [])

        # Тут вызываем твою модель, передавая current_plan + few_shot + пользовательский запрос
        # Например, можно сделать отдельный метод в BaselineEduModel
        new_plan = baseline_edu_model.edit_plan(
            current_plan=current_plan,
            user_prompt=user_prompt,
            few_shot=few_shot
        )

        # Сохраняем новый план с новым plan_id
        plan_id = str(uuid.uuid4())
        generated_plans[plan_id] = new_plan

        return JSONResponse(content=new_plan)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))