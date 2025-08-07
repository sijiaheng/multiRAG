#经过测试，手动的切词去分解，而后进行匹配，往往会因为粒度的问题错过词汇。
#举个例子，当问题为我想知道三元公司和比亚迪的关系时。如果知识图谱中只有三元电池，那么根据切词是匹配不到这个词汇的
#因此这里考虑直接使用elasticsearch去匹配
#这个代码是将所有的节点名字，存储到es中
import re
from neo4j import GraphDatabase
import json
from elasticsearch_dsl import Document, Text, Index, connections,DenseVector,Integer
import pickle
import warnings
from tqdm import tqdm
warnings.filterwarnings('ignore')


client = connections.create_connection(hosts = ["https://10.1.48.95:9200"],timeout=60,http_auth=('elastic','elastic'),verify_certs=False)

#指定索引
index_name = "user_dict"#索引名字
index = Index(index_name)
if index.exists():
    index.delete()

class NodeDocument(Document):#存储的格式与索引，使用IK分词器,采用的模式为最大切分模式
    node_name = Text()

    class Index:
        name = index_name
        settings = {
            "analysis": {
                "analyzer": {
                    "ik_smart": {
                        "tokenizer": "ik_smart"
                    }
                },
                "search_analyzer": {
                    "ik_smart": {
                        "tokenizer": "ik_smart"
                    }
                },
            }
        }
#创建索引并将映射与索引关联
NodeDocument.init()

#这个代码主要用来获取neo4j的所有节点，并以list的形式返回，供后续下游任务的筛选
def get_neo4j_node2es(driver):
    with driver.session() as session:
        #获取所有节点的名字（这里假设所有节点都是用name作为key的）
        node_query = "MATCH (n) RETURN DISTINCT n.name AS node_name"
        node_result = session.run(node_query)
        nodes = []
        for record in node_result:
            print(record['node_name'])
            #写入es中
            knowledge_document = NodeDocument(node_name = record['node_name']
                                         )
            knowledge_document.save(using=client)
            



if __name__ == "__main__":
    uri = "bolt://10.1.48.95:7687"  # 根据你的 Neo4j 实例来调整
    username = "neo4j"  # 你的数据库用户名
    password = "neo4j2025"  # 你的数据库密码
    driver = GraphDatabase.driver(uri, auth=(username, password))
    get_neo4j_node2es(driver)
    driver.close()
