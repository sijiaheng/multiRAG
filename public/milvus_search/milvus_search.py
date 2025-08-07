#这段代码是搜索的代码，目的是文本对文本的搜索
#思路很简单，是将问题经过bge-m3转换为向量，而后使用milvus进行搜素，返回所需要的文件名，段落，文本
from pymilvus import Collection, CollectionSchema, FieldSchema, DataType, utility
import numpy as np
import pandas as pd
from pymilvus import connections
from text2vec import SentenceModel
import time
from ollama import Client






def search_top(question,top_k,llm_client,llm_model,collection):



    embedding = [llm_client.embeddings(model=llm_model,prompt=question)['embedding']]#需要注意，milvus的查询必须是二维数组

    search_params = {"ef":5*top_k}#资料推荐，ef为top_k的2-5倍为优，值越大，精度越大，速度也越慢
    
    ###HNSW搜索
    result = collection.search(
        data = embedding,
        anns_field="embedding",
        param=search_params,
        limit=top_k,
        expr=None,
        output_fields=["filename", "num", "text"]
    )

    

    return result

if __name__ == '__main__':

    #指定数据
    collection_name = "k12"
    host = "10.6.8.115"#填写你部署的milvus的地址,这里我是部署在了本地
    port = 19530#milvus的端口
    username = ""
    password = ""
    #链接到milvus
    connections.connect("default", host="10.6.8.115", port="19530")
    #获取表
    collection = Collection(collection_name)
    #加载进来数据
    collection.load()
    #指定ollama
    llm_client = Client(host='http://10.1.48.15:8009')
    llm_model = "bge-m3"


    #开始时间
    start_time = time.time()
    #搜索试试
    question = "我想知道美国发家史中的著名人物有哪些？"
    top_k = 10
    result = search_top(question,top_k,llm_client,llm_model,collection)
    #记录时间
    end_time = time.time()  # 记录结束时间
    execution_time = end_time - start_time  # 计算运行时间
    print(f"搜索时间为: {execution_time} 秒")

    for i,hits in enumerate(result):
        print(f"Query {i + 1} results:")
        for hit in hits:
            print(f"  ID: {hit.id}, Distance: {hit.distance}")
            print(f"  filename: {hit.entity.get('filename')}")
            # print(f"  filename: {hit.entity.get('filename')}, num: {hit.entity.get('num')}, text: {hit.entity.get('text')}")




