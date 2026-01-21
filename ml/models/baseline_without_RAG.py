import os
import time
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request, Body
from langfuse import observe, propagate_attributes
from langfuse.openai import OpenAI
from ml.models.rag_simularity import retrieve_courses

from .prompt_templates import ZERO_SHOT, EDIT_EDUCATION_PLAN
from .schemas import EducationPlan

load_dotenv()

openai_api_key = os.environ.get("OPENAI_API_KEY")
client = OpenAI(api_key=openai_api_key)


class BaselineEduModel:
    """
    Модель генерации образовательной траектории на 6 месяцев.
    Использует OpenAI + Langfuse + Structure Output.
    """

    def __init__(self, model_name="gpt-4.1", temperature=0.87):
        self.model_name = model_name
        self.temperature = temperature

    # ------------------------------------------------------------------
    # ГЕНЕРАЦИЯ ОБРАЗОВАТЕЛЬНОЙ ТРАЕКТОРИИ
    # ------------------------------------------------------------------
    @observe(as_type="generation")
    def generate(
            self,
            user_data: dict,
            user_id: str = "anonymous",
            edit_request: str = None,
            retries: int = 3,
            delay: int = 3,
    ) -> dict:
        """
        Генерация образовательного плана на 6 месяцев с Structure Output с RAG.
        """

        try:
            # Подставляем в шаблон в зависимости от того, редактируем ли план
            if edit_request:
                related_courses_dict = retrieve_courses(edit_request)

                # формируем список курсов как список словарей
                recommended_resources_list = [
                    {
                        "title": c["title"],
                        "link": c["link"],
                        "level": c["level"]
                    }
                    for c in related_courses_dict.get("recommended_resources", [])
                ]
                prompt = EDIT_EDUCATION_PLAN.format(
                    current_plan=user_data,
                    edit_request=edit_request,
                )
            else:
                # ---- RAG-интеграция (БЕЗ ВЕКТОРНОГО ПОИСКА) ----
                # Формируем полный профиль для генерации курсов
                profile_str = f"""
Цель обучения: {user_data.get('goal', '')}
Интересы: {user_data.get('interests', '')}
Текущие навыки: {user_data.get('skills', '')}
Бюджет: {user_data.get('budget', '')}
Занятость: {user_data.get('employment', '')}
Предпочтения в обучении: {user_data.get('learning_preference', '')}
Класс: {user_data.get('grade', '')}
                """.strip()

                print("Полный профиль пользователя для генерации курсов:", profile_str)

                related_courses_dict = retrieve_courses(profile_str)

                # формируем список курсов как список словарей
                recommended_resources_list = [
                    {
                        "title": c["title"],
                        "link": c["link"],
                        "level": c["level"]
                    }
                    for c in related_courses_dict.get("recommended_resources", [])  # Изменено с recommended_resources на courses
                ]
                prompt = ZERO_SHOT.format(
                    **user_data,
                )

            print("Prompt для LLM:\n", prompt)

            raw_output = ""
            with propagate_attributes(user_id=str(user_id)):
                for attempt in range(1, retries + 1):
                    try:
                        # Синхронный вызов LLM
                        response = client.chat.completions.create(
                            model=self.model_name,
                            messages=[
                                {"role": "system", "content": "Ты профессиональный образовательный наставник."},
                                {"role": "user", "content": prompt},
                            ],
                            temperature=self.temperature,
                            response_format={
                                "type": "json_schema",
                                "json_schema": {
                                    "name": "EducationPlan",
                                    "schema": EducationPlan.model_json_schema(),
                                },
                            },
                        )

                        content = response.choices[0].message.content

                        # Парсим результат
                        if isinstance(content, str):
                            parsed = EducationPlan.model_validate_json(content)
                        else:
                            parsed = EducationPlan(**content)

                        plan_dict = parsed.model_dump()
                        # ---- добавляем курсы в итоговый JSON ----
                        plan_dict['recommended_resources'] = recommended_resources_list

                        print("✅ Образовательный план успешно сгенерирован")
                        print(plan_dict)
                        return plan_dict

                    except Exception as e:
                        print(f"❌ Ошибка генерации образовательного плана (попытка {attempt}/{retries}): {e}")
                        if attempt < retries:
                            time.sleep(delay)
                        else:
                            return {
                                "error": str(e),
                                "raw_output": raw_output,
                            }
        except HTTPException:
            raise
        except Exception as e:
            print(f"Критическая ошибка в generate_education_plan: {e}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=400, detail=str(e))


baseline_edu_model = BaselineEduModel()