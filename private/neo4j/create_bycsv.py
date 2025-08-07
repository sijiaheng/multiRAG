#从csv中读取三元组来构建知识图谱
import csv
from py2neo import Graph, Node, Relationship

neo4j_graph = Graph("bolt://10.1.48.95:7687", user='neo4j', password='neo4j2025')

with open("./data/neo_csv/test.csv", 'r', encoding='utf-8') as file:
    reader = csv.reader(file)
    for item in reader:
        if reader.line_num == 1:
            continue  # 跳过表头

        # 检查字段是否为空
        if not item[0] or not item[1] or not item[2] or not item[4]:
            print(f"跳过空数据行: {item}")
            continue  # 跳过当前行

        # 创建节点
        start_node = Node("node", name=item[0])
        end_node = Node("node", name=item[1])

        # 创建关系
        relation = Relationship(start_node, item[2], end_node, chunk_id=item[4])

        # 使用 merge 确保节点存在
        neo4j_graph.merge(start_node, "node", "name")
        neo4j_graph.merge(end_node, "node", "name")

        # 创建关系
        neo4j_graph.create(relation)