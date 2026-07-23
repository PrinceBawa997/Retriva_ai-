import os
from fastapi import FastAPI, HTTPException, UploadFile, File
from dotenv import load_dotenv

from langchain_huggingface import HuggingFaceEmbeddings

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS

from passlib.context import CryptContext
from jose import jwt, JWTError
from pydantic import BaseModel
from pymongo import MongoClient
from datetime import datetime, timedelta
from langchain_text_splitters import RecursiveCharacterTextSplitter
import json
import uuid
from pptx import Presentation
from fastapi.responses import FileResponse




load_dotenv()
app = FastAPI()

#llm

from langchain_groq import ChatGroq
import os


llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0.5,
    api_key=os.getenv("GROQ_API_KEY")
)

#mongodb connectivity

client=MongoClient("mongodb://localhost:27017")
db=client["Retriva_AI"]
users=db["users"]

#login system

pwd_context=CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)
SECRET_KEY = "Prince1212"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def hash_password(password):
    return pwd_context.hash(password)
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# creating jwt token

def create_access_token(data):
    to_encode = data.copy()

    expire=datetime.now() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp":expire})

    encode_jwt=jwt.encode(to_encode,SECRET_KEY,algorithm=ALGORITHM)
    return encode_jwt

def verify_token(token):
    try:
        payload=jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])

        return payload
    except JWTError:
        return None

#REGISTER

class user(BaseModel):
    username: str
    password: str

@app.post("/register")
async def register(register:user):
    existing_users=users.find_one({"username":register.username})
    if existing_users:
        raise HTTPException(
            status_code=400,
            detail="user already exist"
        )
    hashed_password=hash_password(register.password)

    users.insert_one({"username":register.username,
                      "password":hashed_password})
    return {"message":"user created"}

#login

@app.post("/login")
async def login(login:user):
    user_check= users.find_one({"username":login.username})
    if user_check is None:
        raise HTTPException(status_code=404,
                            detail="User does not exist")
    if not verify_password(login.password,user_check["password"]):
        raise HTTPException(status_code=401,detail="Incorrect Password")

    token=create_access_token({"username":login.username})
    return{"message":"you logged in",
            "access_token":token}

@app.post("/verify_token/{token}")
async def decode_token(token:str):
    payload=verify_token(token)
    if payload is None:
        raise HTTPException(status_code=404,detail="Incorrect Token or expired token")

    return{"message":"token verified successfully",
           "payload":payload}


#RAG

vectorstore=None


# 1. file handling

@app.post("/file")
async def upload_file (file:UploadFile = File(...)):

    global vectorstore

    file_path=file.filename

    pdf_file=open(file_path,"wb")

    pdf_file.write(await file.read())

    pdf_file.close()

    document=PyPDFLoader(file_path).load()

    text=" ".join([doc.page_content for doc in document])

    #chunking

    splitter=RecursiveCharacterTextSplitter(
        chunk_size=150,
        chunk_overlap=30
    )
    chunks=splitter.split_text(text)


    #embeding

    embedding=HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2"
    )

    vectorstore=FAISS.from_texts(chunks,embedding)

    os.remove(file_path)

    return {"message": "file uploaded successfully"}


#Answer question
class Question(BaseModel):
    question: str

@app.post("/answer question")
async def answer_question(data:Question):
    global vectorstore
    if vectorstore is None:
        raise HTTPException(
            status_code=400,
            detail="Upload PDF first."
        )

    docs=vectorstore.similarity_search(data.question,k=5)

    context="\n".join(doc.page_content for doc in docs)

    prompt=f"""
your are a smart and intelligent AI . 
your define everything in easist way so beginners can understand.
context:
{context}
question:
{data.question}
"""
    response=llm.invoke(prompt)
    return{
        "Question":data.question,
        "text":response.content
    }


#ppt generation
class topic(BaseModel):
    topic: str
    slides:int

@app.post("/ppt")
async def generate_ppt(data:topic):
    global vectorstore
    if vectorstore is None:
        raise HTTPException(
            status_code=400,
            detail="Upload PDF first."
        )

    docs=vectorstore.similarity_search(data.topic,k=5)

    context="\n".join(doc.page_content for doc in docs)

    prompt = f"""
    You are a professional PowerPoint generator.

    Create exactly {data.slides} slides.

    Important rules:
    - Generate exactly {data.slides} slides.
    - Every slide must have a title.
    - Every slide must have 3-5 bullet points.
    - Return ONLY valid JSON.
    - No explanation.
    - No markdown.
    - No ```


    JSON format:

    {{
    "title":"Presentation Title",

    "slides":[
        {{
            "title":"Slide Title",
            "points":[
                "bullet point 1",
                "bullet point 2",
                "bullet point 3"
            ]
        }}
    ]
    }}


    Topic:
    {data.topic}


    Context:
    {context}
    """

    response=llm.invoke(prompt)


    ppt=json.loads(response.content)

    prs=Presentation()

    slide=prs.slides.add_slide(prs.slide_layouts[0])

    slide.shapes.title.text=ppt["title"]

    for slide_data in ppt["slides"]:

        slide = prs.slides.add_slide(
            prs.slide_layouts[1]
        )

        slide.shapes.title.text = slide_data["title"]

        body = slide.placeholders[1].text_frame

        for point in slide_data["points"]:
            paragraph = body.add_paragraph()
            paragraph.text = point

    filename = "Presentation.pptx"

    prs.save(filename)

    return FileResponse(
        filename,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename="Lexa_AI_Presentation.pptx"
    )

#summary

class summary(BaseModel):
    text: str

@app.post("/summary")
async def generate_summary(data:summary):
    global vectorstore
    if vectorstore is None:
        raise HTTPException(
            status_code=400,
            detail="Upload PDF first."
        )

    docs=vectorstore.similarity_search(data.text,k=5)
    context="\n".join(doc.page_content for doc in docs)

    prompt = f"""
    You are an intelligent AI assistant.

    Using only the context below, generate a simple and easy-to-understand summary.

    Rules:
    - Use simple English.
    - Explain for beginners.
    - Keep the summary clear and concise.
    - Do not add information outside the context.

    Context:
    {context}

    Topic:
    {data.text}
    """

    response=llm.invoke(prompt)

    return{
        "query":data.text,
        "summary":response.content
    }


class quiz(BaseModel):
    quiz_topic:str

@app.post("/quiz")
async def generate_quiz(data:quiz):
    global vectorstore
    if vectorstore is None:
        raise HTTPException(
            status_code=400,
            detail="Upload PDF first."
        )

    docs=vectorstore.similarity_search(data.quiz_topic,k=5)

    context="\n".join(doc.page_content for doc in docs)\

    prompt = f"""
    You are an AI Quiz Generator.

    Using ONLY the context below, create exactly {data.quiz_topic} multiple choice questions.

    Return ONLY valid JSON.

    Format:

    {{
        "quiz":[
            {{
                "question":"Question",
                "options":[
                    "Option A",
                    "Option B",
                    "Option C",
                    "Option D"
                ],
                "answer":"Correct Option"
            }}
        ]
    }}

    Rules:
    - Exactly {data.quiz_topic} questions.
    - 4 options for every question.
    - Only one correct answer.
    - No explanation.
    - No markdown.
    - Return JSON only.

    Context:
    {context}
    """

    response=llm.invoke(prompt)

    quiz=json.loads(response.content)

    return quiz