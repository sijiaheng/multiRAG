#第二版api，聚合elasticsearch的关键词搜索，milvus的向量搜索，以及neo4j的图谱搜索
#api的定义需要根据官方文档所说的请求示例来链接如下
#https://docs.dify.ai/zh-hans/guides/knowledge-base/external-knowledge-api-documentation
from pymilvus import Collection, CollectionSchema, FieldSchema, DataType, utility
from pymilvus import connections as milvus_connections
from fastapi import FastAPI, HTTPException, Request, Depends,Header
from pydantic import BaseModel
from typing import Optional
from public.milvus_search import milvus_search
import numpy as np
import json
import logging
from ollama import Client
from public.neo4j_search import neo4j_search
from neo4j import GraphDatabase
import re
from public.elastic_search import elastic_search
from elasticsearch_dsl import connections as es_connections
from elasticsearch_dsl.query import ScriptScore, Q, MatchAll,MatchPhrase
import warnings



# 这是我们存储的有效 API 密钥
API_KEY = "123456"


#创建api的app
app = FastAPI()

# 定义请求体的 Pydantic 模型
class RetrievalSetting(BaseModel):
    top_k: int
    score_threshold: float

class RetrievalRequest(BaseModel):
    knowledge_id: str
    query: str
    retrieval_setting: RetrievalSetting

# 定义一个函数来获取请求头中的 Authorization 字段
def get_api_key(authorization: str = Header(...)):
    if authorization != f"Bearer {API_KEY}":
        raise HTTPException(
            status_code=403,
            detail="API Key 不正确"
        )
    return authorization


#调用milvus来获取数据
def get_milvusknow(question,top_k,score_threshold):
    #指定数据
    collection_name = "knowledge_test"
    host = "10.1.48.95"#填写你部署的milvus的地址,这里我是部署在了本地
    port = 19530#milvus的端口
    username = ""
    password = ""
    #链接到milvus
    milvus_connections.connect("default", host=host, port=port)
    #获取表
    collection = Collection(collection_name)
    #加载进来数据
    collection.load()
    #指定ollama
    llm_client = Client(host='http://10.1.48.15:8009')
    llm_model = "bge-m3"



    #调用knowsearch的search_top，而后将返回数据包装即可
    result = milvus_search.search_top(question,top_k,llm_client,llm_model,collection)

    record = []

    #构建结构
    for i,hits in enumerate(result):
        for hit in hits:
            if hit.distance > score_threshold:
                # 构建每一条记录
                row = {
                    "metadata": {
                        "path": hit.entity.get('filename'),  # 获取 filename 作为 path
                        "description": hit.entity.get('num')  # 获取 num 作为 description
                    },
                    "score": hit.distance,  # 评分使用距离
                    "title": hit.entity.get('filename'),  # title 使用 filename
                    "content": hit.entity.get('text')  # content 使用 text
                }
                record.append(row)
    
    return record



#调用neo4j_search来进行搜索,不接受评分限制
def get_neo4jknow(question,top_k):
    #调用neo4j_searh，而后将数据进行包装
    user_dict = "./library/words_dict/user_dict.txt"
    uri = "bolt://10.1.48.95:7687"  # 根据你的 Neo4j 实例来调整
    username = "neo4j"  # 你的数据库用户名
    password = "neo4j2025"  # 你的数据库密码
    driver = GraphDatabase.driver(uri, auth=(username, password))

    key_searcher = neo4j_search.Key_search_bytoken(driver,question,top_k,user_dict)

    result = key_searcher.pipeline()
    record = []

    #构建结构
    for item in result:
        text, score = item
        # 使用正则表达式提取description（node1 到 chunk_id 前）
        description_match = re.match(r"(.*?)(,chunk_id:[^,]+)", text)
        if description_match:
            description = description_match.group(1)  # 提取description部分
            filepath = description_match.group(2)[1:]  # 提取chunk_id开始部分
        
        #构建row：
        row = {
                    "metadata": {
                        "path": filepath,  # 获取 filename 作为 path
                        "description": description  # 获取 num 作为 description
                    },
                    "score": score,  # 评分使用距离
                    "title": filepath,  # title 使用 filename
                    "content": description  # content 使用 text
                }
        
        record.append(row)
    # print(record)
    return(record)


#调用es_search来进行搜索，不接受评分限制
def get_esknow(question,top_k):
    #与es建立连接
    client = es_connections.create_connection(hosts = ["https://10.1.48.95:9200"],timeout=60,http_auth=('elastic','elastic'),verify_certs=False)
    #指定索引
    index_name = "knowledge_test"#索引名字

    result = elastic_search.search_top(question,top_k,index_name,client)
    record = []

    for item in result:
        #构建row：
        row = {
                    "metadata": {
                        "path": item['filename'],  # 获取 filename 作为 path
                        "description": item['chunk_id']  # 获取 num 作为 description
                    },
                    "score": 0,  # 评分使用距离
                    "title": item['filename'],  # title 使用 filename
                    "content": item['text'] # content 使用 text
                }
        record.append(row)
    
    # print(record)
    return(record)




#################################################################################
#下面的都是定义请求的函数




@app.get("/")
async def hello():
    print("hello api!")
    return("hello api")


# 定义 POST 请求的处理函数,milvus向量数据库搜索的api
@app.post("/milvus/retrieval")
async def milvus_retrieval(request: RetrievalRequest,authorization: str = Depends(get_api_key)):
    

    # 获取请求数据
    knowledge_id = request.knowledge_id
    query = request.query
    top_k = request.retrieval_setting.top_k
    score_threshold = request.retrieval_setting.score_threshold
    
    # 调用结果函数
    records = get_milvusknow(query,top_k,score_threshold)
    
    # 返回符合要求的响应格式
    return {"records": records}



# 定义 POST 请求的处理函数,neo4j数据库搜索的api
@app.post("/neo4j/retrieval")
async def neo4j_retrieval(request: RetrievalRequest,authorization: str = Depends(get_api_key)):
    

    # 获取请求数据
    knowledge_id = request.knowledge_id
    query = request.query
    top_k = request.retrieval_setting.top_k
    score_threshold = request.retrieval_setting.score_threshold
    
    # 调用结果函数
    records = get_neo4jknow(query,top_k)
    
    # 返回符合要求的响应格式
    return {"records": records}



# 定义 POST 请求的处理函数,neo4j数据库搜索的api
@app.post("/es/retrieval")
async def es_retrieval(request: RetrievalRequest,authorization: str = Depends(get_api_key)):
    

    # 获取请求数据
    knowledge_id = request.knowledge_id
    query = request.query
    top_k = request.retrieval_setting.top_k
    score_threshold = request.retrieval_setting.score_threshold
    
    # 调用结果函数
    records = get_esknow(query,top_k)
    
    # 返回符合要求的响应格式
    return {"records": records}





#启动服务器
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=1234)