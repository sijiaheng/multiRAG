#这个代码是使用切词器来做keysearch，返回关系
#思路为，首先将用户传入的question使用切词器切分为多个词语，而后直接使用neo4j里面的所有节点的名字做过滤，过滤方法为if  in，速度比llm快，且会排除一些噪声影响
#而后查询一度二度节点进行评分
#在这个demo中，考虑两种语言，中文和英文，中文使用的切词模型时jieba，英文使用的是spacy
#这版本返回边所有属性
import re
from neo4j import GraphDatabase
import json
import jieba
import spacy





#这里是判断一句话是属于什么类型的话
def detect_language(text):
    # 使用正则表达式来匹配中文字符
    chinese_count = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
    
    # 使用正则表达式来匹配英文单词（由字母组成的字符串）
    english_words = re.findall(r'\b[a-zA-Z]+\b', text)

    # 计算英文单词的数量
    english_count = len(english_words)

    if chinese_count >= english_count:
        return "中文"
    elif english_count > chinese_count:
        return "英文"


#这里是将输入的语言进行分词，分词结果以list输出
def divide(question,user_dict):

    #首先判断是什么模式，中文模式，使用jieba：
    if detect_language(question) == "中文":
        #添加自定义词库
        jieba.load_userdict(user_dict)
        #使用全模式进行切分,可以更全，但是容易出现歧义
        seg_list = jieba.lcut(question,cut_all=True)
        print("jieba切词模型切完之后如下:",seg_list)

        return(seg_list)

    #英文模式使用spacy,需要提前下载模型：
    #详见https://blog.csdn.net/qq_51624702/article/details/132722073
    else:
        nlp = spacy.load("en_core_web_sm")

        # 读取词汇文件并将词汇添加到 SpaCy 的 Vocab
        with open(user_dict, "r", encoding="utf-8") as file:
            for word in file:
                word = word.strip()  # 去除每行的空白字符
                if word:  # 跳过空行
                    lexeme = nlp.vocab[word]
                    lexeme.is_stop = False  # 可以设置是否为停用词，默认是不作为停用词
                    lexeme.is_alpha = True  # 你可以指定它是一个合法的单词（字母组成）
        
        doc = nlp(question)
        seg_list = [token.text for token in doc]
        print("spacy切词模型切完之后如下:",seg_list)
        return(seg_list)


#这个代码主要用来获取neo4j的所有节点，并以string的形式返回，供后续下游任务的筛选
def get_neo4j_node(driver):
    with driver.session() as session:
        #获取所有节点的名字（这里假设所有节点都是用name作为key的）
        node_query = "MATCH (n) RETURN DISTINCT n.name AS node_name"
        node_result = session.run(node_query)
        nodes = []
        for record in node_result:
            nodes.append(record['node_name'])
    #以列表形式返回
    return(nodes)
        
class Key_search_bytoken():
    def __init__(self,driver,question,top_k,user_dict):
        self.driver = driver                                       #获取与neo4j的链接驱动
        self.question = question                                   #获取问题
        self.top_k = top_k                                         #获取top_k
        self.neo4j_nodes = get_neo4j_node(driver)                  #获取数据库中的所有节点,列表形式类型
        self.relation_dict = {}                                    #用于存放查询到的relation及其评分
        self.user_dict = user_dict



    #用于过滤掉分词器中的，无关的词语
    def node_filter(self):
        seg_list = divide(self.question,self.user_dict)#获取切分后的词语
        key_nodes = []
        for node in seg_list:
            if node in self.neo4j_nodes:
                key_nodes.append(node)
        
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
                    self.relation_dict[item] += 30
                else :
                    self.relation_dict[item] = 30

            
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
        print(self.sorted_relation_dict[:self.top_k])
        
        #当返回数据少于top_k，直接将所有返回即可
        return(self.sorted_relation_dict[:self.top_k]) 
    



    




if __name__ == "__main__":
    #用户的外部附加字典
    user_dict = "./data/words_dict/user_dict.txt"
    uri = "bolt://10.1.48.95:7687"  # 根据你的 Neo4j 实例来调整
    username = "neo4j"  # 你的数据库用户名
    password = "neo4j2025"  # 你的数据库密码
    driver = GraphDatabase.driver(uri, auth=(username, password))

    key_searcher = Key_search_bytoken(driver,'在银屑病治疗过程中，糖皮质激素有什么作用？',5,user_dict)
    key_searcher.pipeline()

    driver.close()