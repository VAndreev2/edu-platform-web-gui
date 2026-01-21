import json
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
import os
import json
import bs4
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
load_dotenv()
openai_api_key = os.environ.get("OPENAI_API_KEY")

# Загружаем данные
with open("stepik_courses_clean.json", "r", encoding="utf-8") as f:
    course_data = json.load(f)

# Конвертируем каждый курс в Document
docs = []
for course in course_data:
    text = f"Title: {course['title']}\nSummary: {course['summary']}\nLink: {course['link']}\nLevel: {course['level']}"
    metadata = {
        "title": course['title'],
        "link": course['link'],
        "level": course['level']
    }
    docs.append(Document(page_content=text, metadata=metadata))

# Создаём сплиттер
text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50, add_start_index=True)

# Разделяем документы на чанки
all_splits = text_splitter.split_documents(docs)

embeddings = OpenAIEmbeddings(model="text-embedding-3-small", openai_api_key=openai_api_key)
vector_store = Chroma( collection_name="stepik_courses", embedding_function=embeddings, persist_directory="./chroma_db", )
ids = vector_store.add_documents(all_splits)
print(f"{len(ids)} documents to disk")
