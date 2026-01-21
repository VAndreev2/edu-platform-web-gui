import os
import json
import bs4
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

openai_api_key = os.environ.get("OPENAI_API_KEY")

embeddings = OpenAIEmbeddings(model="text-embedding-3-small", openai_api_key=openai_api_key)

vector_store = Chroma(
    collection_name="stepik_courses",
    embedding_function=embeddings,
    persist_directory="./chroma_db",
)

prompt = ChatPromptTemplate.from_template("""Ты — эксперт по образовательным курсам для школьников. 
У тебя есть база курсов в формате JSON. Каждый курс содержит:
- title — название курса
- summary — краткое описание
- link — ссылка на курс
- level — уровень сложности (basic / basic_paid)

Доступные курсы: {docs_content}

Задача: на основе запроса пользователя {user_request} подбери подходящие курсы.""")


llm = ChatOpenAI(model="gpt-4o-mini", openai_api_key=openai_api_key)

user_request = "Подбери курсы исходя из следующих запросов: Интересы: Python язык. Текущие навыки: Я хорошо знаю алгоритмы"

retriever_docs = vector_store.similarity_search(user_request,k=3)

docs_content = "\n".join([doc.page_content for doc in retriever_docs])

message = prompt.invoke(({"user_request": user_request, "docs_content": docs_content}))

answer = llm.invoke(message)

print(answer.content)