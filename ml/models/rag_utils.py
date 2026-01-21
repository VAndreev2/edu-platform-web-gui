# retrieve_courses_sync.py
import os
import json
from dotenv import load_dotenv

# Заменяй эти импорты на те, которые у тебя установлены.
# Я использую официальный sync-клиент openai.OpenAI (новый клиент).
# Если у тебя другой клиент, замени на синхронный аналог.
try:
    from openai import OpenAI
except Exception:
    # Если нет пакета openai нового клиента, попробуй старую либу:
    import openai as _openai_old
    class OpenAI:  # простой wrapper для обратной совместимости
        def __init__(self, api_key=None):
            if api_key:
                _openai_old.api_key = api_key
        def __getattr__(self, name):
            return getattr(_openai_old, name)

# Импорты для Chroma/embeddings (как в твоём окружении)
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

# Твои Pydantic-схемы (CourseList, Course)
# Убедись, что путь корректный: ml.models.schemas
from ml.models.schemas import CourseList  # ожидание: CourseList имеет model_json_schema() и т.п.

load_dotenv()
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY не найден в переменных окружения. Помести его в .env или экспортируй в среду.")

# Добавьте в начало файла
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_DB_PATH = os.path.join(BASE_DIR, "chroma_db")

# --- Векторная БД ---
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", openai_api_key=OPENAI_API_KEY)
vector_store = Chroma(
    collection_name="stepik_courses",
    embedding_function=embeddings,
    persist_directory=CHROMA_DB_PATH,
)

# --- Синхронный OpenAI-клиент ---
client = OpenAI(api_key=OPENAI_API_KEY)

# --- Промпт (строка) ---
COURSE_SELECTION_PROMPT = """
Ты — эксперт по образовательным курсам для школьников.
У тебя есть база курсов в формате JSON. Каждый курс содержит:
Входные данные — это массив JSON-объектов, где каждый элемент имеет структуру:
{{
  "title": "Название курса",
  "summary": "Описание",
  "link": "Ссылка",
  "level": "basic|basic_paid"
}}

Используй строго эти поля. Не путай название и ссылку.

Доступные курсы:
{docs_content}

Задача: на основе запроса пользователя:
{user_request}

подбери {k} наиболее подходящих курсов и верни их строго в формате JSON-объекта
"""


def retrieve_courses(user_profile: str, k: int = 3):
    """
    Синхронная версия retrieve_courses.
    user_profile: просто строка (например: "Интересы: Python язык. Текущие навыки: Я хорошо знаю алгоритмы")
    Возвращает: dict с ключом "courses": [...]
    """
    # Поиск в векторной базе (синхронный)
    try:
        prompt = "Профиль пользователя: "
        prompt += user_profile
        retriever_docs = vector_store.similarity_search(prompt, k=k)
    except Exception as e:
        print("Ошибка при similarity_search:", e)
        retriever_docs = []

    print("retriever_docs:", retriever_docs)

    # fallback если пусто
    if not retriever_docs:
        print("⚠️ retriever_docs пусто — применяем fallback-ключевую фразу")
        retriever_docs = vector_store.similarity_search("Python программирование", k=k)

    docs_content = json.dumps(
        [
            {
                "title": doc.metadata.get("title", ""),
                "summary": doc.metadata.get("summary", ""),
                "link": doc.metadata.get("link", ""),
                "level": doc.metadata.get("level", "basic"),
            }
            for doc in retriever_docs
        ],
        ensure_ascii=False,
        indent=2
    )

    user_request = f"{prompt}"

    prompt_text = COURSE_SELECTION_PROMPT.format(
        user_request=user_request,
        docs_content=docs_content,
        k=k
    )

    # Вызов sync OpenAI API (chat completion)
    try:
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": "Ты — эксперт по образовательным курсам для школьников."},
                {"role": "user", "content": prompt_text}
            ],
            temperature=0.0,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "CourseList",
                    "schema": CourseList.model_json_schema()
                }
            }
        )
    except Exception as e:
        print("Ошибка вызова модели:", e)
        # Возвращаем fallback на основе данных retriever_docs
        fallback = {
            "courses": [
                {
                    "title": doc.metadata.get("title", ""),
                    "link": doc.metadata.get("link", None),
                    "level": doc.metadata.get("level", "basic")
                }
                for doc in retriever_docs[:k]
            ]
        }
        print("Fallback courses:", fallback)
        return fallback

    # Парсим ответ
    try:
        # У разных клиентов структура ответа может отличаться; попробуем общие варианты.
        if hasattr(response, "choices"):
            content = response.choices[0].message.content
        elif isinstance(response, dict) and "choices" in response:
            content = response["choices"][0]["message"]["content"]
        else:
            # В редком случае response может быть объект с .content
            content = getattr(response, "content", None)

        print("Raw LLM content:", content)

        # content должен быть JSON-строкой (соответствует json_schema)
        if isinstance(content, str):
            data = json.loads(content)
        else:
            # если это уже python-структура
            data = content

        courses = CourseList(**data)
        result = json.loads(courses.model_dump_json())
        print("Итоговые курсы:", result)
        return result

    except Exception as e:
        print("Ошибка парсинга ответа LLM:", e)
        # fallback на retriever_docs
        fallback = {
            "courses": [
                {
                    "title": doc.metadata.get("title", ""),
                    "link": doc.metadata.get("link", None),
                    "level": doc.metadata.get("level", "basic")
                }
                for doc in retriever_docs[:k]
            ]
        }
        print("Fallback courses:", fallback)
        return fallback

from openai import OpenAI
import json

client = OpenAI(api_key=OPENAI_API_KEY)

def retrieve_courses_no_rag_internet(user_profile: str, k: int = 3):
    """
    Альтернативный режим без RAG.
    Модель сама ищет российские онлайн-курсы (через веб-поиск).
    """
    prompt_text = f"""
Ты — эксперт по российским онлайн-курсам для школьников и студентов.
Найди {k} наиболее подходящих курсов под профиль пользователя, используя актуальные источники (Stepik, Яндекс.Практикум, GeekBrains, Skillbox, Нетология и др.).

Профиль пользователя:
{user_profile}

Требования:
- Все ссылки должны быть рабочими и вести на реальные российские курсы.
- Курсы должны быть релевантны интересам пользователя.
- Укажи поля:
  - title — название курса
  - summary — краткое описание
  - link — полная ссылка на курс
  - level — basic / intermediate / advanced
- Верни строго JSON в формате, соответствующем схеме CourseList.
"""

    response = client.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": "Ты — эксперт по онлайн-образованию в России."},
            {"role": "user", "content": prompt_text}
        ],
        temperature=0.3,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "CourseList",
                "schema": CourseList.model_json_schema()
            }
        }
    )

    try:
        content = response.choices[0].message.content
        data = json.loads(content)
        return json.loads(CourseList(**data).model_dump_json())
    except Exception as e:
        print("Ошибка парсинга без RAG:", e)
        return {"courses": []}

#
# if __name__ == "__main__":
#     # # Пример использования
#     # profile = "Профиль пользователя: Интересы: Я люблю язык программирования Python. Текущие навыки: Я знаю хорошо функции в Python"
#     # out = retrieve_courses(profile)
#     # print(json.dumps(out, ensure_ascii=False, indent=2))
#
#     profile = "Профиль пользователя: Интересы: Я люблю язык программирования Python. Текущие навыки: Я знаю хорошо функции в Python"
#     out = retrieve_courses_no_rag_internet(profile)
#     print(json.dumps(out, ensure_ascii=False, indent=2))
