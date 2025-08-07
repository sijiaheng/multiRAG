#这个代码与第一版相比的区别在于，它不再对原数据进行清空，而是以增加的形式填写进去
import os
import pandas as pd
import re
from text2vec import SentenceModel
from elasticsearch_dsl import Document, Text, Index, connections,DenseVector,Integer
import pickle
import warnings
from tqdm import tqdm

warnings.filterwarnings('ignore')



pkl_path = "./data/es_pkl/test"
#与es建立连接
client = connections.create_connection(hosts = ["http://10.1.48.95:9200"],timeout=60,http_auth=('elastic','elastic'),verify_certs=False)


#指定索引
index_name = "knowledge_test"#索引名字

class TextDocument(Document):#存储的格式与索引，使用IK分词器,采用的模式为最大切分模式
    filename = Text()
    chunk_id = Integer()
    text = Text()

    class Index:
        name = index_name
        settings = {
            "analysis": {
                "analyzer": {
                    "ik_smart": {
                        "tokenizer": "ik_max_word"
                    }
                },
                "search_analyzer": {
                    "ik_smart": {
                        "tokenizer": "ik_max_word"
                    }
                },
            }
        }

#创建索引并将映射与索引关联
TextDocument.init()

def upload_es(pkl_path):
    # 建立连接
    for filename in os.listdir(pkl_path):#查看pkl文件夹中的所有文件
        if filename.endswith(".pkl"):
            now_pkl_path = os.path.join(pkl_path, filename)
            #读取now_pkl_path指定的pkl文件，对其操作
            # 读取 pkl 文件
            with open(now_pkl_path, 'rb') as f:
                data = pickle.load(f)
                for row in tqdm(data, desc=f"Uploading documents of {filename}", unit="document"):
                    knowledge_document = TextDocument(filename = row['filename'],
                                         chunk_id = row['chunk_id'],
                                         text = row['text']
                                         )
                    knowledge_document.save(using=client)

upload_es(pkl_path)