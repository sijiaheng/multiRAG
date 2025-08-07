#这个代码是使用切词器来做keysearch，返回关系
#思路为，首先将用户传入的question使用切词器切分为多个词语，而后直接使用neo4j里面的所有节点的名字做过滤，过滤方法为if  in，速度比llm快，且会排除一些噪声影响
#在这个demo中，考虑两种语言，中文和英文，中文使用的切词模型时jieba，英文使用的是spacy
import re
from neo4j import GraphDatabase
import json
import jieba
from elasticsearch_dsl import Search, Document, Index, connections, DenseVector
from elasticsearch_dsl.query import ScriptScore, Q, MatchAll,MatchPhrase
import time
import warnings

warnings.filterwarnings('ignore')#忽略警告
        
class Key_search_bytoken_es():
    def __init__(self,driver,question,top_k,user_dict):
        self.driver = driver                                       #获取与neo4j的链接驱动
        self.question = question                                   #获取问题
        self.top_k = top_k                                         #获取top_k
        self.relation_dict = {}                                    #用于存放查询到的relation及其评分
        self.user_dict = user_dict                                 #这套代码并未用到字典，用的是es的



    #用于过滤掉分词器中的，无关的词语,直接使用es来搜索keynode，以列表形式返回,这里返回所有的
    def node_filter(self):
        #与es建立连接
        client = connections.create_connection(hosts = ["https://10.1.48.95:9200"],timeout=60,http_auth=('elastic','elastic'),verify_certs=False)
        #指定索引
        index_name = self.user_dict#索引名字
        search = Search(index=index_name,using = client)
        s = search.query("multi_match", query=self.question, fields=["node_name"])
        result = s.execute()
        key_nodes = []
        for hit in result.hits:
            key_nodes.append(hit.to_dict()['node_name'])
        print(key_nodes)
        return(key_nodes)
        
    

    #这个代码是查找node节点的一度、二度节点，并将边更新进self.relation_dict中
    #更新的方法为，查询一度边时，所有一度边+20，查询二度边时，一度边+10，二度边+10
    def search_relation(self,node):
        # 查询语句,同时考虑出度和入度，并放在同等地位
        relation_query1 = f"MATCH (n)-[r_1]-(m) WHERE n.name = '{node}' RETURN n.name AS node1,TYPE(r_1) AS relation, m.name AS node2,r_1.chunk_id AS chunk_id"
        relation_query2 = f"MATCH (n)-[r_1]-(m)-[r_2]-(o) WHERE n.name = '{node}' RETURN n.name AS node1,TYPE(r_1) AS relation1, m.name AS node2,TYPE(r_2) AS relation2, o.name AS node3,r_1.chunk_id AS chunk_id1,r_2.chunk_id AS chunk_id2"
        
        
        
        with self.driver.session() as session:
            query1_result = session.run(relation_query1)
            for record in query1_result:
                item = f"node1:{record['node1']},node2:{record['node2']},relation:{record['relation']},chunk_id:{record['chunk_id']}"
                if item in self.relation_dict:
                    self.relation_dict[item] += 20
                else :
                    self.relation_dict[item] = 20

            
            query2_result = session.run(relation_query2)
            for record in query2_result:
                item = f"node1:{record['node2']},node2:{record['node3']},relation:{record['relation2']},chunk_id:{record['chunk_id2']}"
                if item in self.relation_dict:
                    self.relation_dict[item] += 15
                else :
                    self.relation_dict[item] = 15

            
            
        return(self.relation_dict)
    


    ##################
    #keysearch的总流程，根据用户输入的问题，提取相关主体，而后根据主体，查找节点的一度、二度节点
    #最后返回评分最高的top_k关系，文档id绑定在关系上，返回文档id即可查找文档
    ##################
    def pipeline(self):
        key_nodes = self.node_filter()
        #首先将字典归0
        self.relation_dict = {}
        
        #查询并更新
        for node in key_nodes:
            self.search_relation(node)
        
        # print(self.relation_dict)

        # #返回top_k,首先排序，按照评分排序：返回的是列表类型，列表中是键值对
        self.sorted_relation_dict = sorted(self.relation_dict.items(), key=lambda item: item[1], reverse=True)

        # print(self.sorted_relation_dict)
        # print(self.sorted_relation_dict[:self.top_k])
        
        #当返回数据少于top_k，直接将所有返回即可
        return(self.sorted_relation_dict[:self.top_k]) 
    



    




if __name__ == "__main__":
    #用户的外部附加字典
    user_dict = "user_dict"        # es中表名
    uri = "bolt://10.1.48.95:7687"  # 根据你的 Neo4j 实例来调整
    username = "neo4j"  # 你的数据库用户名
    password = "neo4j2025"  # 你的数据库密码
    driver = GraphDatabase.driver(uri, auth=(username, password))

    key_searcher = Key_search_bytoken_es(driver,'比亚迪和三元有什么关系？',3,user_dict)
    # key_searcher.pipeline()
    key_searcher.node_filter()

    driver.close()