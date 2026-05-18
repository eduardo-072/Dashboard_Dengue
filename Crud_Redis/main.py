from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
import redis
import json

app = FastAPI(title="API Biblioteca Digital", version="1.0.0")

# CORS pra liberar o frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Conexão Redis 
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

class LivroBase(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=200)
    autor: str = Field(..., min_length=1, max_length=100)
    categoria: str = Field(..., min_length=1, max_length=50)
    ano_publicacao: int = Field(..., gt=0, le=2026)
    quantidade_disponivel: int = Field(..., ge=0)
    status: str = Field(..., pattern="^(Disponível|Emprestado)$")

class Livro(LivroBase):
    id: int

class LivroUpdate(BaseModel):
    titulo: Optional[str] = Field(None, min_length=1, max_length=200)
    autor: Optional[str] = Field(None, min_length=1, max_length=100)
    categoria: Optional[str] = Field(None, min_length=1, max_length=50)
    ano_publicacao: Optional[int] = Field(None, gt=0, le=2026)
    quantidade_disponivel: Optional[int] = Field(None, ge=0)
    status: Optional[str] = Field(None, pattern="^(Disponível|Emprestado)$")

def gerar_id():
    return r.incr("contador_id_livro")

@app.post("/livros", status_code=201, response_model=Livro)
def cadastrar_livro(livro: LivroBase):
    try:
        livro_id = gerar_id()
        livro_dict = livro.model_dump()
        livro_dict["id"] = livro_id
        
        r.hset(f"livro:{livro_id}", mapping=livro_dict)
        r.sadd("livros", livro_id)
        
        return {"mensagem": "Livro cadastrado com sucesso", **livro_dict}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao cadastrar: {str(e)}")

@app.get("/livros", response_model=list[Livro])
def listar_livros():
    try:
        ids = r.smembers("livros")
        livros = []
        for livro_id in ids:
            dados = r.hgetall(f"livro:{livro_id}")
            if dados:
                dados["id"] = int(dados["id"])
                dados["ano_publicacao"] = int(dados["ano_publicacao"])
                dados["quantidade_disponivel"] = int(dados["quantidade_disponivel"])
                livros.append(dados)
        return livros
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao listar: {str(e)}")

@app.get("/livros/{livro_id}", response_model=Livro)
def consultar_livro(livro_id: int):
    dados = r.hgetall(f"livro:{livro_id}")
    if not dados:
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    
    dados["id"] = int(dados["id"])
    dados["ano_publicacao"] = int(dados["ano_publicacao"])
    dados["quantidade_disponivel"] = int(dados["quantidade_disponivel"])
    return dados

@app.put("/livros/{livro_id}", response_model=Livro)
def atualizar_livro(livro_id: int, livro: LivroUpdate):
    if not r.exists(f"livro:{livro_id}"):
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    
    dados_atualizados = {k: v for k, v in livro.model_dump().items() if v is not None}
    if not dados_atualizados:
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")
    
    r.hset(f"livro:{livro_id}", mapping=dados_atualizados)
    return consultar_livro(livro_id)

@app.delete("/livros/{livro_id}")
def excluir_livro(livro_id: int):
    if not r.exists(f"livro:{livro_id}"):
        raise HTTPException(status_code=404, detail="Livro não encontrado")
    
    r.delete(f"livro:{livro_id}")
    r.srem("livros", livro_id)
    return {"mensagem": "Livro excluído com sucesso"}