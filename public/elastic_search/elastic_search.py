import pandas as pd
import numpy as np
from elasticsearch_dsl import Search, Document, Index, connections, DenseVector
from elasticsearch_dsl.query import ScriptScore, Q, MatchAll,MatchPhrase
import time
import warnings

warnings.filterwarnings('ignore')#忽略警告




#默认在filename和text中查找
def search_top(question,top_k,index_name,client):
    #创建查询对象
    search = Search(index=index_name,using = client)
    # 构建查询：使用 multi_match 查询同时匹配 filename 和 text 字段,并返回top_k的结果，因为execute默认按照评分返回结果
    s = search.query("multi_match", query=question, fields=["filename", "text"])[:top_k]
    result = s.execute()
    out = []
    for hit in result.hits:
        out.append(hit.to_dict())
    print(out)
    return out




if __name__ == "__main__":

    #与es建立连接
    client = connections.create_connection(hosts = ["http://10.6.8.115:9200"],timeout=60,http_auth=('elastic','elastic'),verify_certs=False)
    #指定索引
    index_name = "k12"#索引名字

    out = search_top("Most early settlers to the United States were Protestant Christians.",10,index_name,client)