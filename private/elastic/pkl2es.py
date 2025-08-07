##这个代码是，不管有没有表，都把指定的表的内容清空，然后将数据全部存储进去

#读取pkl数据写入es数据库中，需要指定pkl的路径
##################################################
#####需要注意，这里使用的分词器是IK分词器，是配置在ES上的，因为在构建倒排索引时也要用到分词器
#####有关IK分词器，也需要去下载并配置，详见链接：https://zq99299.github.io/note-book/elasticsearch-senior/ik/30-ik-introduce.html
#####IK去这里下载https://release.infinilabs.com/analysis-ik/stable/ 下载对应的版本，而后放在es文件夹中的plugins/ik中，而后直接解压在这里就可以使用，重启es
#####后续在使用的时候，可以采取热更新，即不停机更新IK，但是之前构建的索引无法使用更新后的IK词汇表，因此需要定期的更新索引INDEX
#####有关知识的链接如下：https://zq99299.github.io/note-book/elasticsearch-senior/ik/32-mysql-hot-update.html#%E7%83%AD%E6%9B%B4%E6%96%B0%E7%9A%84%E6%96%B9%E6%A1%88
##################################################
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
index = Index(index_name)
if index.exists():
    index.delete()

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