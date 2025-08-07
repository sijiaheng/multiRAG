#删除索引代码
from elasticsearch_dsl import Document, Text, Index, connections,DenseVector,Integer
from elasticsearch_dsl.query import MoreLikeThis


client = connections.create_connection(hosts = ['http://10.1.48.95:9200'],timeout = 20,http_auth=('elastic','elastic'),verify_certs=False)
#指定索引
index_name = "knowledge_test"#索引名字
index = Index(index_name)
if index.exists():
    index.delete()