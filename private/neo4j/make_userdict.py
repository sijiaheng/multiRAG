#这个代码是为了处理外部字典
#通过查找neo4j的所有节点，将其名字存入text中，供后续的jieba来使用
import re
from neo4j import GraphDatabase
import json


#选择存放dict的路径
file_path = './data/words_dict/user_dict.txt'

#这个代码主要用来获取neo4j的所有节点，并以list的形式返回，供后续下游任务的筛选
def get_neo4j_node(driver,file_path):
    with driver.session() as session:
        #获取所有节点的名字（这里假设所有节点都是用name作为key的）
        node_query = "MATCH (n) RETURN DISTINCT n.name AS node_name"
        node_result = session.run(node_query)
        nodes = []
        for record in node_result:
            nodes.append(record['node_name'])
    
    with open(file_path, 'w', encoding='utf-8') as file:
        for word in nodes:
            file.write(word + '\n')




if __name__ == "__main__":
    uri = "bolt://10.1.48.95:7687"  # 根据你的 Neo4j 实例来调整
    username = "neo4j"  # 你的数据库用户名
    password = "neo4j2025"  # 你的数据库密码
    driver = GraphDatabase.driver(uri, auth=(username, password))
    get_neo4j_node(driver,file_path)
    driver.close()