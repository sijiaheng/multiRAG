#这套代码是，根据输入的信息，提取出其中的多个主体。比如一句话中的所有名词等
#不准备使用切词模型，使用LLM直接进行筛选，筛选时，传入问题和图中所有节点的名字，以方便后续的查询
#而后将这些主体，查找是否有最小的子图。而后就可以对这个图进行操作

#使用LLM做筛选！！使用LLM做筛选！！使用LLM做筛选！！
import re
from neo4j import GraphDatabase
import ollama
from ollama import Client
import json







#这个代码主要用来获取neo4j的所有节点，并以string的形式返回，供后续下游任务的筛选
def get_neo4j_node(driver):
    with driver.session() as session:
        #获取所有节点的名字（这里假设所有节点都是用name作为key的）
        node_query = "MATCH (n) RETURN DISTINCT n.name AS node_name"
        node_result = session.run(node_query)
        nodes = []
        for record in node_result:
            nodes.append(record['node_name'])
    str = 'Candidate options:['
    str += ','.join(nodes)
    str += ']'

    return(nodes)


#这个代码用来提取LLM筛选过的节点列表
def extract_nodes(LLM_text):
    #首先对text进行格式清洗
    LLM_text = LLM_text.replace("\\n", "").replace("\n", "").replace('\\"', '\"').replace("\'", "\"").replace("'", "\"")
    
    # 正则表达式匹配以 [ 开头，以 ] 结尾的内容
    pattern = r"\[(.*?)\]"
    
    # 使用 re.findall 找到所有匹配的部分
    matches = re.findall(pattern, LLM_text)
    
    # 如果找到了匹配的结果
    if matches:
        # 第一个匹配结果
        match_str = matches[0]  
        
        # 使用 json.loads 解析字符串为 Python 列表
        result_list = json.loads("[" + match_str + "]")
        return {'result': result_list}
    
    # 输出匹配的结果
    return {'result': ['error']}



class Key_search_byllm():
    def __init__(self,driver,question,top_k,llm_model,llm_client):
        self.driver = driver                                       #获取与neo4j的链接驱动
        self.question = question                                   #获取问题
        self.top_k = top_k                                         #获取top_k
        self.llm_model = llm_model                                 #获取模型的名称
        self.llm_client = llm_client                               #获取ollama链接
        self.neo4j_nodes = get_neo4j_node(driver)                  #获取数据库中的所有节点,string类型
        self.relation_dict = {}                                    #用于存放查询到的relation及其评分

    #使用embedding来进行筛选
    def node_filter(self):
        messages=[
            {
                'role':'system',
                'content':f"你是一个语言专家,你要根据用户提出的问题，筛选备选项中的相关的、意思相近的选项，仅筛选问题中的词，或问题中词的近义词\
                    要求筛选结果准确，最能代表用户的问题\
                    结果以列表形式返回，\
                    即['A','B','C','D'....],其中A,B,C,D是你筛选的选项。"
            },
            {
                'role':'user',
                'content':f"user question:{self.question}\
                            {self.neo4j_nodes}"
            }
        ]
        response = self.llm_client.chat(model = self.llm_model,messages=messages)
        key_nodes = extract_nodes(response['message']['content'])
        print(key_nodes)
        return (key_nodes)


    #这个代码是查找node节点的一度、二度节点，并将边更新进self.relation_dict中
    #更新的方法为，查询一度边时，所有一度边+20，查询二度边时，一度边+10，二度边+10
    def search_relation(self,node):
        # 查询语句,同时考虑出度和入度，并放在同等地位
        relation_query1 = f"MATCH (n) WHERE n.name = '{node}' OPTIONAL MATCH (n)-[r_out]->() OPTIONAL MATCH (n)<-[r_in]-() RETURN coalesce(r_out.chunk_id, r_in.chunk_id) AS R1"
        relation_query2 = f"MATCH (n) WHERE n.name = '{node}' OPTIONAL MATCH (n)-[r_out1]->()-[r_out2]->() OPTIONAL MATCH (n)<-[r_in1]-()<-[r_in2]-() RETURN coalesce(r_out1.chunk_id, r_in1.chunk_id) AS R1,coalesce(r_out2.chunk_id, r_in2.chunk_id) AS R2"
        with self.driver.session() as session:
            query1_result = session.run(relation_query1)
            for record in query1_result:
                if record['R1'] == None:#排除查找不到
                    continue
                if record['R1'] in self.relation_dict:
                    self.relation_dict[record['R1']] += 20
                else :
                    self.relation_dict[record['R1']] = 20
            
            query2_result = session.run(relation_query2)
            for record in query2_result:
                if record['R1'] == None:#排除查找不到
                    continue
                if record['R1'] in self.relation_dict:
                    self.relation_dict[record['R1']] += 10
                else :
                    self.relation_dict[record['R1']] = 10


                if record['R2'] == None:#排除查找不到
                    continue
                if record['R2'] in self.relation_dict:
                    self.relation_dict[record['R2']] += 10
                else :
                    self.relation_dict[record['R2']] = 10
        
        # print(self.relation_dict)
        return(self.relation_dict)



    ##################
    #keysearch的总流程，根据用户输入的问题，提取相关主体，而后根据主体，查找节点的一度、二度、三度节点，涉及到的相关路径一度评分+3、二度+2、三度+1
    #最后返回评分最高的top_k关系，文档id绑定在关系上，返回文档id即可查找文档
    ##################
    def pipeline(self):
        key_nodes = self.node_filter()
        #首先将字典归0
        self.relation_dict = {}
        if key_nodes['result'][0] == "error":
            print("出现了错误，请重试")
            return ("出现了错误，请重试")
        
        #查询并更新
        for node in key_nodes['result']:
            self.search_relation(node)
        
        print(self.relation_dict)

        # #返回top_k,首先排序，按照评分排序：返回的是列表类型，列表中是键值对
        self.sorted_relation_dict = sorted(self.relation_dict.items(), key=lambda item: item[1], reverse=True)
        
        #当返回数据少于top_k，直接将所有返回即可
        return(self.sorted_relation_dict[:self.top_k])        





if __name__ == "__main__":

    uri = "bolt://10.1.48.95:7687"  # 根据你的 Neo4j 实例来调整
    username = "neo4j"  # 你的数据库用户名
    password = "neo4j2025"  # 你的数据库密码
    driver = GraphDatabase.driver(uri, auth=(username, password))


    #链接OLLAMA
    client = Client(host='http://10.1.48.15:8009')
    model = 'qwen2.5:72b'
    key_searcher = Key_search_byllm(driver,'中国汽车行业发展如何？',3,model,client)
    tt = key_searcher.pipeline()
    print(tt)
    driver.close()
